#!/bin/sh
set -eu
umask 022

source=$(cd -- "${1:?缺少 Linux 应用目录}" && pwd)
destination=${2:?缺少 deb 输出路径}
version=${3:?缺少版本号}
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
staging=$(mktemp -d)
trap 'rm -rf -- "$staging"' EXIT
chmod 755 "$staging"

mkdir -p "$staging/DEBIAN" "$staging/opt/ctfkit" "$staging/usr/bin" \
    "$staging/usr/share/applications" "$staging/usr/share/icons/hicolor/512x512/apps"
cp -R "$source/." "$staging/opt/ctfkit/"
chmod -R a+rX "$staging/opt/ctfkit"
chmod 4755 "$staging/opt/ctfkit/chrome-sandbox"
ln -s /opt/ctfkit/CTFKit "$staging/usr/bin/ctfkit-desktop"
cp "$here/../web/icons/ctfkit-512.png" "$staging/usr/share/icons/hicolor/512x512/apps/ctfkit.png"
cat > "$staging/usr/share/applications/ctfkit.desktop" <<'DESKTOP'
[Desktop Entry]
Name=CTFKit
Comment=离线工具包
Exec=ctfkit-desktop
Icon=ctfkit
Terminal=false
Type=Application
Categories=Education;Utility;
DESKTOP
cat > "$staging/DEBIAN/control" <<CONTROL
Package: ctfkit-desktop
Version: $version
Architecture: amd64
Maintainer: DeepShawn
Depends: libgtk-3-0t64 | libgtk-3-0, libnss3, libgbm1, libasound2t64 | libasound2, libxss1, libxtst6
Description: CTFKit offline desktop toolkit
 Inspect and transform local data in a bundled Chromium and Python workspace.
CONTROL
dpkg-deb --build --root-owner-group "$staging" "$destination"
