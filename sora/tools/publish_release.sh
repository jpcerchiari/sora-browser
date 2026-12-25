#!/usr/bin/env bash
# Copyright 2026 The Sora Authors
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
#   sora/tools/publish_release.sh <tag> <file>...
#
# Puts signed packages and their manifests in the release <tag>, creating it if
# needed. Needs GH_TOKEN and GH_REPO.
#
# Installed copies read their manifest from the latest release, and each platform
# is published when it's ready. So before Windows x64 or Linux make a release the
# latest, it gets the current manifests of the platforms still building: those
# point at the packages of their own release, and are replaced when it's their turn.
set -euo pipefail

tag="$1"
shift
repo="$(cd "$(dirname "$0")/../.." && pwd)"
chromium="$(cat "$repo/ungoogled-chromium/chromium_version.txt")"

gh release view "$tag" > /dev/null 2>&1 ||
  gh release create "$tag" --target "$(git -C "$repo" rev-parse HEAD)" --title "$tag" --latest=false \
    --notes "Chromium $chromium, with its security fixes. Installed copies update by themselves. Each platform's packages show up here when they are ready." ||
  gh release view "$tag" > /dev/null  # Another build created it meanwhile.
gh release upload "$tag" --clobber "$@"

leads=false
for file in "$@"; do
  case "$(basename "$file")" in
    update.json | update-linux-*.json) leads=true ;;
  esac
done
if [ "$leads" = false ]; then
  exit 0
fi

latest="$(gh release list --limit 100 --json tagName,isLatest --jq '.[] | select(.isLatest) | .tagName')"
if [ "$latest" = "$tag" ]; then
  exit 0
fi
if [ -n "$latest" ]; then
  if [ "$(printf '%s\n' "$latest" "$tag" | sort -V | tail -1)" != "$tag" ]; then
    echo "$latest is newer than $tag, and stays the latest"
    exit 0
  fi
  has() { gh release view "$tag" --json assets --jq '.assets[].name' | grep -Fxq "$1"; }
  old="$(mktemp -d)"
  gh release download "$latest" --pattern 'update*.json' --dir "$old"
  for manifest in "$old"/update*.json; do
    name="$(basename "$manifest")"
    # Without --clobber: a build that ends right now has the newer one.
    if ! has "$name"; then
      gh release upload "$tag" "$manifest" || has "$name"
      echo "$name still points at $(jq -r .url "$manifest")"
    fi
  done
fi
gh release edit "$tag" --latest
