#!/usr/bin/env bash
# Full APKs stay unchanged. Compile only a separate owned-AVD observer.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "${GITHUB_REPOSITORY:-}" = ithyme7/ai-knop
test "${GITHUB_REF:-}" = refs/heads/feat/route-20x
sdk=$1
tmp=$2
root=$(git rev-parse --show-toplevel)
src="$tmp/admitted-observer-source"
mkdir "$src"
for file in StudyObserver.java AndroidManifest.xml; do
    git show "4ef1287804cd19b0877f70c5ff4618ff51050184:tools/route20x/ci/full-literal-reapproval/$file" > "$src/$file"
done
python3 "$root/tools/route20x/ci/native-named-admission/admit_named_ids.py" "$src/StudyObserver.java"
python3 "$root/tools/route20x/ci/full-named-review-presentation-quoted/named_stop_observer.py" "$src/StudyObserver.java"
bt="$sdk/build-tools/35.0.0"
jar="$sdk/platforms/android-35/android.jar"
mkdir "$tmp/observer-classes" "$tmp/observer-dex"
javac -encoding UTF-8 --release 8 -cp "$jar" -d "$tmp/observer-classes" "$src/StudyObserver.java"
"$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/observer-dex" "$tmp/observer-classes/nl/routeproef/observer/"*.class
"$bt/aapt" package -f -M "$src/AndroidManifest.xml" -I "$jar" -F "$tmp/observer-unsigned.apk"
(cd "$tmp/observer-dex"; "$bt/aapt" add "$tmp/observer-unsigned.apk" classes.dex)
"$bt/zipalign" -f 4 "$tmp/observer-unsigned.apk" "$tmp/observer-aligned.apk"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/observer.apk" "$tmp/observer-aligned.apk"
"$bt/apksigner" verify "$tmp/observer.apk"
test "$("$bt/aapt" dump permissions "$tmp/observer.apk" | grep -c uses-permission || true)" = 0
