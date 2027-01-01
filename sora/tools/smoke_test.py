#!/usr/bin/env python3
# Copyright 2026 The Sora Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
"""Checks a build before it reaches people, without anyone watching.

    python sora/tools/smoke_test.py --driver chromedriver.exe --exe chrome.exe [--headless]
    python sora/tools/smoke_test.py --driver chromedriver.exe --installer new.exe [--previous old.exe]

--exe only opens a temporary profile. --installer installs over --previous, checks
that the profile survives and uninstalls: it changes the machine, so it only runs
on GitHub's.
"""
import argparse
import contextlib
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import sign_update
import sora_version

APP = Path(os.environ.get('LOCALAPPDATA', '')) / 'Sora' / 'Application'
# Google's own ad scripts don't do: uBlock Origin swaps them for empty ones that load.
ADS = 'https://static.criteo.net/js/ld/ld.js'
FEED = 'https://github.com/jpcerchiari/sora-browser/releases/latest/download/'
# Each page of Sora's own, and what it has only when its script ran.
PAGES = {
    'chrome://welcome/': ('sora-onboarding-app', 'section button'),
    'chrome://kairi/?mode=chat': ('sora-kairi-app', '#consent, #input'),
    'chrome://settings/appearance': ('settings-ui', '#soraKairiEnabled'),
}
MODELS = ('https://storage.googleapis.com/'
          'moz-fx-translations-data--303e-prod-translations-data/models/')
FIND = '''
const all = (root) => [...root.querySelectorAll('*')].flatMap(
    (e) => e.shadowRoot ? [e, ...all(e.shadowRoot)] : [e]);
const found = all(document);
'''


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(b'<title>smoke</title><input id=i>')

    def log_message(self, *_):
        pass


def wait_for(what, check, seconds=60):
    end = time.monotonic() + seconds
    while not check():
        if time.monotonic() > end:
            sys.exit(f'FAILED  {what}')
        time.sleep(1)
    print(f'ok      {what}', flush=True)


@contextlib.contextmanager
def browser(driver, exe, profile, headless):
    """Opens Sora and yields call(method, path, data), for WebDriver's session."""
    server = subprocess.Popen([driver, '--port=0', '--disable-build-check'],
                              stdout=subprocess.PIPE, text=True)
    try:
        port = next(m[1] for m in (re.search(r'successfully on port (\d+)', l) for l in server.stdout) if m)

        def request(method, path, data=None):
            body = None if data is None else json.dumps(data).encode()
            r = urllib.request.Request(f'http://127.0.0.1:{port}{path}', body, method=method,
                                       headers={'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(r, timeout=120) as reply:
                    return json.load(reply)['value']
            except urllib.error.HTTPError as error:
                sys.exit(f'FAILED  {method} {path}: {error.read().decode()[:600]}')

        args = ['--no-first-run', '--lang=en-US', f'--user-data-dir={profile}']
        session = request('POST', '/session', {'capabilities': {'alwaysMatch': {
            'browserName': 'chrome', 'goog:chromeOptions': {
                'binary': str(exe), 'args': args + ['--headless=new'] * headless,
                # With it, Chromium leaves uBlock Origin out.
                'excludeSwitches': ['test-type']}}}})
        prefix = '/session/' + session['sessionId']
        yield (session['capabilities']['browserVersion'],
               lambda method, path, data=None: request(method, prefix + path, data))
        request('DELETE', prefix)
    finally:
        server.terminate()


def run(call, script, how='sync'):
    return call('POST', f'/execute/{how}', {'script': script, 'args': []})


def fetch(call, url):
    return run(call, f'const done = arguments[0]; fetch({json.dumps(url)}, {{mode: "no-cors"}})'
                     '.then(() => done("loaded"), () => done("blocked"))', 'async')


def on_site(call, site, script):
    """Runs the script in the site. A new profile may still be showing its new tab page."""
    def check():
        nonlocal result
        call('POST', '/url', {'url': site})
        there, result = run(call, f'return location.href === {json.dumps(site)} ?'
                                  f'[true, (() => {{ {script} }})()] : [false, null]')
        return there

    result = None
    wait_for('the site opens', check)
    return result


def check_browser(call, site, kept):
    value = on_site(call, site, 'return localStorage.kept')
    if kept:
        if value != 'yes':
            sys.exit(f'FAILED  the profile survived the update: {value}')
        print('ok      the profile survived the update')
    wait_for('pages run scripts', lambda: run(
        call, 'i.value = "a" + 1; return document.title + i.value') == 'smokea1')
    wait_for('https works', lambda: fetch(call, 'https://example.com/') == 'loaded')
    wait_for('uBlock Origin blocks ads', lambda: fetch(call, ADS) == 'blocked')
    for url, (app, selector) in PAGES.items():
        call('POST', '/url', {'url': url})
        wait_for(f'{url} works', lambda: run(call, FIND + f'''
            return !!document.querySelector('{app}') &&
                found.some((e) => e.matches('{selector}')) &&
                !found.some((e) => e.childElementCount === 0 &&
                    !['SCRIPT', 'STYLE'].includes(e.tagName) &&
                    e.textContent.includes('$i18n{{'))'''))


def save_models(profile):
    """Puts the English to Portuguese model where Sora saves it. False if Mozilla's site is out."""
    patch = Path(__file__).resolve().parents[2] / 'patches/sora/translate.patch'
    files = re.findall(r'\{"en", "pt", "(\w+)",\n\+\s+"([^"]+)"\n\+\s+"([^"]+)",\n\+\s+"(\w{64})"',
                       patch.read_text(encoding='utf-8'))
    if not files:
        sys.exit('FAILED  no English to Portuguese model in the catalog')
    target = Path(profile) / 'Sora Translation/en-pt'
    target.mkdir(parents=True, exist_ok=True)
    for name, folder, file, sha256 in files:
        try:
            with urllib.request.urlopen(MODELS + folder + file, timeout=120) as reply:
                data = reply.read()
        except OSError as error:
            print(f'skipped the translation check: {error}')
            return False
        if hashlib.sha256(data).hexdigest() != sha256:
            sys.exit(f'FAILED  {file} is not the one in the catalog')
        (target / f'{name}.gz').write_bytes(data)
    return True


def check_translator(call, profile):
    """Runs the translator itself: WebAssembly, the packed files and the saved model."""
    if not save_models(profile):
        return
    files = sorted(p.stem for p in (Path(profile) / 'Sora Translation/en-pt').glob('*.gz'))
    call('POST', '/url', {'url': 'chrome://sora-translate/'})
    result = run(call, f'''const done = arguments[0];
        translateRuns([{{from: "en", to: "pt", files: {json.dumps(files)}}}],
                      [["The book is on the table."]])
            .then((r) => done(JSON.stringify(r)), (e) => done("error: " + e))''', 'async')
    if 'livro' not in result:
        sys.exit(f'FAILED  the translator: {result}')
    print('ok      the translator works')


def check_updater(call, installer):
    """A build that can't look for updates would leave people on it forever."""
    # Each CPU reads its own: the first release for one has nothing to look at yet.
    manifest = sign_update.manifest_name(Path(installer).name)
    try:
        urllib.request.urlopen(FEED + manifest, timeout=60).close()
    except urllib.error.HTTPError:
        print(f'skipped the update check: the latest release has no {manifest}')
        return
    call('POST', '/url', {'url': 'chrome://settings/help'})
    wait_for('Sora can look for updates', lambda: 'up to date' in (run(
        call, FIND + 'return found.find((e) => e.id === "updateStatusMessage")?.innerText') or ''))


def install(installer):
    subprocess.run([installer, '--do-not-launch-chrome'], check=True, timeout=600)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--driver', required=True)
    parser.add_argument('--version', default=sora_version.current())
    parser.add_argument('--previous')
    parser.add_argument('--headless', action='store_true')
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument('--exe')
    what.add_argument('--installer')
    args = parser.parse_args()
    if args.installer and os.environ.get('GITHUB_ACTIONS') != 'true':
        sys.exit('--installer changes the machine: it only runs on GitHub Actions')

    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    site = f'http://127.0.0.1:{server.server_port}/'
    exe = Path(args.exe or APP / 'chrome.exe')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        if args.installer and args.previous:
            install(args.previous)
            with browser(args.driver, exe, profile, args.headless) as (version, call):
                print(f'previous version {version}')
                on_site(call, site, 'localStorage.kept = "yes"')
                time.sleep(5)  # It reaches the disk a little later.
        if args.installer:
            install(args.installer)
        with browser(args.driver, exe, profile, args.headless) as (version, call):
            if version != args.version:
                sys.exit(f'FAILED  it is {version}, not {args.version}')
            print(f'ok      version {version}')
            check_browser(call, site, bool(args.installer and args.previous))
            check_translator(call, profile)
            if args.installer:
                check_updater(call, args.installer)
    if args.installer:
        # setup.exe returns before the files are gone, with a code of its own.
        subprocess.run([next(APP.glob('*/Installer/setup.exe')), '--uninstall',
                        '--force-uninstall'])
        wait_for('it uninstalls', lambda: not exe.exists())


if __name__ == '__main__':
    main()
