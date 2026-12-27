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
original="$root/tools/route20x/ci/full-literal-reapproval"
src="$tmp/heldout-dynamic-observer"
mkdir "$src"
cp "$original/AndroidManifest.xml" "$src/"
python3 - "$original/StudyObserver.java" "$src/StudyObserver.java" <<'PY'
from pathlib import Path
import hashlib,sys
source=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(source).hexdigest()=='d819b9c5803c190914f00d1d023b53f934e8f5d51e728457bcf372d37a22df05'
s=source.decode('utf-8')
old='variant.matches("case-00(?:0[0-3]|2[0-3])")'
new='variant.matches("case-(?:00(?:0[0-3]|2[0-7])|012[4-7])")'
assert s.count(old)==1
result=s.replace(old,new).encode('utf-8')
assert hashlib.sha256(result).hexdigest()=='bc0702fe687f9e320892e11c584f2d4c972601551ebe1a93deb3213b9abd87ff'
s=result.decode('utf-8')
old='final boolean repeatNamed="case-0020".equals(variant);'
new='final boolean repeatNamed="case-0020".equals(variant)||"case-0024".equals(variant)||"case-0124".equals(variant);'
assert s.count(old)==1
result=s.replace(old,new).encode('utf-8')
assert hashlib.sha256(result).hexdigest()=='b45f7c596b148170f602c1f40e9ca81e02225bd55258d0cac5b28b20c71b96cf'
Path(sys.argv[2]).write_bytes(result)
print('Independent observer variant admission and finite reorder-class reapproval: '+hashlib.sha256(result).hexdigest())
PY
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
