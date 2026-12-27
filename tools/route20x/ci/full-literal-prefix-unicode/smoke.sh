#!/usr/bin/env bash
# GitHub-hosted ephemeral emulator ONLY. Never a real handset or user APK.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "${GITHUB_REPOSITORY:-}" = ithyme7/ai-knop
test "${GITHUB_REF:-}" = refs/heads/feat/route-20x
root=$(git rev-parse --show-toplevel)
cd "$root"
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
adb="$sdk/platform-tools/adb"
emu="$sdk/emulator/emulator"
bt="$sdk/build-tools/35.0.0"
test -x "$adb"
test -x "$bt/apksigner"
test -f "$sdk/platforms/android-35/android.jar"
export ANDROID_HOME="$sdk" ANDROID_SDK_ROOT="$sdk"
tmp=$(mktemp -d)
pid=
owned=false
kvm_acl=false
serial=emulator-5556
avd="route20x-ci-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
cleanup(){
    code=$?
    if [ "$code" -ne 0 ] && [ -f "$tmp/emulator.log" ]; then
        echo "=== Owned emulator runtime diagnostics (failure $code) ===" >&2
        tail -80 "$tmp/emulator.log" >&2 || true
    fi
    if [ "$owned" = true ]; then "$adb" -s "$serial" emu kill >/dev/null 2>&1 || true; fi
    if [ -n "$pid" ]; then kill "$pid" >/dev/null 2>&1 || true; fi
    if [ "$kvm_acl" = true ]; then sudo -n setfacl -x "u:$(id -u)" /dev/kvm >/dev/null 2>&1 || true; fi
    rm -rf "$tmp"
}
trap cleanup EXIT
export ANDROID_AVD_HOME="$tmp/avd" ANDROID_USER_HOME="$tmp/android-user"
mkdir -p "$ANDROID_AVD_HOME" "$ANDROID_USER_HOME"
"$adb" start-server
if "$adb" devices | awk 'NR>1 && NF {found=1} END{exit !found}'; then
    echo 'Refusing to run: another device is already attached.' >&2
    exit 2
fi
echo '=== KVM availability ==='
if [ ! -c /dev/kvm ]; then
    echo 'No KVM device exposed to runner. No emulator run.' >&2
    exit 2
fi
if [ ! -r /dev/kvm ] || [ ! -w /dev/kvm ]; then
    # ACL only for this one disposable hosted runner UID, never chmod 666.
    test "${RUNNER_ENVIRONMENT:-}" = github-hosted
    command -v setfacl >/dev/null
    sudo -n setfacl -m "u:$(id -u):rw" /dev/kvm
    kvm_acl=true
    test -r /dev/kvm
    test -w /dev/kvm
fi
sdkmanager="$sdk/cmdline-tools/latest/bin/sdkmanager"
avdmanager="$sdk/cmdline-tools/latest/bin/avdmanager"
if [ ! -x "$sdkmanager" ]; then sdkmanager=$(find "$sdk/cmdline-tools" -type f -path '*/bin/sdkmanager' | sort -V | tail -1); fi
if [ ! -x "$avdmanager" ]; then avdmanager=$(find "$sdk/cmdline-tools" -type f -path '*/bin/avdmanager' | sort -V | tail -1); fi
test -x "$sdkmanager"
test -x "$avdmanager"
if [ ! -x "$emu" ]; then
    echo '=== Obtain official emulator binary using existing runner SDK licenses ==='
    timeout 240 "$sdkmanager" --sdk_root="$sdk" --install emulator </dev/null
fi
test -x "$emu"
"$emu" -accel-check
image='system-images;android-35;google_apis;x86_64'
if [ ! -f "$sdk/system-images/android-35/google_apis/x86_64/system.img" ]; then
    echo '=== Obtain official API 35 emulator system image using existing runner SDK licenses ==='
    # No accepting additional licenses, no third-party image, no credentials.
    timeout 420 "$sdkmanager" --sdk_root="$sdk" --install "$image" </dev/null
fi
test -f "$sdk/system-images/android-35/google_apis/x86_64/system.img"
echo '=== Build uninstrumented named recovery and Unicode-portable prefix APKs ==='
python3 tools/route20x/ci/full-literal-prefix-unicode/build_literal.py . --sdk "$sdk" --output "$tmp/full-study"
mkdir "$tmp/heading-source"
git archive e5a468f42417fe57c8a0094a47a43920ec05a06b tools/route20x/corpus/android | tar -xf - -C "$tmp/heading-source"
fixture_src="$tmp/heading-source/tools/route20x/corpus/android"
python3 - "$fixture_src/FixtureActivity.java" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old='TextView header=text(title,23);header.setId(allocate(page.id+".title"));root.addView(header);'
assert s.count(old)==1
p.write_text(s.replace(old,'TextView header=text(title,23);header.setAccessibilityHeading(true);header.setId(allocate(page.id+".title"));root.addView(header);'))
PY
sh "$fixture_src/build-fixtures.sh" "$sdk" 35.0.0 "$tmp/heading-fixtures"
keytool -genkeypair -keystore "$tmp/throwaway.p12" -storetype PKCS12 -storepass fixturetest -keypass fixturetest -alias fixture -dname "CN=Disposable Independent UI Study" -keyalg RSA -keysize 2048 -validity 1
for item in baseline candidate; do
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/$item.apk" "$tmp/full-study/$item-unsigned.apk"
    "$bt/apksigner" verify "$tmp/$item.apk"
done
for side in a b; do
    item=routeproef-$side
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/$item.apk" "$tmp/heading-fixtures/$item-unsigned.apk"
    "$bt/apksigner" verify "$tmp/$item.apk"
    pkg=nl.routeproef.atlas
    if [ "$side" = b ]; then pkg=nl.routeproef.kompas; fi
    "$bt/aapt" dump badging "$tmp/$item.apk" | grep -F "package: name='$pkg' versionCode='1' versionName='1.0'"
    test "$("$bt/aapt" dump permissions "$tmp/$item.apk" | grep -c uses-permission || true)" = 0
done
bash tools/route20x/ci/full-literal-entry/build-observer.sh "$sdk" "$tmp"
bash tools/route20x/ci/full-study-task/build-peer.sh "$sdk" "$tmp/full-peer"
keytool -genkeypair -keystore "$tmp/peer.p12" -storetype PKCS12 -storepass fixturetest -keypass fixturetest -alias peer -dname "CN=Disposable Synthetic File Peer" -keyalg RSA -keysize 2048 -validity 1
"$bt/apksigner" sign --ks "$tmp/peer.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/peer.apk" "$tmp/full-peer/peer-unsigned.apk"
"$bt/apksigner" verify "$tmp/peer.apk"
printf 'no\n' | "$avdmanager" create avd --force -n "$avd" -k "$image" -p "$ANDROID_AVD_HOME/$avd.avd"
echo '=== Compile separate fixed-label Android runtime probe ==='
mkdir "$tmp/unicode-classes" "$tmp/unicode-dex"
javac -encoding UTF-8 --release 8 -d "$tmp/unicode-classes" \
    "$tmp/full-study/unicode-source/LiteralPrefixShape.java" \
    "$tmp/full-study/unicode-source/LiteralPrefixMemory.java" \
    tools/route20x/literal-prefix-unicode/LiteralPrefixUnicodeTest.java
"$bt/d8" --min-api 35 --lib "$sdk/platforms/android-35/android.jar" --output "$tmp/unicode-dex" \
    "$tmp/unicode-classes/nl/lokaal/aiknop/"*.class
(cd "$tmp/unicode-dex"; zip -q "$tmp/unicode-probe.jar" classes.dex)
echo '=== Start only the owned temporary emulator ==='
"$emu" -avd "$avd" -port 5556 -accel on -no-window -no-audio -no-snapshot -wipe-data     -no-boot-anim -gpu swiftshader_indirect -memory 3072 -cores 2 > "$tmp/emulator.log" 2>&1 &
pid=$!
if ! timeout 180 "$adb" -s "$serial" wait-for-device; then tail -80 "$tmp/emulator.log" >&2; exit 2; fi
for i in $(seq 1 90); do
    if [ "$("$adb" -s "$serial" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then break; fi
    sleep 2
done
test "$("$adb" -s "$serial" shell getprop sys.boot_completed | tr -d '\r')" = 1
test "$("$adb" -s "$serial" emu avd name | head -1 | tr -d '\r')" = "$avd"
test "$("$adb" -s "$serial" shell getprop ro.kernel.qemu | tr -d '\r')" = 1 ||     test "$("$adb" -s "$serial" shell getprop ro.boot.qemu | tr -d '\r')" = 1
test "$("$adb" devices | awk 'NR>1 && NF {print $1}')" = "$serial"
owned=true
echo '=== Android runtime fixed-label portability proof (not a speed benchmark) ==='
remote="/data/local/tmp/route20x-unicode-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}.jar"
"$adb" -s "$serial" push "$tmp/unicode-probe.jar" "$remote"
"$adb" -s "$serial" shell chmod 444 "$remote"
"$adb" -s "$serial" shell "CLASSPATH=$remote app_process /system/bin nl.lokaal.aiknop.LiteralPrefixUnicodeTest android"
"$adb" -s "$serial" shell rm -f "$remote"
"$adb" -s "$serial" shell wm dismiss-keyguard
for side in a b; do "$adb" -s "$serial" install --no-incremental "$tmp/routeproef-$side.apk"; done
python3 tools/route20x/ci/full-study-navigation/test_grade.py
python3 tools/route20x/ci/full-literal-entry/test_grade.py
python3 tools/route20x/ci/full-literal-prefix/test_grade.py
python3 tools/route20x/ci/full-literal-prefix/probe.py "$adb" "$serial" "$avd" "$tmp/baseline.apk" "$tmp/candidate.apk" "$tmp/observer.apk" "$tmp/peer.apk"
