#!/usr/bin/env bash
set -euo pipefail

source_dir=$(cd -- "$(dirname -- "$0")" && pwd)
html=${1:?需要 CTFKit.html 路径}
destination=${2:?需要输出目录}
mkdir -p "$destination"
destination=$(cd -- "$destination" && pwd)
project="$destination/project"
mkdir -p "$project/Generated"
cp "$source_dir/project.yml" "$project/project.yml"
cp -R "$source_dir/Sources" "$project/"
cp "$html" "$project/Generated/CTFKit.html"

cd "$project"
xcodebuild -version
xcodegen generate
xcodebuild -project CTFKit.xcodeproj -scheme CTFKit -configuration Release \
  -destination 'generic/platform=iOS Simulator' -derivedDataPath "$destination/simulator" \
  CODE_SIGNING_ALLOWED=NO build
xcodebuild -project CTFKit.xcodeproj -scheme CTFKit -configuration Release \
  -destination 'generic/platform=iOS' -derivedDataPath "$destination/device" \
  CODE_SIGNING_ALLOWED=NO build

simulator="$destination/simulator/Build/Products/Release-iphonesimulator/CTFKit.app"
device="$destination/device/Build/Products/Release-iphoneos/CTFKit.app"
cmp "$project/Generated/CTFKit.html" "$simulator/CTFKit.html"
cmp "$project/Generated/CTFKit.html" "$device/CTFKit.html"
codesign --force --sign - "$simulator"
ditto -c -k --keepParent "$simulator" "$destination/CTFKit-iOS-Simulator.zip"
mkdir -p "$destination/Payload"
ditto "$device" "$destination/Payload/CTFKit.app"
ditto -c -k --keepParent "$destination/Payload" "$destination/CTFKit-iOS-unsigned.ipa"
