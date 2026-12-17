# Sora for macOS

macOS packaging for Sora, based on
[ungoogled-chromium-macos](https://github.com/ungoogled-software/ungoogled-chromium-macos)
(tag `157.0.8103.78-1.1`). It produces a `.dmg` for Apple Silicon (`arm64`) and one for Intel
Macs (`x86_64`).

## What differs from upstream

- The patches are applied in this order: ungoogled-chromium's, the macOS ones
  ([`patches/series`](patches/series)), then [`../sora/tools/apply_sora.sh`](../sora/tools/apply_sora.sh),
  which adds uBlock Origin, the `sora/` patches, the fixups in
  [`../patches/non-windows`](../patches/non-windows/series), the strings and the icons (the
  same script as the Linux build).
- `patches/ungoogled-chromium/macos/set-bundle-identifier.patch` no longer changes the bundle
  identifier: Sora's `BRANDING` sets `org.sorabrowser.Sora`.
- [`compile_app_icon.sh`](compile_app_icon.sh) rebuilds `Assets.car` from Sora's icon with
  `actool`, since Chromium ships that asset catalog already compiled. The icon PNGs and
  `app.icns` come from `sora/tools/render_icons.py`.
- The app and its helpers are named after `PRODUCT_FULLNAME` (`Sora Browser.app`).
- Without a Developer ID certificate in the repository secrets, the CI signs the app ad hoc
  and skips notarization.

The built-in updater (`sora/updater-posix.patch`) works when the app sits in a folder you can
write to, such as `/Applications`, and not where macOS translocates apps left in Downloads. It
mounts the new `.dmg`, copies the app next to the current one and swaps them in one rename. kAIri
opens its installer and sign-in in Terminal.

kAIri opens with Cmd+K and Control+1..0 picks a space (Option+digit types characters on a Mac).
If Mission Control's "Switch to Desktop" shortcuts are on, macOS takes Control+1..9 first: turn
them off in System Settings → Keyboard → Keyboard Shortcuts → Mission Control. kAIri's shortcut
can be changed in Settings → Appearance → Keyboard shortcuts.

An app signed ad hoc gets a new signature with each version, so macOS asks again for the
permissions it had (camera, microphone and so on) after an update. A Developer ID keeps them.

## Opening an app signed ad hoc

macOS blocks apps that Apple has not notarized. On first launch, open
**System Settings → Privacy & Security** and click **Open Anyway** next to the message about
Sora, or run:

```sh
xattr -cr "/Applications/Sora Browser.app"
```

## Building locally

You need Xcode, Homebrew (`brew install coreutils go ninja esbuild typescript`), Python 3 and
about 100 GB of free disk space.

```sh
git clone --recurse-submodules https://github.com/jpcerchiari/sora-browser.git
cd sora-browser
chmod +x mac/*.sh mac/*.py
MACOS_AD_HOC_SIGNING=1 mac/build.sh arm64    # or x86_64
```

The disk image is written to `mac/build/`. `mac/build.sh -d` uses the source tarball instead of
cloning Chromium.

## GitHub Actions

[`build-macos`](../.github/workflows/build-macos.yml) runs on every pushed tag and on demand,
on GitHub's free macOS runners (`macos-26`, Apple Silicon; the Intel build is cross-compiled).
Each architecture is split into up to 20 chained jobs of about 5 hours, passing the build tree
on as an artifact. On a tag, the disk images are added to that tag's release.

To sign and notarize, add these repository secrets (an Apple Developer account is needed):
`PROD_MACOS_CERTIFICATE` (the Developer ID `.p12`, base64), `PROD_MACOS_CERTIFICATE_PWD`,
`PROD_MACOS_CERTIFICATE_NAME`, `PROD_MACOS_CI_KEYCHAIN_PWD`,
`PROD_MACOS_NOTARIZATION_APPLE_ID`, `PROD_MACOS_NOTARIZATION_TEAM_ID` and
`PROD_MACOS_NOTARIZATION_PWD`.

## Updating

When ungoogled-chromium moves to a new Chromium version, take the files from the matching
ungoogled-chromium-macos tag and keep the changes marked `Sora:` in the scripts. Then check that
the Sora patches still apply to the macOS series (from a checkout with LF line endings):

```sh
python3 sora/tools/check_patches.py --mac
```
