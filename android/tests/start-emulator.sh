#!/usr/bin/env bash
# CI-only emulator setup. The AVD manager and emulator share explicit directories.
set -euo pipefail
apk="${1:?Pass signed APK path}"
export ANDROID_USER_HOME="$RUNNER_TEMP/desklink-android"
export ANDROID_EMULATOR_HOME="$ANDROID_USER_HOME"
export ANDROID_AVD_HOME="$ANDROID_USER_HOME/avd"
export ANDROID_SERIAL=emulator-5554
name=desklink_smoke
image="system-images;android-35;google_apis;x86_64"
avd="$ANDROID_AVD_HOME/$name.avd"
log="$RUNNER_TEMP/emulator.log"
mkdir -p "$ANDROID_AVD_HOME"
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
# This runs only on a disposable GitHub-hosted Ubuntu job, after APK compilation.
# The emulator reserves a minimum data image even if a smaller size is configured.
# Reclaim unused platform SDKs rather than disabling runtime testing.
if [[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_OS:-}" == Linux ]]; then
  rm -f "$RUNNER_TEMP/gradle-8.9-bin.zip"
  for unused in /usr/share/dotnet /opt/ghc "$ANDROID_HOME/ndk" /usr/local/share/boost; do
    available_kib="$(df -Pk "$ANDROID_AVD_HOME" | awk 'NR==2 {print $4}')"
    # Aim for headroom both for the system-image download and emulator data.
    if (( available_kib >= 18*1024*1024 )); then break; fi
    if [[ -d "$unused" ]]; then
      echo "Reclaiming unneeded hosted-runner SDK: $unused"
      sudo rm -rf -- "$unused"
    fi
  done
fi
df -h "$ANDROID_AVD_HOME"
sdkmanager "$image"
# An explicit path and a known hardware profile avoid interactive defaults.
printf 'no\n' | avdmanager create avd --force --name "$name" --package "$image" --path "$avd" --device pixel_6
test -s "$avd/config.ini"
# A disposable smoke-test device needs far less than the Pixel profile's
# default 6 GiB data allocation. Leave room for the SDK and build outputs.
sed -i '/^disk.dataPartition.size[[:space:]]*=/d; /^hw.sdCard[[:space:]]*=/d' "$avd/config.ini"
printf '\ndisk.dataPartition.size=3G\nhw.sdCard=no\n' >> "$avd/config.ini"
df -h "$avd"
grep -E '^(disk.dataPartition.size|hw.sdCard)=' "$avd/config.ini"
# Older/newer SDK command line tools can choose a different registry directory.
# Register the actual directory in the exact registry the emulator will read.
printf 'avd.ini.encoding=UTF-8\npath=%s\ntarget=android-35\n' "$avd" > "$ANDROID_AVD_HOME/$name.ini"
listed="$(emulator -list-avds)"
printf 'Registered AVDs:\n%s\n' "$listed"
grep -Fxq "$name" <<< "$listed"
emulator -avd "$name" -port 5554 -accel on -no-window -no-audio -no-boot-anim -no-snapshot -no-metrics -gpu swiftshader_indirect > "$log" 2>&1 &
emu_pid=$!
cleanup() {
  local rc=$?
  trap - EXIT
  timeout 10 adb emu kill >/dev/null 2>&1 || true
  kill "$emu_pid" 2>/dev/null || true
  if (( rc != 0 )); then tail -100 "$log" >&2 || true; fi
  exit "$rc"
}
trap cleanup EXIT
# Fail promptly if the process exits instead of waiting four minutes for ADB.
deadline=$((SECONDS+300))
while (( SECONDS < deadline )); do
  kill -0 "$emu_pid" 2>/dev/null || { echo "Emulator exited during startup" >&2; exit 1; }
  if [[ "$(timeout 10 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)" == 1 ]]; then
    if timeout 10 adb shell cmd package list packages android >/dev/null 2>&1; then break; fi
  fi
  sleep 3
done
if (( SECONDS >= deadline )); then echo "Emulator boot timed out" >&2; exit 1; fi
# Boot completion can precede input/keyguard readiness on loaded runners.
unlocked=false
for attempt in 1 2 3 4; do
  if timeout 30 adb shell input keyevent 82; then unlocked=true; break; fi
  echo "Waiting for Android input service (attempt $attempt)"
  sleep 3
done
if [[ "$unlocked" != true ]]; then echo "Android input service did not become ready" >&2; exit 1; fi
bash android/tests/launch-smoke.sh "$apk"
