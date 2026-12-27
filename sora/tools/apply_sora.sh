#!/bin/bash
# Applies Sora to a Chromium tree that already has ungoogled-chromium's and the platform's
# patches, as build.py does on Windows: uBlock Origin, the translator, the sora/ patches of patches/series,
# the fixups for platforms other than Windows (patches/non-windows), strings and icons.
# Used by the Linux (linux/scripts/shared.sh) and macOS (mac/) builds.
#
#   sora/tools/apply_sora.sh SRC_DIR DOWNLOAD_CACHE
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
src="$1"
cache="$2"
work="$cache/sora"
utils="$repo/ungoogled-chromium/utils"
mkdir -p "$work"

# uBlock Origin and the translator: their sections of downloads.ini (the rest is Windows
# tooling). downloads.py checks the hashes; its tar-based unpack can't read zips on Linux,
# so unzip here.
python3 - "$repo/downloads.ini" "$work/downloads.ini" <<'PY'
import configparser, sys
src = configparser.RawConfigParser()
src.read(sys.argv[1], encoding="utf-8")
out = configparser.RawConfigParser()
for name in ("ublock_origin", "bergamot_translator"):
    out[name] = src[name]
with open(sys.argv[2], "w", encoding="utf-8") as f:
    out.write(f)
PY
python3 "$utils/downloads.py" retrieve -i "$work/downloads.ini" -c "$cache"
python3 - "$work/downloads.ini" "$cache" "$src" <<'PY'
import configparser, shutil, sys, tarfile, zipfile
from pathlib import Path
ini = configparser.ConfigParser()
ini.read(sys.argv[1], encoding="utf-8")
section = ini["ublock_origin"]
prefix = section["strip_leading_dirs"].rstrip("/") + "/"
out = Path(sys.argv[3]) / section["output_path"]
shutil.rmtree(out, ignore_errors=True)
with zipfile.ZipFile(Path(sys.argv[2]) / section["download_filename"]) as archive:
    for entry in archive.infolist():
        name = entry.filename
        if entry.is_dir() or not name.startswith(prefix):
            continue
        target = out / name[len(prefix):]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(archive.read(entry))
assert (out / "manifest.json").is_file(), out

section = ini["bergamot_translator"]
prefix = section["strip_leading_dirs"].rstrip("/") + "/"
out = Path(sys.argv[3]) / section["output_path"]
shutil.rmtree(out, ignore_errors=True)
with tarfile.open(Path(sys.argv[2]) / section["download_filename"]) as archive:
    for entry in archive:
        if not entry.isfile() or not entry.name.startswith(prefix):
            continue
        target = out / entry.name[len(prefix):]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(archive.extractfile(entry).read())
assert (out / "worker/bergamot-translator-worker.wasm").is_file(), out
PY

rm -rf "$work/patches" && mkdir -p "$work/patches"
ln -s "$repo/patches/sora" "$work/patches/sora"
grep '^sora/' "$repo/patches/series" > "$work/patches/series"
python3 "$utils/patches.py" apply "$src" "$work/patches" "$repo/patches/non-windows"

python3 "$repo/sora/tools/rebrand_strings.py" "$src"
python3 "$repo/sora/tools/sora_version.py" "$src"
cp -R "$repo/sora/branding/theme/." "$src/chrome/app/theme/"
