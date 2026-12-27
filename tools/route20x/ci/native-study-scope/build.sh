#!/usr/bin/env bash
# Owned synthetic emulator only. No actual model, real phone or full APK release.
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
study=f1941bb90e05594f2a5f3cc8e960d0c6b9c6330e
test "$(git rev-parse "$study")" = "$study"
# Materialize the exact already compiled full candidate recipe, not a
# rewritten scope implementation. The only test changes follow below.
python3 - "$root" "$tmp" "$study" <<'PY'
import importlib.util
import sys
from pathlib import Path
root,tmp=map(Path,sys.argv[1:3])
spec=importlib.util.spec_from_file_location('study_build',root/'tools/route20x/study-build/build.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.prepare(root,sys.argv[3],tmp/'scope-source')
PY
src="$tmp/scope-source/candidate/ai-knop"
cp tools/route20x/ci/native-study-scope/StudyScopeProbe.java "$src/"
cp tools/route20x/ci/native-study-scope/AndroidManifest.xml "$src/AndroidManifest.xml"
cp tools/route20x/ci/native-route/route_nav_probe.xml "$src/res/xml/study_scope_probe.xml"
python3 - "$src" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1])/'Main.java';s=p.read_text()
old='  super.onCreate(b);'
assert s.count(old)==1
p.write_text(s.replace(old,old+'''
  if(!"nl.lokaal.aiknop".equals(getPackageName())||android.os.Build.VERSION.SDK_INT!=35||
     !("ranchu".equals(android.os.Build.HARDWARE)||"goldfish".equals(android.os.Build.HARDWARE))||
     !android.os.Build.PRODUCT.startsWith("sdk")){finish();return;}
'''))
PY
mkdir "$tmp/scope-classes" "$tmp/scope-dex"
javac -encoding UTF-8 --release 8 -cp "$jar" -d "$tmp/scope-classes" "$src/"*.java
"$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/scope-dex" "$tmp/scope-classes/nl/lokaal/aiknop/"*.class
"$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/scope-unsigned.apk"
(cd "$tmp/scope-dex"; "$bt/aapt" add "$tmp/scope-unsigned.apk" classes.dex)
"$bt/zipalign" -f 4 "$tmp/scope-unsigned.apk" "$tmp/scope-aligned.apk"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/scope-client.apk" "$tmp/scope-aligned.apk"
"$bt/apksigner" verify "$tmp/scope-client.apk"
perms=$("$bt/aapt" dump permissions "$tmp/scope-client.apk" | grep uses-permission | sort)
test "$(printf '%s\n' "$perms" | wc -l)" = 2
printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE'"
printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE_SPECIAL_USE'"
