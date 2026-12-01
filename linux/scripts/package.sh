#!/bin/bash
set -euo pipefail

_current_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" &>/dev/null && pwd)"
_root_dir="$(cd "$_current_dir/.." && pwd)"
_build_dir="$_root_dir/build"
_release_dir="$_build_dir/release"
_app_dir="$_release_dir/sora-browser.AppDir"
_repo_dir="$(cd "$_root_dir/.." && pwd)"

_chromium_version=$(cat "$_repo_dir/ungoogled-chromium/chromium_version.txt")
_ungoogled_revision=$(cat "$_repo_dir/ungoogled-chromium/revision.txt")
_sora_revision=$(cat "$_repo_dir/revision.txt")

_app_name="sora-browser"
# same version scheme as package.py on Windows: sora-browser_157.0.8103.78-1.1_...
_version="$_chromium_version-$_ungoogled_revision.$_sora_revision"

_arch=$(cat "$_build_dir/src/out/Default/args.gn" \
                | grep ^target_cpu \
                | tail -1 \
                | sed 's/.*=//' \
                | cut -d'"' -f2)

if [ "$_arch" = "x64" ]; then
    _arch="x86_64"
fi

_release_name="${_app_name}_${_version}_linux_${_arch}"
# AppImageUpdate reads this to fetch new versions from the latest GitHub release
_update_info="gh-releases-zsync|jpcerchiari|sora-browser|latest|${_app_name}_*_linux_${_arch}.AppImage.zsync"
_tarball_name="${_release_name}"
_tarball_dir="$_release_dir/$_tarball_name"

_files="chrome
chrome_100_percent.pak
chrome_200_percent.pak
chrome_crashpad_handler
chromedriver
chrome-wrapper
icudtl.dat
libEGL.so
libGLESv2.so
libqt5_shim.so
libqt6_shim.so
libvk_swiftshader.so
libvulkan.so.1
locales/
product_logo_48.png
resources.pak
v8_context_snapshot.bin
vk_swiftshader_icd.json
xdg-mime
xdg-settings"

echo "copying release files and creating $_tarball_name.tar.xz"

mkdir -p "$_tarball_dir"

for file in $_files; do
    cp -r "$_build_dir/src/out/Default/$file" "$_tarball_dir" &
done
wait
# Sora: uBlock Origin is loaded from <dir of chrome>/resources/ublock_origin
mkdir -p "$_tarball_dir/resources"
cp -r "$_build_dir/src/out/Default/resources/ublock_origin" "$_tarball_dir/resources/"

_size="$(du -sk "$_tarball_dir" | cut -f1)"

pushd "$_release_dir"

tar vcf - "$_tarball_name" \
    | pv -s"${_size}k" \
    | xz -e9 > "$_release_dir/$_tarball_name.tar.xz" &

# create AppImage
rm -rf "$_app_dir"
mkdir -p "$_app_dir/opt/sora-browser/" "$_app_dir/usr/share/icons/hicolor/256x256/apps/"
cp -r "$_tarball_dir"/* "$_app_dir/opt/sora-browser/"
cp "$_root_dir/package/sora-browser.desktop" "$_app_dir"
sed -i -e 's|Exec=sora-browser|Exec=AppRun|g' "$_app_dir/sora-browser.desktop"

cat > "$_app_dir/AppRun" <<'EOF'
#!/bin/sh
THIS="$(readlink -f "${0}")"
HERE="$(dirname "${THIS}")"
export LD_LIBRARY_PATH="${HERE}"/usr/lib:$PATH
export CHROME_WRAPPER="${THIS}"
"${HERE}"/opt/sora-browser/chrome "$@"
EOF
chmod a+x "$_app_dir/AppRun"

cp "$_repo_dir/sora/branding/theme/chromium/product_logo_256.png" "$_app_dir/usr/share/icons/hicolor/256x256/apps/sora-browser.png"
cp "$_app_dir/usr/share/icons/hicolor/256x256/apps/sora-browser.png" "$_app_dir"

export APPIMAGETOOL_APP_NAME="$_app_name"
export VERSION="$_version"

appimagetool \
    -u "$_update_info" \
    "$_app_dir" \
    "$_release_name.AppImage" &
popd
wait

rm -rf "$_tarball_dir" "$_app_dir"
