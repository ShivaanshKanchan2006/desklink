#!/usr/bin/env bash
# Run against an already booted Android emulator or a dedicated test device.
set -euo pipefail
apk="${1:?Pass signed APK path}"
pkg=com.desklink.companion
component="$pkg/.MainActivity"
adb install -r "$apk"
adb shell pm clear "$pkg" >/dev/null
adb logcat -c
check_running() {
  sleep 3
  adb shell pidof "$pkg" | grep -q '[0-9]'
  adb shell dumpsys activity activities | grep -E 'mResumedActivity|topResumedActivity' | grep -q "$pkg"
  if adb logcat -d -s AndroidRuntime:E | grep -q "Process: $pkg,"; then return 1; fi
}
trap 'adb logcat -d -s AndroidRuntime:E >&2 || true' ERR
adb shell am start -W -n "$component"
check_running
adb shell settings put system accelerometer_rotation 0
adb shell settings put system user_rotation 1
check_running
adb shell settings put system user_rotation 0
check_running
adb shell am force-stop "$pkg"
adb shell am start -W -n "$component"
check_running
echo "DeskLink clean-install, rotation and relaunch smoke test passed."
