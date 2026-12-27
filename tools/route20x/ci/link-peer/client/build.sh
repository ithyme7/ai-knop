#!/usr/bin/env bash
# Actual frozen 10.6 Main/ModelLink; isolated application ID, no network,
# accessibility service, overlay permission, update permission or model.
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
mkdir -p "$tmp/link-client-source" "$tmp/link-client-classes" "$tmp/link-client-dex"
git archive "$baseline" ai-knop | tar -xf - -C "$tmp/link-client-source"
src="$tmp/link-client-source/ai-knop"
for name in Companion.java LivePanel.java; do
    sed -i -e 's/new InputFilter\[\]/new android.text.InputFilter[]/g' -e 's/new InputFilter.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$src/$name"
done
cp tools/route20x/ci/link-peer/client/AndroidManifest.xml "$src/AndroidManifest.xml"
# Fail closed on any non-owned-emulator product. Only this disposable Main
# copy gets the guard; its original connection protocol remains untouched.
python3 - "$src/Main.java" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
old='  super.onCreate(b);'
assert s.count(old)==1
p.write_text(s.replace(old,old+'''
  if(!"nl.routeproef.agent".equals(getPackageName())||android.os.Build.VERSION.SDK_INT!=35||
     !("ranchu".equals(android.os.Build.HARDWARE)||"goldfish".equals(android.os.Build.HARDWARE))||
     !android.os.Build.PRODUCT.startsWith("sdk")){finish();return;}
'''))
PY
javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$tmp/link-client-classes" "$src/"*.java
"$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/link-client-dex" "$tmp/link-client-classes/nl/lokaal/aiknop/"*.class
"$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/client-temp.apk"
(cd "$tmp/link-client-dex"; "$bt/aapt" add "$tmp/client-temp.apk" classes.dex)
"$bt/zipalign" -f 4 "$tmp/client-temp.apk" "$tmp/client-unsigned.apk"
bash tools/route20x/ci/link-peer/android/build.sh "$sdk" "$tmp/link-peer"
for name in client peer; do
    if [ "$name" = client ]; then unsigned="$tmp/client-unsigned.apk"; else unsigned="$tmp/link-peer/peer-unsigned.apk"; fi
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/$name.apk" "$unsigned"
    "$bt/apksigner" verify "$tmp/$name.apk"
done
