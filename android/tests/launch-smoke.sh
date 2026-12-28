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
# Read actual visible element bounds, not just the full-screen background.
header_bounds() {
  adb shell cat /data/local/tmp/desklink-layout.xml | python3 -c '
import re, sys, xml.etree.ElementTree as ET
root = ET.parse(sys.stdin).getroot()
brand = next(n for n in root.iter("node") if n.get("text") == "DeskLink")
settings = next(n for n in root.iter("node") if n.get("content-desc") == "Settings")
def bounds(node):
    return [int(x) for x in re.findall(r"\d+", node.get("bounds", ""))]
print(bounds(brand)[0], bounds(settings)[2])
'
}
assert_same_edges() {
  local before="$1" after="$2"
  python3 -c 'import sys; a,b=[list(map(int,s.split())) for s in sys.argv[1:]]; assert all(abs(x-y)<=4 for x,y in zip(a,b)),f"Cutout reduced usable horizontal width: {a} -> {b}"' "$before" "$after"
  echo "PASS: landscape content edges unchanged with simulated cutout ($before -> $after)."
}

launch
check_running 0 "Clean install / portrait"
adb shell settings put system user_rotation 1
check_running 1 "Rotate to landscape"
normal_edges="$(header_bounds)"
# Turn on the platform's tall cutout overlay to reproduce a physical-top
# notch rotating to the side. Never change overlays on a normal phone.
if [[ "$ANDROID_SERIAL" == emulator-* ]]; then
  overlay=com.android.internal.display.cutout.emulation.tall
  overlays="$(adb shell cmd overlay list --user 0)"
  grep -Fq "$overlay" <<< "$overlays"
  adb shell cmd overlay enable-exclusive --category --user 0 "$overlay"
  sleep 2
  overlays="$(adb shell cmd overlay list --user 0)"
  grep -Fq "[x] $overlay" <<< "$overlays"
  adb shell am force-stop "$pkg"
  launch
  check_running 1 "Landscape with simulated camera cutout"
  assert_same_edges "$normal_edges" "$(header_bounds)"
  adb shell cmd overlay disable --user 0 "$overlay"
  sleep 2
fi
adb shell settings put system user_rotation 0
check_running 0 "Rotate back to portrait"
adb shell am force-stop "$pkg"
launch
check_running 0 "Cold relaunch"
echo "DeskLink clean-install, rotation and relaunch smoke test passed."
