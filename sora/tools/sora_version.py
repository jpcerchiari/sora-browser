#!/usr/bin/env python3
# Copyright 2026 The Sora Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
"""The version Sora reports, and what the updater compares.

Sora's releases on the same Chromium need different versions, so PATCH carries
Chromium's and ours: 159.0.8154.58, revision 1 -> 159.0.8154.5801. The revision
is in revision.txt: raise it on every release, back to 1 when Chromium changes.

    python sora/tools/sora_version.py            # prints it
    python sora/tools/sora_version.py SRC_DIR    # writes SRC_DIR/chrome/VERSION
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def sora_version(chromium, revision):
    major, minor, build, patch = chromium.strip().split('.')
    revision = int(revision)
    # Windows keeps each part of a version in 16 bits.
    if not 1 <= revision <= 99 or int(patch) * 100 + revision > 65535:
        sys.exit(f'bad version: {chromium.strip()} revision {revision}')
    return f'{major}.{minor}.{build}.{int(patch) * 100 + revision}'


def current():
    return sora_version((ROOT / 'ungoogled-chromium' / 'chromium_version.txt').read_text(),
                        (ROOT / 'revision.txt').read_text())


if __name__ == '__main__':
    assert sora_version('157.0.8103.78\n', '1\n') == '157.0.8103.7801'
    if len(sys.argv) > 1:
        names = ('MAJOR', 'MINOR', 'BUILD', 'PATCH')
        (Path(sys.argv[1]) / 'chrome' / 'VERSION').write_bytes(
            ''.join(f'{n}={v}\n' for n, v in zip(names, current().split('.'))).encode())
    print(current())
