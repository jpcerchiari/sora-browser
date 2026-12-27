# Sora for Linux

Linux packaging for Sora, based on
[ungoogled-chromium-portablelinux](https://github.com/ungoogled-software/ungoogled-chromium-portablelinux)
(commit `e7fc918`). The build runs in a Debian trixie Docker image and produces a portable
`.tar.xz` and an `.AppImage` for x86_64.

## What differs from Windows

The Linux build applies the same patches as the Windows build, in this order:

1. ungoogled-chromium's patches.
2. portablelinux's patches ([`patches/series`](patches/series)), in place of the Windows ones.
3. The `sora/` lines of [`../patches/series`](../patches/series).
4. The fixups for platforms other than Windows in
   [`../patches/non-windows/series`](../patches/non-windows/series), shared with macOS.

Steps 3 and 4, uBlock Origin and the translator (the `[ublock_origin]` and `[bergamot_translator]` sections of `../downloads.ini`), the strings
and the icons are applied by [`../sora/tools/apply_sora.sh`](../sora/tools/apply_sora.sh), which
the macOS build uses too.

kAIri runs as on Windows (`sora/kairi-posix.patch`): it looks for the agents in `PATH` and
`~/.local/bin`, and opens their installer and sign-in in `xdg-terminal-exec`, `$TERMINAL` or
the first terminal it finds. Alt+1..0 picks a space, as on Windows; Ctrl+1..9 still picks a tab.

Policies go in `/etc/sora-browser/policies/{managed,recommended}/*.json`; Sora ignores
`/etc/chromium/policies`, which belongs to the distribution's Chromium.

The built-in updater (`sora/updater-posix.patch`) updates the `.tar.xz` in place when its
folder and the folder above it are yours (`~/.local/opt/sora-browser`, for instance): it unpacks
the new version next to it and swaps the two folders, keeping the old one as `<folder>.old` until
the next start. From an AppImage, it replaces the AppImage file. Copies a package manager
installed (folders you can't write to) are left to it. The AppImage also carries update
information for [AppImageUpdate](https://github.com/AppImageCommunity/AppImageUpdate).

What does not exist on Linux yet: **arm64.** There is no prebuilt clang or rust for Linux arm64,
so they would have to be built from source.

## Building locally

You need Docker and about 100 GB of free disk space. Do not build from a Windows drive mounted in
WSL (`/mnt/c`, `/mnt/f`): Chromium's file I/O over that mount is very slow. Clone the repository
into the Linux file system:

```sh
git clone --recurse-submodules https://github.com/jpcerchiari/sora-browser.git
cd sora-browser
linux/scripts/docker-build.sh        # sources, patches, toolchain and build (several hours)
linux/package/docker-package.sh      # linux/build/release/sora-browser_<version>_linux_x86_64.*
```

The build stays in `linux/build`. Running `docker-build.sh` again keeps the sources and patches
(the `.downloaded.stamp` and `.patched.stamp` files in `linux/build/src`) and resumes the build.

## GitHub Actions

[`build-linux`](../.github/workflows/build-linux.yml) runs on every pushed tag and on demand.
It splits the build into chained jobs of up to 5 hours each, passing the build tree on as an
artifact. On a tag, it adds the AppImage, its `.zsync` file and the `.tar.xz` to that tag's
release, with their signed update manifests when the `SORA_UPDATE_KEY` secret is set.

## Updating

When ungoogled-chromium moves to a new Chromium version, compare `patches/`, `scripts/`,
`docker/` and `flags.linux.gn` with the portablelinux commit for that version and bring over its
changes. Then check that the Sora patches still apply to the Linux series:

```sh
python3 sora/tools/check_patches.py --linux
```

`check_patches.py` needs patch files with LF line endings, so run it from a Linux checkout.
