#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
VERSION="$(python -B portable/wut_link.py --version)"
APP="dist/WUT Link.app"
python -m PyInstaller --clean --noconfirm --windowed --onedir --name 'WUT Link' \
  --specpath build --workpath build/mac --distpath dist \
  --osx-bundle-identifier io.github.pengyulaider.wut-link \
  --icon "$PWD/docs/images/wut-link.ico" --copy-metadata keyring \
  --hidden-import PIL._imagingtk --hidden-import AppKit --hidden-import psutil \
  --collect-submodules CoreLocation --collect-submodules CoreWLAN \
  --collect-submodules keyring.backends.macOS "$PWD/portable/wut_link.py"
PLIST="$APP/Contents/Info.plist"
for key in NSLocationUsageDescription NSLocationWhenInUseUsageDescription; do
    /usr/libexec/PlistBuddy -c "Add :$key string 读取当前无线网络名称以识别校园网和备用网络。" "$PLIST"
done
plutil -replace CFBundleShortVersionString -string "$VERSION" "$PLIST"
plutil -replace CFBundleVersion -string "$VERSION" "$PLIST"
codesign --force --sign - "$APP"
codesign --verify --deep --strict "$APP"
"$APP/Contents/MacOS/WUT Link" --self-test
ditto -c -k --sequesterRsrc --keepParent "$APP" "dist/WUT-Link-$VERSION-macOS-$(uname -m).zip"
