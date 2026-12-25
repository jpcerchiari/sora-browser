# Releasing Sora

Sora has no Safe Browsing and runs web pages, so the rule that matters most is: **a Chromium
security fix reaches users within days**. That runs by itself, on GitHub Actions.

## What happens every day

`release` (`.github/workflows/release.yml`):

1. **Looks** for an ungoogled-chromium-windows release with a newer Chromium and brings its changes
   in (`sora/tools/update_upstream.py`). Ours in `.github`, `README.md` and `revision.txt` stay.
2. **Checks** that every Sora patch still applies.
3. **Builds** x64, x86 and ARM64.
4. **Tests** each on a clean Windows (`sora/tools/smoke_test.py`): it installs over the latest
   release, keeps the profile, opens the web and Sora's own pages, uBlock Origin blocks, it can look
   for updates, and it uninstalls.
   The Linux package is opened and used the same way, without installing. macOS has no test.
5. **Publishes** what passed, signed. Windows and Linux don't wait for each other; macOS waits for
   Windows x64. Installed copies then update by themselves.
6. **Merges** the update into `main`, so whatever is in `main` ships with the next Chromium.

When a step fails it opens an issue and publishes nothing for that build. The usual reason is a new
**major** version of Chromium, which moves code that Sora's patches change. Versions inside the same
major, which carry most of the security fixes, seldom do.

## Fixing a failed update

1. `python sora/tools/update_upstream.py` on a new branch stops with the update in the working tree
   and lists the patches that no longer apply. Fix those, and commit.
2. Run `build-x64` on the branch: it builds and tests, and publishes nothing. If the compiler
   stopped it, that shows where.
3. Merge into `main`, and push the tag `<chromium>-<ungoogled revision>.<revision.txt>`, such as
   `159.0.8154.58-1.1`. `release` builds, tests and publishes that commit.

`release` tries each version once. To repeat one that failed for another reason, delete its
`auto/<tag>` branch and run the workflow again.

If only the macOS upload failed, the packages are still in that run. Run `build-macos` with the
release's tag and the run's id: it signs and uploads them without building again.

## Releasing a change of Sora's

On the same Chromium, raise `revision.txt` (the updater only installs a higher version, which
`sora/tools/sora_version.py` makes from it), merge, and push the tag.

Every installed Sora looks for its manifest in the **latest** release (`update.json` on Windows
x64, `update-linux-x86_64.json`, `update-macos-arm64.json` and so on: the list is in
`sora/tools/sign_update.py`): never mark as latest one without them. Platforms end at different
times, so `sora/tools/publish_release.sh` first copies in the manifests of the ones still building,
which keep pointing at their previous packages.

### The update key

`keys/sora-update-ed25519.key` signs the updates; git ignores it. Keep an offline copy: installed
copies only trust this key, so without it they never update again, and whoever has it can ship an
update to everyone.

The workflow reads it from the `SORA_UPDATE_KEY` Actions secret (Settings > Secrets and variables >
Actions, with the file's content). Without it nothing is published. To
sign on your own machine instead, for a release made by hand:

```
python sora/tools/sign_update.py sign sora-browser_<tag>_installer_x64.exe \
    sora-browser_<tag>_linux_x86_64.tar.xz sora-browser_<tag>_linux_x86_64.AppImage \
    sora-browser_<tag>_macos_arm64.dmg sora-browser_<tag>_macos_x86_64.dmg
```

## Windows signature (not set up)

The installers have no Authenticode signature, so SmartScreen may warn people. This is separate
from the update key, and needs an account in the maintainer's name:

- **SignPath Foundation**: free for open source; signs on its own servers, from the CI build, after
  an approval of the project.
- **An OV certificate** from a certificate authority: paid, with the key on a token or in the cloud.
- Azure Artifact Signing takes individuals only from the United States and Canada.

Once there is one, sign in `publish.yml` **before** "Sign the update": signing changes the
file, and `update.json` carries its hash. Programs inside the installer (`chrome.exe`, `setup.exe`)
must be signed during the build, before `mini_installer` packs them.
