#!/usr/bin/env bash
# Sora: Chromium ships its app icon as a compiled asset catalog (Assets.car). Rebuild it from
# the Assets.xcassets that sora/tools/apply_sora.sh copied over the Chromium one, so Finder
# and the Dock show Sora's icon. Needs Xcode (actool).
#
#   compile_app_icon.sh CHROMIUM_SRC_DIR
set -euo pipefail

_mac_theme="$1/chrome/app/theme/chromium/mac"
_out="$(mktemp -d)"
xcrun actool "$_mac_theme/Assets.xcassets" --compile "$_out" --platform macosx \
  --minimum-deployment-target 13.0 --app-icon AppIcon \
  --output-partial-info-plist "$_out/partial.plist" > /dev/null
cp "$_out/Assets.car" "$_mac_theme/Assets.car"
rm -rf "$_out"
