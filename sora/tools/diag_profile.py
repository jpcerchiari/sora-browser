"""How often a value written in one run is missing in the next, written by the old version."""
import http.server, shutil, sys, threading
from pathlib import Path
import smoke_test as t

driver, old, new = sys.argv[1:4]
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), t.Page)
threading.Thread(target=server.serve_forever, daemon=True).start()
site = f'http://127.0.0.1:{server.server_port}/'
exe = t.APP / 'chrome.exe'
root = Path('profiles').resolve()
keep = Path('kept').resolve()
N = 20


def read(p):
    with t.browser(driver, exe, str(p), False) as (version, call):
        call('POST', '/url', {'url': site})
        r = t.run(call, 'return [localStorage.kept, document.cookie]')
    return version, r


t.install(old)
for i in range(N):
    p = root / str(i)
    with t.browser(driver, exe, str(p), False) as (version, call):
        call('POST', '/url', {'url': site})
        t.run(call, 'localStorage.kept = "yes"; document.cookie = "kept=yes; max-age=9999"')
    shutil.copytree(p / 'Default/Local Storage', keep / f'{i}-written')
    shutil.copytree(p, root / f'{i}-same')
same = [read(root / f'{i}-same') for i in range(N)]
t.install(new)
updated = [read(root / str(i)) for i in range(N)]
for i in range(N):
    shutil.copytree(root / str(i) / 'Default/Local Storage', keep / f'{i}-read')
    print(f'#{i} same {same[i]} updated {updated[i]}')
print('lost same', sum(r[1][0] != 'yes' for r in same), 'updated', sum(r[1][0] != 'yes' for r in updated))
