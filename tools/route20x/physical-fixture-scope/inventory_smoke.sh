#!/usr/bin/env bash
# Disposable, hosted, disabled-source APK inventory self-test only.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "${GITHUB_REPOSITORY:-}" = ithyme7/ai-knop
test "${GITHUB_REF:-}" = refs/heads/feat/route-20x
root=$(git rev-parse --show-toplevel)
cd "$root"
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
bt="$sdk/build-tools/35.0.0"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 tools/route20x/physical-fixture-scope/test_inventory.py
python3 tools/route20x/physical-fixture-scope/build.py . --sdk "$sdk" --baseline-output "$tmp/baseline-unsigned.apk" --output "$tmp/candidate-unsigned.apk"
echo "5dbd0c122ea6325db148f71d97182e1606559dd751dbaa601205552cfb03d44c  $tmp/baseline-unsigned.apk" | sha256sum -c
echo "5ebd9aa2898af3ba6f8664057371284f763f0d2af636e87640b307656010b2df  $tmp/candidate-unsigned.apk" | sha256sum -c
mkdir "$tmp/fixture-source"
git archive e5a468f42417fe57c8a0094a47a43920ec05a06b tools/route20x/corpus/android | tar -xf - -C "$tmp/fixture-source"
sh "$tmp/fixture-source/tools/route20x/corpus/android/build-fixtures.sh" "$sdk" 35.0.0 "$tmp/fixtures"
cp "$tmp/fixtures/routeproef-a-unsigned.apk" "$tmp/atlas-unsigned.apk"
# Never an enrolled device or an externally trusted physical study key.
keytool -genkeypair -keystore "$tmp/throwaway.p12" -storetype PKCS12 -storepass fixturetest -keypass fixturetest -alias fixture -dname "CN=Disposable Inventory Test Only" -keyalg RSA -keysize 2048 -validity 1
cert=$(keytool -exportcert -alias fixture -keystore "$tmp/throwaway.p12" -storepass fixturetest | sha256sum | cut -d' ' -f1)
for item in baseline candidate atlas; do
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/$item.apk" "$tmp/$item-unsigned.apk"
done
base=$(sha256sum "$tmp/baseline.apk" | cut -d' ' -f1)
candidate=$(sha256sum "$tmp/candidate.apk" | cut -d' ' -f1)
atlas=$(sha256sum "$tmp/atlas.apk" | cut -d' ' -f1)
args=(--sdk "$sdk" --baseline-apk "$tmp/baseline.apk" --baseline-sha256 "$base" --candidate-apk "$tmp/candidate.apk" --candidate-sha256 "$candidate" --atlas-apk "$tmp/atlas.apk" --atlas-sha256 "$atlas")
python3 tools/route20x/physical-fixture-scope/verify_inventory.py "${args[@]}" --study-cert-sha256 "$cert"
bad=$(printf 'f%.0s' {1..64})
set +e
python3 tools/route20x/physical-fixture-scope/verify_inventory.py "${args[@]}" --study-cert-sha256 "$bad"
status=$?
set -e
test "$status" = 2
git diff --exit-code
