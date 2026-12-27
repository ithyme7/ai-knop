#!/usr/bin/env bash
# Host-only unsigned disposable protocol fixture. Never install on a handset.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "${GITHUB_REPOSITORY:-}" = ithyme7/ai-knop
test "${GITHUB_REF:-}" = refs/heads/feat/route-20x
root=$(git rev-parse --show-toplevel)
cd "$root"
sdk=$1
out=$2
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
src="$out/peer-source"
mkdir -p "$src"
cp "$root/tools/route20x/ci/link-peer/android/"*.java "$root/tools/route20x/ci/link-peer/android/AndroidManifest.xml" "$src/"
# Fixed synthetic file capability for the actual full study app only.
sed -i 's/nl.routeproef.agent/nl.lokaal.aiknop/g' "$src/PeerActivity.java" "$src/AndroidManifest.xml"
mkdir -p "$out/classes" "$out/dex"
javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$out/classes" "$src/"*.java
"$bt/d8" --min-api 35 --lib "$jar" --output "$out/dex" "$out/classes/nl/routeproef/peer/"*.class
"$bt/aapt" package -f -M "$src/AndroidManifest.xml" -I "$jar" -F "$out/peer-temp.apk"
(cd "$out/dex"; "$bt/aapt" add "$out/peer-temp.apk" classes.dex)
"$bt/zipalign" -f 4 "$out/peer-temp.apk" "$out/peer-unsigned.apk"
test "$("$bt/aapt" dump permissions "$out/peer-unsigned.apk" | grep -c uses-permission || true)" = 0
"$bt/aapt" dump badging "$out/peer-unsigned.apk" | sed -n '1,5p'
echo 'Unsigned synthetic provider fixture scoped to the full study app, no real Termux or model.'
