#!/usr/bin/env python3
# Copyright 2026 The Sora Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
"""Brings the newest ungoogled-chromium-windows into the working tree, if it has
a newer Chromium, and commits it. The release workflow runs it every day.

    python3 sora/tools/update_upstream.py [tag]

Exits with 1, leaving the problem in the output, when their changes conflict with
ours or a Sora patch stops applying. Prints `tag=<release tag>` after a commit, and
nothing when there's nothing new.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = 'https://github.com/ungoogled-software/ungoogled-chromium-windows.git'
BASE = ROOT / 'sora' / 'upstream.txt'
# What's only ours. GitHub also refuses workflow changes pushed by a workflow.
OURS = ('.github', 'README.md', 'revision.txt')


def git(*args, check=True):
    return subprocess.run(['git', '-C', str(ROOT), *args], check=check, text=True,
                          stdout=subprocess.PIPE).stdout.strip()


def version(tag):
    return tuple(int(n) for n in re.split(r'[.-]', tag))


def newest(tags):
    return max((t for t in tags if re.fullmatch(r'\d+(\.\d+){3}-\d+\.\d+', t)), key=version)


def main():
    assert newest(['158.0.8127.9-1.1', '158.0.8127.36-1.1', 'x']) == '158.0.8127.36-1.1'
    if git('status', '--porcelain', '--untracked-files=no'):
        sys.exit('commit your changes first')
    tag = sys.argv[1] if len(sys.argv) > 1 else newest(
        line.split('refs/tags/')[1]
        for line in git('ls-remote', '--tags', '--refs', UPSTREAM).splitlines())
    submodule = ROOT / 'ungoogled-chromium'
    ours = (submodule / 'chromium_version.txt').read_text().strip()
    if version(tag.split('-')[0]) <= version(ours):
        print(f'Chromium {ours} is current (they have {tag})', file=sys.stderr)
        return

    git('fetch', '-q', UPSTREAM, f'refs/tags/{tag}')
    theirs = git('rev-parse', 'FETCH_HEAD^{commit}')
    base = BASE.read_text().strip()
    git('fetch', '-q', UPSTREAM, base)
    # Their changes as one commit: a merge would push their workflow commits.
    squashed = git('commit-tree', f'{theirs}^{{tree}}', '-p', base, '-m', tag)
    git('cherry-pick', '--no-commit', squashed, check=False)
    git('checkout', 'HEAD', '--', *OURS)
    for path in git('diff', '--cached', '--name-only', '--diff-filter=A', '--', *OURS).splitlines():
        git('rm', '-qf', path)
    conflicts = git('diff', '--name-only', '--diff-filter=U')
    if conflicts:
        sys.exit(f'{tag} conflicts with our changes in:\n{conflicts}')

    git('submodule', 'update', '-q', '--init', 'ungoogled-chromium')
    (ROOT / 'revision.txt').write_text('1\n')
    BASE.write_text(theirs + '\n')
    subprocess.run([sys.executable, str(ROOT / 'sora/tools/check_patches.py')], check=True,
                   stdout=sys.stderr)
    git('commit', '-qam', f'chore(build): update chromium to {tag.split("-")[0]}')
    print(f'tag={tag.split("-")[0]}-{(submodule / "revision.txt").read_text().strip()}.1')


if __name__ == '__main__':
    main()
