#!/usr/bin/env python3
"""Confere se os patches do Sora aplicam sobre a versão do ungoogled-chromium, como no build.

Monta uma árvore parcial (minitree.py) com todos os arquivos que os patches em patches/sora/
tocam, já com os patches anteriores da série, e aplica cada patch do Sora com
`patch -p1 --ignore-whitespace --forward`, o mesmo comando do build.py.

    python3 sora/tools/check_patches.py
    python3 sora/tools/check_patches.py --linux   # série do Linux (linux/patches)
    python3 sora/tools/check_patches.py --mac     # série do macOS (mac/patches)
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).resolve().parent


def sora_patches(other_platform):
    """Caminhos, relativos ao repositório, dos patches do Sora (e, fora do Windows, dos ajustes)."""
    def listed(series, prefix=""):
        lines = (REPO / series).read_text(encoding="utf-8").splitlines()
        return [str(Path(series).parent / l.strip()) for l in lines if l.strip().startswith(prefix)
                and not l.strip().startswith("#")]
    patches = listed("patches/series", "sora/")
    return patches + listed("patches/non-windows/series") if other_platform else patches


def touched_files(patch):
    text = (REPO / patch).read_text(encoding="utf-8")
    return {m for m in re.findall(r"^--- a/(\S+)", text, re.M)}


def created_files(patch):
    text = (REPO / patch).read_text(encoding="utf-8")
    return set(re.findall(r"^--- /dev/null\n\+\+\+ b/(\S+)", text, re.M))


def main():
    platform = "linux" if "--linux" in sys.argv[1:] else "mac" if "--mac" in sys.argv[1:] else "windows"
    env = dict(os.environ, SORA_PLATFORM=platform)
    patches = sora_patches(platform != "windows")
    if not patches:
        sys.exit("nenhum patch sora/ em patches/series")
    # Arquivos criados por um patch do Sora (e alterados por outro depois) não existem no
    # Chromium: quem os cria é o próprio patch, aplicado na ordem da série.
    created = set().union(*(created_files(p) for p in patches))
    files = sorted(set().union(*(touched_files(p) for p in patches)) - created)
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        subprocess.run([sys.executable, str(TOOLS / "minitree.py"), str(tree), "--upto", str(Path(patches[0]).relative_to("patches")), *files],
                       check=True, stdout=subprocess.DEVNULL, env=env)
        failed = []
        for patch in patches:
            result = subprocess.run(
                ["patch", "-p1", "--ignore-whitespace", "--forward", "--no-backup-if-mismatch",
                 "-d", str(tree), "-i", str(REPO / patch)],
                capture_output=True, text=True)
            status = "ok" if result.returncode == 0 else "FALHOU"
            print(f"{status:7} {patch}")
            if result.returncode:
                print(result.stdout + result.stderr)
                failed.append(patch)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
