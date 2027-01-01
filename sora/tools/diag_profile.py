"""How often a value written in one run is missing in the next, same version. Keeps the files."""
import http.server, shutil, sys, threading
from pathlib import Path
import smoke_test as t

driver, new = sys.argv[1:3]
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), t.Page)
threading.Thread(target=server.serve_forever, daemon=True).start()
site = f'http://127.0.0.1:{server.server_port}/'
exe = t.APP / 'chrome.exe'
root = Path('profiles').resolve()
keep = Path('kept').resolve()
t.install(new)
lost = 0
for i in range(20):
    p = root / str(i)
    with t.browser(driver, exe, str(p), False) as (version, call):
        call('POST', '/url', {'url': site})
        t.run(call, 'localStorage.kept = "yes"; document.cookie = "kept=yes; max-age=9999"')
    shutil.copytree(p / 'Default/Local Storage', keep / f'{i}-written')
    with t.browser(driver, exe, str(p), False) as (version, call):
        call('POST', '/url', {'url': site})
        r = t.run(call, 'return [localStorage.kept, document.cookie, Object.keys(localStorage).length]')
    shutil.copytree(p / 'Default/Local Storage', keep / f'{i}-read')
    lost += r[0] != 'yes'
    print(f'{version} #{i} {r}', flush=True)
print(f'lost {lost} of 20 site={site}')
