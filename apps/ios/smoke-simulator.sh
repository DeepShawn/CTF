#!/usr/bin/env bash
set -euo pipefail

application=${1:?需要模拟器 CTFKit.app 路径或 --preboot}
bundle_id=io.github.deepshawn.ctfkit
identifier=$(xcrun simctl list devices available --json | python3 -c '
import json, sys
devices = json.load(sys.stdin)["devices"]
for runtime, entries in reversed(list(devices.items())):
    if "iOS-26" in runtime:
        iphone = next((item["udid"] for item in entries if item["name"].startswith("iPhone")), None)
        if iphone:
            print(iphone)
            break
')
if [ -z "$identifier" ]; then
    echo '当前 Xcode 没有可用的 iOS 26 模拟器运行时。'
    exit 1
fi
if [ "$application" = --preboot ]; then
    xcrun simctl boot "$identifier"
    exit
fi

echo '等待 iOS 26 模拟器就绪。'
xcrun simctl bootstatus "$identifier" -b
echo '安装 CTFKit。'
xcrun simctl install "$identifier" "$application"
container=$(xcrun simctl get_app_container "$identifier" "$bundle_id" data)
rm -f "$container/Library/Caches/ctfkit-smoke"
echo '启动 CTFKit，并等待离线 Python。'
xcrun simctl launch --terminate-running-process "$identifier" "$bundle_id" --ctfkit-smoke-test
for attempt in {1..24}; do
    if [ -f "$container/Library/Caches/ctfkit-smoke" ]; then
        echo 'iOS 26 模拟器已加载 SwiftUI 应用和离线 Python。'
        exit 0
    fi
    sleep 3
done
echo 'iOS 模拟器未能在预期时间内加载 Python。' >&2
exit 1
