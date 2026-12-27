#!/usr/bin/env bash
# Build the actual pinned scanner only for a dedicated CI emulator.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "${GITHUB_REPOSITORY:-}" = ithyme7/ai-knop
test "${GITHUB_REF:-}" = refs/heads/feat/route-20x
root=$(git rev-parse --show-toplevel)
cd "$root"
sdk=$1
tmp=$2
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
baseline=d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3
test "$(git rev-parse "$baseline")" = "$baseline"
mkdir -p "$tmp/scanner-source" "$tmp/scanner-classes" "$tmp/scanner-dex"
git archive "$baseline" ai-knop | tar -xf - -C "$tmp/scanner-source"
src="$tmp/scanner-source/ai-knop"
for part in exact-read exact-entry exact-retry exact-pair; do
    (cd "$tmp/scanner-source"; git apply --check "$root/tools/route20x/$part/$part.patch"; git apply "$root/tools/route20x/$part/$part.patch")
done
for name in Companion.java LivePanel.java; do
    sed -i -e 's/new InputFilter\[\]/new android.text.InputFilter[]/g' -e 's/new InputFilter.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$src/$name"
done
cp tools/route20x/ci/native-pair/RouteScannerSmoke.java tools/route20x/ci/scanner/RouteScannerInit.java "$src/"
cp tools/route20x/ci/scanner/AndroidManifest.xml "$src/AndroidManifest.xml"
cp tools/route20x/ci/scanner/route_scanner_smoke.xml "$src/res/xml/"
javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$tmp/scanner-classes" "$src/"*.java
"$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/scanner-dex" "$tmp/scanner-classes/nl/lokaal/aiknop/"*.class
"$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/scanner-unsigned.apk"
(cd "$tmp/scanner-dex"; "$bt/aapt" add "$tmp/scanner-unsigned.apk" classes.dex)
"$bt/zipalign" -f 4 "$tmp/scanner-unsigned.apk" "$tmp/scanner-aligned.apk"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/scanner.apk" "$tmp/scanner-aligned.apk"
"$bt/apksigner" verify "$tmp/scanner.apk"
# Verify stripped package and no permissions; not a distributable Jarvis APK.
"$bt/aapt" dump badging "$tmp/scanner.apk" | sed -n '1,5p'
test "$("$bt/aapt" dump permissions "$tmp/scanner.apk" | grep -c uses-permission || true)" = 0
