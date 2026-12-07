#!/usr/bin/env bash
# Route the phone's traffic through mitmproxy over USB, then start recording.
# Usage: ./start_capture.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
PORT=8080

echo "[1/3] USB tunnel: phone localhost:$PORT -> this PC:$PORT"
adb reverse tcp:$PORT tcp:$PORT

echo "[2/3] Point the phone's proxy at the tunnel"
adb shell settings put global http_proxy 127.0.0.1:$PORT
echo "    proxy = $(adb shell settings get global http_proxy | tr -d '\r')"

echo "[3/3] Starting mitmdump on :$PORT"
echo "    API calls -> captures/calls.jsonl   |   raw flows -> captures/lpu.flows"
echo "    Ctrl-C here when done, then run ./stop_capture.sh"
cd "$HERE/.."
exec mitmdump --listen-port $PORT \
     -s "$HERE/record.py" \
     -w captures/lpu.flows
