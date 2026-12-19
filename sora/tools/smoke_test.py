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

import sora_version

APP = Path(os.environ.get('LOCALAPPDATA', '')) / 'Sora' / 'Application'
# Google's own ad scripts don't do: uBlock Origin swaps them for empty ones that load.
ADS = 'https://static.criteo.net/js/ld/ld.js'
# What copies of each CPU look for in the latest release (FeedName() in
# chrome/browser/sora/sora_updater_win.cc).
FEED = 'https://github.com/jpcerchiari/sora-browser/releases/latest/download/{}'
FEED_NAMES = {'x64': 'update.json', 'x86': 'update-x86.json', 'arm64': 'update-arm64.json'}
# Each page of Sora's own, and what it has only when its script ran.
PAGES = {
    'chrome://welcome/': ('sora-onboarding-app', 'section button'),
    'chrome://kairi/?mode=chat': ('sora-kairi-app', '#consent, #input'),
    'chrome://settings/appearance': ('settings-ui', '#soraKairiEnabled'),
}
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


def check_browser(call, site, kept):
    call('POST', '/url', {'url': site})
    if kept:
        wait_for('the profile survived the update',
                 lambda: run(call, 'return localStorage.kept') == 'yes', 5)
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


def check_updater(call, cpu):
    """A build that can't look for updates would leave people on it forever."""
    name = FEED_NAMES[cpu]
    try:
        urllib.request.urlopen(FEED.format(name), timeout=60).close()
    except urllib.error.HTTPError:
        # The first build of a new CPU, or one published before the x64 build made
        # its release the latest, has nothing to look at yet.
        print(f'skipped the update check: the latest release has no {name}')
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
    parser.add_argument('--cpu', choices=FEED_NAMES, default='x64',
                        help='the CPU the build is for: it picks the update feed')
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
                call('POST', '/url', {'url': site})
                run(call, 'localStorage.kept = "yes"')
                time.sleep(5)  # It reaches the disk a little later.
        if args.installer:
            install(args.installer)
        with browser(args.driver, exe, profile, args.headless) as (version, call):
            if version != args.version:
                sys.exit(f'FAILED  it is {version}, not {args.version}')
            print(f'ok      version {version}')
            check_browser(call, site, bool(args.installer and args.previous))
            if args.installer:
                check_updater(call, args.cpu)
    if args.installer:
        # setup.exe returns before the files are gone, with a code of its own.
        subprocess.run([next(APP.glob('*/Installer/setup.exe')), '--uninstall',
                        '--force-uninstall'])
        wait_for('it uninstalls', lambda: not exe.exists())


if __name__ == '__main__':
    main()
