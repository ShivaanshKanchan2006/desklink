#!/usr/bin/env bash
# Only run against an explicitly selected, disposable emulator/test device.
set -euo pipefail
apk="${1:?Pass signed APK path}"
: "${ANDROID_SERIAL:?Select a disposable emulator or test device}"
pkg=com.desklink.companion
component="$pkg/.MainActivity"
adb install -r "$apk"
adb shell pm clear "$pkg" >/dev/null
adb logcat -c -b crash
trap 'adb logcat -d -b crash >&2 || true; adb shell dumpsys activity activities >&2 || true' ERR
adb shell settings put system accelerometer_rotation 0
adb shell settings put system user_rotation 0

assert_no_crash() {
  local logs
  logs="$(adb logcat -d -b crash)"
  if grep -Fq "Process: $pkg," <<< "$logs"; then
    printf '%s\n' "$logs" >&2
    return 1
  fi
}

check_running() {
  local expected="$1" label="$2" activities ui
  for _ in {1..8}; do
    sleep 2
    assert_no_crash
    if ! adb shell pidof "$pkg" >/dev/null 2>&1; then continue; fi
    activities="$(adb shell dumpsys activity activities)"
    if ! grep -E '(mResumedActivity|topResumedActivity).*com\.desklink\.companion/\.MainActivity' <<< "$activities" >/dev/null; then continue; fi
    if ! adb shell uiautomator dump /data/local/tmp/desklink-layout.xml >/dev/null 2>&1; then continue; fi
    ui="$(adb shell cat /data/local/tmp/desklink-layout.xml)"
    if grep -Fq "rotation=\"$expected\"" <<< "$ui" &&
       grep -Fq 'text="Connect laptop"' <<< "$ui"; then
      assert_no_crash
      echo "PASS: $label — MainActivity is resumed, pairing UI is visible (rotation $expected)."
      return 0
    fi
  done
  echo "FAIL: $label — expected visible pairing UI and rotation $expected" >&2
  return 1
}
launch() {
  local result
  result="$(adb shell am start -W -n "$component")"
  printf '%s\n' "$result"
  grep -Fq 'Status: ok' <<< "$result"
}
launch
check_running 0 "Clean install / portrait"
adb shell settings put system user_rotation 1
check_running 1 "Rotate to landscape"
adb shell settings put system user_rotation 0
check_running 0 "Rotate back to portrait"
adb shell am force-stop "$pkg"
launch
check_running 0 "Cold relaunch"
echo "DeskLink clean-install, rotation and relaunch smoke test passed."
