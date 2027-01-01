"""Where a value written before the update gets lost, if it does: the disk or the new version."""
import http.server, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
import smoke_test as t

driver, old, new = sys.argv[1:4]
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), t.Page)
threading.Thread(target=server.serve_forever, daemon=True).start()
site = f'http://127.0.0.1:{server.server_port}/'
exe = t.APP / 'chrome.exe'
root = Path(tempfile.mkdtemp())

def on_disk(profile):
    hits = []
    for f in (profile / 'Default/Local Storage').rglob('*'):
        try:
            if f.is_file() and b'kept' in f.read_bytes():
                hits.append(f.name)
        except OSError as e:
            hits.append(f'{f.name}:{type(e).__name__}')
    return hits

def read(profile):
    with t.browser(driver, exe, str(profile), False) as (version, call):
        call('POST', '/url', {'url': site})
        seen = []
        for _ in range(4):
            seen.append(t.run(call, 'return localStorage.kept'))
            time.sleep(1)
    return version, seen

t.install(old)
made = []
for i in range(4):
    for wait in (0, 5, 20):
        p = root / f'{wait}-{i}'
        with t.browser(driver, exe, str(p), False) as (version, call):
            call('POST', '/url', {'url': site})
            t.run(call, 'localStorage.kept = "yes"')
            time.sleep(wait)
            before = on_disk(p)
        after = on_disk(p)
        shutil.copytree(p, root / f'{wait}-{i}-control', ignore_dangling_symlinks=True) if i < 2 else None
        made.append((wait, i, p))
        print(f'wrote {version} wait={wait} #{i} disk before close={before} after={after}', flush=True)
for wait, i, p in made:
    if i < 2:
        print(f'control wait={wait} #{i}', *read(root / f'{wait}-{i}-control'), flush=True)
t.install(new)
for wait, i, p in made:
    print(f'updated wait={wait} #{i}', *read(p), flush=True)
