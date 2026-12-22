# Copyright 2026 The Sora Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
"""Signs Sora's packages for the built-in updater and writes their manifests.

    python sora/tools/sign_update.py keygen
    python sora/tools/sign_update.py sign <package>... [--tag <release tag>]

Each package gets a manifest next to it, which the copies installed from that
kind of package read from the latest GitHub release
(https://github.com/jpcerchiari/sora-browser/releases/latest/download/<name>):

    sora-browser_*_installer_x64.exe       update.json
    sora-browser_*_installer_<cpu>.exe     update-<cpu>.json (x86, arm64)
    sora-browser_*_linux_<arch>.tar.xz     update-linux-<arch>.json
    sora-browser_*_linux_<arch>.AppImage   update-linux-<arch>-appimage.json
    sora-browser_*_macos_<cpu>.dmg         update-macos-<cpu>.json (x86_64: x64)

The names are the ones FeedName() returns in chrome/browser/sora/sora_updater_*.
The private key lives in keys/sora-update-ed25519.key, outside git; the release
workflow takes it from the SORA_UPDATE_KEY secret.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import sora_version

ROOT = Path(__file__).resolve().parents[2]
KEY_PATH = ROOT / 'keys' / 'sora-update-ed25519.key'
REPO = 'jpcerchiari/sora-browser'

# Ed25519 (RFC 8032), pure Python: it only signs one short message per release.
_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _recover_x(y, sign):
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P)
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P:
        x = x * _I % _P
    if x & 1 != sign:
        x = _P - x
    return x


_BY = 4 * pow(5, _P - 2, _P) % _P
_B = (_recover_x(_BY, 0), _BY, 1, _recover_x(_BY, 0) * _BY % _P)


def _add(a, b):
    x1, y1, z1, t1 = a
    x2, y2, z2, t2 = b
    aa = (y1 - x1) * (y2 - x2) % _P
    bb = (y1 + x1) * (y2 + x2) % _P
    c = 2 * t1 * t2 * _D % _P
    d = 2 * z1 * z2 % _P
    e, f, g, h = bb - aa, d - c, d + c, bb + aa
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _mul(s, p):
    q = (0, 1, 1, 0)
    while s:
        if s & 1:
            q = _add(q, p)
        p = _add(p, p)
        s >>= 1
    return q


def _encode(p):
    x, y, z, _ = p
    zi = pow(z, _P - 2, _P)
    x, y = x * zi % _P, y * zi % _P
    return int.to_bytes(y | ((x & 1) << 255), 32, 'little')


def _secret(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], 'little')
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(seed):
    return _encode(_mul(_secret(seed)[0], _B))


def sign(seed, message):
    a, prefix = _secret(seed)
    pub = _encode(_mul(a, _B))
    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), 'little') % _L
    big_r = _encode(_mul(r, _B))
    k = int.from_bytes(hashlib.sha512(big_r + pub + message).digest(),
                       'little') % _L
    return big_r + int.to_bytes((r + k * a) % _L, 32, 'little')


def _self_check():
    seed = bytes.fromhex(
        '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60')
    assert public_key(seed).hex() == (
        'd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a')
    assert sign(seed, b'').hex() == (
        'e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155'
        '5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b')
    for package, manifest in [
            ('sora-browser_1-1.1_installer_x64.exe', 'update.json'),
            ('sora-browser_1-1.1_installer_arm64.exe', 'update-arm64.json'),
            ('sora-browser_1-1.1_linux_x86_64.tar.xz', 'update-linux-x86_64.json'),
            ('sora-browser_1-1.1_linux_x86_64.AppImage',
             'update-linux-x86_64-appimage.json'),
            ('sora-browser_1-1.1_macos_arm64.dmg', 'update-macos-arm64.json'),
            ('sora-browser_1-1.1_macos_x64.dmg', 'update-macos-x64.json'),
            ('sora-browser_1-1.1_macos_x86_64.dmg', 'update-macos-x64.json')]:
        assert manifest_name(package) == manifest, package
        assert release_tag(package) == '1-1.1', package


def update_message(version, digest_hex):
    return f'sora-update:{version}:{digest_hex}'.encode()


def keygen(_):
    if KEY_PATH.exists():
        sys.exit(f'{KEY_PATH} already exists; refusing to overwrite it.')
    KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    seed = os.urandom(32)
    KEY_PATH.write_text(seed.hex() + '\n')
    print('private key:', KEY_PATH)
    print('public key (kPublicKey in sora_updater.cc):', public_key(seed).hex())


PACKAGE = re.compile(r'sora-browser_(?P<tag>.+)_(?:'
                     r'installer_(?P<win>x64|x86|arm64)\.exe|'
                     r'linux_(?P<linux>x86_64|arm64)\.(?P<kind>tar\.xz|AppImage)|'
                     r'macos_(?P<mac>x86_64|x64|arm64)\.dmg)')


def _package(name):
    match = PACKAGE.fullmatch(name)
    if not match:
        sys.exit(f'unexpected package name: {name}')
    return match


def manifest_name(package_name):
    m = _package(package_name)
    if m['win']:
        return 'update.json' if m['win'] == 'x64' else f'update-{m["win"]}.json'
    if m['linux']:
        appimage = '-appimage' if m['kind'] == 'AppImage' else ''
        return f'update-linux-{m["linux"]}{appimage}.json'
    # The macOS build names its package x86_64; FeedName() asks for x64.
    cpu = 'x64' if m['mac'] == 'x86_64' else m['mac']
    return f'update-macos-{cpu}.json'


def release_tag(package_name):
    return _package(package_name)['tag']


def sign_installers(args):
    seed = bytes.fromhex(
        (os.environ.get('SORA_UPDATE_KEY') or KEY_PATH.read_text()).strip())
    for installer in args.installers:
        sign_installer(Path(installer).resolve(), seed, args.tag)


def sign_installer(installer, seed, tag):
    version = sora_version.current()
    digest = hashlib.sha256()
    with installer.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            digest.update(chunk)
    tag = tag or release_tag(installer.name)
    manifest = {
        'version': version,
        'url': f'https://github.com/{REPO}/releases/download/{tag}/'
               f'{installer.name}',
        'size': installer.stat().st_size,
        'sha256': digest.hexdigest(),
        'signature': base64.b64encode(
            sign(seed, update_message(version,
                                      digest.hexdigest()))).decode(),
    }
    out = installer.with_name(manifest_name(installer.name))
    out.write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))
    print(f'\nUpload {installer.name} and {out.name} to release "{tag}" '
          f'and mark it as the latest release.')


def main():
    _self_check()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(required=True)
    sub.add_parser('keygen').set_defaults(func=keygen)
    p = sub.add_parser('sign')
    p.add_argument('installers', nargs='+', metavar='package')
    p.add_argument('--tag')
    p.set_defaults(func=sign_installers)
    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
