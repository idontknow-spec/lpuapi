#!/usr/bin/env bash
# Undo the proxy + tunnel so the phone browses normally again.
set -e
echo "Clearing phone proxy..."
adb shell settings put global http_proxy :0
adb shell settings delete global http_proxy 2>/dev/null || true
echo "Removing USB reverse tunnel..."
adb reverse --remove-all 2>/dev/null || true
echo "Done. proxy now = $(adb shell settings get global http_proxy | tr -d '\r')"
