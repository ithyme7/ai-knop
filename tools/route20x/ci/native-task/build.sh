#!/usr/bin/env bash
# Builds two instrumented disposable emulation-only clients. No real model,
# screenshot, permissions for gestures, package install or network.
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
for lane in baseline candidate; do
    mkdir -p "$tmp/task-$lane-source" "$tmp/task-$lane-classes" "$tmp/task-$lane-dex"
    git archive "$baseline" ai-knop | tar -xf - -C "$tmp/task-$lane-source"
    src="$tmp/task-$lane-source/ai-knop"
    if [ "$lane" = candidate ]; then
        for patch in exact-read/exact-read.patch exact-entry/exact-entry.patch; do
            (cd "$tmp/task-$lane-source"; git apply --check "$root/tools/route20x/$patch"; git apply "$root/tools/route20x/$patch")
        done
    fi
    for name in Companion.java LivePanel.java; do
        sed -i -e 's/new InputFilter\[\]/new android.text.InputFilter[]/g' -e 's/new InputFilter.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$src/$name"
    done
    cp tools/route20x/ci/native-task/RouteTaskProbe.java "$src/"
    cp tools/route20x/ci/native-task/AndroidManifest.xml "$src/AndroidManifest.xml"
    cp tools/route20x/ci/native-task/route_task_probe.xml "$src/res/xml/"
    python3 - "$src" "$lane" <<'PY'
from pathlib import Path
import sys
src=Path(sys.argv[1])
p=src/'Main.java';s=p.read_text()
old='  super.onCreate(b);'
assert s.count(old)==1
p.write_text(s.replace(old,old+'''
  if(!"nl.routeproef.agent".equals(getPackageName())||android.os.Build.VERSION.SDK_INT!=35||
     !("ranchu".equals(android.os.Build.HARDWARE)||"goldfish".equals(android.os.Build.HARDWARE))||
     !android.os.Build.PRODUCT.startsWith("sdk")){finish();return;}
'''))
p=src/'Companion.java';s=p.read_text()
old='''        resultVisible=true;
        if(!demo&&c.direct()){'''
assert s.count(old)==1
p.write_text(s.replace(old,'''        resultVisible=true;
        if(c instanceof RouteTaskProbe)((RouteTaskProbe)c).observedResult(goal,result.getText().toString(),ok,basis,turns);
        if(!demo&&c.direct()){'''))
if sys.argv[2]=='candidate':
    p=src/'Controls.java';s=p.read_text()
    old='final LiveAgent live=new LiveAgent(this);'
    assert s.count(old)==1
    p.write_text(s.replace(old,'final LiveAgent live=new LiveAgent(this,true);'))
PY
    javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$tmp/task-$lane-classes" "$src/"*.java
    "$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/task-$lane-dex" "$tmp/task-$lane-classes/nl/lokaal/aiknop/"*.class
    "$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/task-$lane-unsigned.apk"
    (cd "$tmp/task-$lane-dex"; "$bt/aapt" add "$tmp/task-$lane-unsigned.apk" classes.dex)
    "$bt/zipalign" -f 4 "$tmp/task-$lane-unsigned.apk" "$tmp/task-$lane-aligned.apk"
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/task-$lane.apk" "$tmp/task-$lane-aligned.apk"
    "$bt/apksigner" verify "$tmp/task-$lane.apk"
    perms=$("$bt/aapt" dump permissions "$tmp/task-$lane.apk" | grep uses-permission | sort)
    test "$(printf '%s\n' "$perms" | wc -l)" = 2
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE'"
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE_SPECIAL_USE'"
done
bash tools/route20x/ci/link-peer/android/build.sh "$sdk" "$tmp/task-peer"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/task-peer.apk" "$tmp/task-peer/peer-unsigned.apk"
"$bt/apksigner" verify "$tmp/task-peer.apk"
