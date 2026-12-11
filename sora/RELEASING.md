# Releasing Sora

Sora has no Safe Browsing and runs web pages, so the rule that matters most is: **a Chromium
security fix reaches users within days**. `check-upstream` opens an issue when
ungoogled-chromium-windows has a newer Chromium than ours.

## Updating Chromium

1. Merge the new ungoogled-chromium-windows tag (it brings the submodule, `downloads.ini` and the
   Windows patches), then set `revision.txt` back to 1:

   ```
   git fetch https://github.com/ungoogled-software/ungoogled-chromium-windows.git refs/tags/<tag>:refs/upstream/new
   git merge refs/upstream/new
   ```

2. `python sora/tools/check_patches.py` lists the Sora patches that no longer apply. Fix those.
3. Build, then run `sora_unittests` and `sora_browsertests` (see `sora/README.md`).
4. Go through [`docs/roteiro-de-testes.md`](../docs/roteiro-de-testes.md): installing, updating
   from the previous release with a real profile, and everyday sites at least.

## Publishing

1. On the same Chromium, raise `revision.txt`: the updater only installs a higher version, which
   `sora/tools/sora_version.py` makes from it.
2. Push a tag `<chromium>-<ungoogled revision>.<revision.txt>`, such as `159.0.8154.58-1.1`.
3. `publish-release` waits for the three Windows builds, signs `update.json`, `update-x86.json` and
   `update-arm64.json`, and publishes them with the installers. Every installed Sora looks for them
   in the **latest** release, so never mark as latest a release without them.
4. Check that https://github.com/jpcerchiari/sora-browser/releases/latest/download/update.json
   opens, and that an installed older Sora updates.

### The update key

`keys/sora-update-ed25519.key` signs the updates; git ignores it. Keep an offline copy: installed
copies only trust this key, so without it they never update again, and whoever has it can ship an
update to everyone.

The workflow reads it from the `SORA_UPDATE_KEY` Actions secret (Settings > Secrets and variables >
Actions, with the file's content). To keep the key off GitHub, sign on your own machine instead and
upload the manifests to the release:

```
python sora/tools/sign_update.py sign sora-browser_<tag>_installer_x64.exe
```

## Windows signature (not set up)

The installers have no Authenticode signature, so SmartScreen may warn people. This is separate
from the update key, and needs an account in the maintainer's name:

- **SignPath Foundation**: free for open source; signs on its own servers, from the CI build, after
  an approval of the project.
- **An OV certificate** from a certificate authority: paid, with the key on a token or in the cloud.
- Azure Artifact Signing takes individuals only from the United States and Canada.

Once there is one, sign in `publish-release` **before** "Sign the updates": signing changes the
file, and `update.json` carries its hash. Programs inside the installer (`chrome.exe`, `setup.exe`)
must be signed during the build, before `mini_installer` packs them.
