#!/usr/bin/env bash
# GitHub-hosted ephemeral emulator ONLY. Never a real handset or user APK.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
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
echo '=== Build and sign ephemeral synthetic fixture APKs ==='
if [ "${1:-fixtures}" = combined ] || [ "${1:-fixtures}" = combined-language ]; then
    # The shared temporary fixture's title is marked as an
    # accessibility heading. This is native semantics, not a supplied oracle.
    cp -R tools/route20x/corpus/android "$tmp/pair-fixture-source"
    python3 tools/route20x/ci/native-pair/prepare_fixture.py "$tmp/pair-fixture-source/FixtureActivity.java"
    python3 - "$tmp/pair-fixture-source/FixtureActivity.java" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old='TextView header=text(title,23);header.setId(allocate(page.id+".title"));root.addView(header);'
assert s.count(old)==1
p.write_text(s.replace(old,old.replace('root.addView(header);','header.setAccessibilityHeading(true);root.addView(header);')))
PY
    sh "$tmp/pair-fixture-source/build-fixtures.sh" "$sdk" 35.0.0 "$tmp/apks"
elif [ "${1:-fixtures}" = route ] || [ "${1:-fixtures}" = transfer ] || [ "${1:-fixtures}" = destination ] || [ "${1:-fixtures}" = destination-task ] || [ "${1:-fixtures}" = heading-routes ]; then
    # Only the route diagnostic's temporary fixture title is marked as an
    # accessibility heading. This is native semantics, not a supplied oracle.
    cp -R tools/route20x/corpus/android "$tmp/route-fixture-source"
    python3 - "$tmp/route-fixture-source/FixtureActivity.java" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old='TextView header=text(title,23);header.setId(allocate(page.id+".title"));root.addView(header);'
assert s.count(old)==1
p.write_text(s.replace(old,old.replace('root.addView(header);','header.setAccessibilityHeading(true);root.addView(header);')))
PY
    sh "$tmp/route-fixture-source/build-fixtures.sh" "$sdk" 35.0.0 "$tmp/apks"
elif [ "${1:-fixtures}" = pair ] || [ "${1:-fixtures}" = pair-task ] || [ "${1:-fixtures}" = language-task ] || [ "${1:-fixtures}" = root-handoff ]; then
    cp -R tools/route20x/corpus/android "$tmp/pair-fixture-source"
    python3 tools/route20x/ci/native-pair/prepare_fixture.py "$tmp/pair-fixture-source/FixtureActivity.java"
    sh "$tmp/pair-fixture-source/build-fixtures.sh" "$sdk" 35.0.0 "$tmp/apks"
else
    sh tools/route20x/corpus/android/build-fixtures.sh "$sdk" 35.0.0 "$tmp/apks"
fi
keytool -genkeypair -keystore "$tmp/throwaway.p12" -storetype PKCS12 -storepass fixturetest     -keypass fixturetest -alias fixture -dname "CN=Temporary Synthetic CI Fixture" -keyalg RSA -keysize 2048 -validity 1
for side in a b; do
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest         --out "$tmp/apks/fixture-$side.apk" "$tmp/apks/routeproef-$side-unsigned.apk"
    "$bt/apksigner" verify "$tmp/apks/fixture-$side.apk"
done
printf 'no\n' | "$avdmanager" create avd --force -n "$avd" -k "$image" -p "$ANDROID_AVD_HOME/$avd.avd"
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
"$adb" -s "$serial" shell wm dismiss-keyguard
for side in a b; do "$adb" -s "$serial" install --no-incremental "$tmp/apks/fixture-$side.apk"; done
case "${1:-fixtures}" in
  fixtures)
    echo '=== Real emulator fixture smoke (not Jarvis, not physical device) ==='
    python3 tools/route20x/ci/emulator/smoke.py "$adb" "$serial" "$avd" "$tmp"
    ;;
  scanner)
    echo '=== Actual pinned Java scanner proof (no Jarvis task/model) ==='
    bash tools/route20x/ci/scanner/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/scanner/probe.py "$adb" "$serial" "$avd" "$tmp/scanner.apk" "${2:-paired}"
    ;;
  link)
    echo '=== Actual pinned private-file client and synthetic handshake peer ==='
    bash tools/route20x/ci/link-peer/client/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/link-peer/handshake.py "$adb" "$serial" "$avd" "$tmp/client.apk" "$tmp/peer.apk"
    ;;
  task)
    echo '=== Actual read-task path with synthetic local peer (no model, no physical device) ==='
    bash tools/route20x/ci/native-task/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-task/probe.py "$adb" "$serial" "$avd" "$tmp/task-baseline.apk" "$tmp/task-candidate.apk" "$tmp/task-peer.apk"
    ;;
  route)
    echo '=== Actual learned-route hooks with fixed synthetic navigation peer ==='
    bash tools/route20x/ci/native-route/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-route/probe.py "$adb" "$serial" "$avd" "$tmp/nav-baseline.apk" "$tmp/nav-candidate.apk" "$tmp/nav-peer.apk"
    ;;
  pair)
    echo '=== Actual native semantic pair proof scanner component ==='
    bash tools/route20x/ci/native-pair/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-pair/probe.py "$adb" "$serial" "$avd" "$tmp/scanner.apk"
    ;;
  root-handoff)
    echo '=== Native local question root check handoff; no actual model ==='
    python3 tools/route20x/ci/native-root-handoff/test_grade.py
    bash tools/route20x/ci/native-root-handoff/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-root-handoff/probe.py "$adb" "$serial" "$avd" "$tmp/task-root-handoff-strict.apk" "$tmp/task-root-handoff-handoff.apk" "$tmp/task-root-handoff-peer.apk"
    ;;
  language-task)
    echo '=== Native natural exact read task, no actual model ==='
    python3 tools/route20x/ci/native-language-task/test_language_peer.py
    bash tools/route20x/ci/native-language-task/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-language-task/probe.py "$adb" "$serial" "$avd" "$tmp/task-language-strict.apk" "$tmp/task-language-natural.apk" "$tmp/task-language-peer.apk"
    ;;
  pair-task)
    echo '=== Native semantic pair full read task, no actual model ==='
    bash tools/route20x/ci/native-pair-task/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-pair-task/probe.py "$adb" "$serial" "$avd" "$tmp/task-pair-strict.apk" "$tmp/task-pair-semantic.apk" "$tmp/task-pair-peer.apk"
    ;;
  catalog-overlap)
    echo '=== Native catalogue preparation overlap task path ==='
    bash tools/route20x/ci/native-catalog-overlap/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-catalog-overlap/probe.py "$adb" "$serial" "$avd" "$tmp/task-overlap-sequential.apk" "$tmp/task-overlap-overlap.apk" "$tmp/task-overlap-peer.apk"
    ;;
  destination-task)
    echo '=== Native explicit current-window destination task, no actual model ==='
    bash tools/route20x/ci/native-destination-task/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-destination-task/probe.py "$adb" "$serial" "$avd" "$tmp/task-destination-baseline.apk" "$tmp/task-destination-candidate.apk" "$tmp/task-destination-peer.apk"
    ;;
  destination)
    echo '=== Native already-visible destination proof scanner ==='
    bash tools/route20x/ci/native-destination/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-destination/probe.py "$adb" "$serial" "$avd" "$tmp/scanner.apk"
    ;;
  heading-routes)
    echo '=== Native heading-bound learning versus shape-only route learning ==='
    python3 tools/route20x/ci/native-heading-routes/test_heading_peer.py
    bash tools/route20x/ci/native-heading-routes/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-heading-routes/probe.py "$adb" "$serial" "$avd" "$tmp/heading-routes-shape.apk" "$tmp/heading-routes-heading.apk" "$tmp/heading-routes-peer.apk"
    ;;
  combined-language)
    echo '=== Native combined local-only questions and route replay, no actual model ==='
    python3 tools/route20x/ci/native-combined-language/test_grade.py
    bash tools/route20x/ci/native-combined-language/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-combined-language/probe.py "$adb" "$serial" "$avd" "$tmp/combined-language-strict.apk" "$tmp/combined-language-natural.apk" "$tmp/combined-language-peer.apk"
    ;;
  combined)
    echo '=== Native mixed read and route session, no actual model ==='
    bash tools/route20x/ci/native-combined/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-combined/probe.py "$adb" "$serial" "$avd" "$tmp/combined-baseline.apk" "$tmp/combined-combined.apk" "$tmp/combined-peer.apk"
    ;;
  transfer)
    echo '=== Native cross-intent verified prefix transfer, no actual model ==='
    bash tools/route20x/ci/native-transfer/build.sh "$sdk" "$tmp"
    python3 tools/route20x/ci/native-transfer/probe.py "$adb" "$serial" "$avd" "$tmp/transfer-strict.apk" "$tmp/transfer-transfer.apk" "$tmp/transfer-peer.apk"
    ;;
  *) echo 'Unknown isolated smoke mode' >&2; exit 2 ;;
esac
