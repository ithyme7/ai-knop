#!/bin/sh
# Compile-only experiment against pinned Android 10.6 sources. Does not
# modify the provided checkout, sign/build/install an APK, or start a service.
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 /path/to/ai-knop-checkout /path/to/android.jar" >&2; exit 2; }
source_repo=$1
sdk_jar=$2
ref=d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
source_repo=$(CDPATH= cd -- "$source_repo" && pwd)
sdk_jar=$(CDPATH= cd -- "$(dirname -- "$sdk_jar")" && pwd)/$(basename -- "$sdk_jar")
[ -f "$sdk_jar" ]
git -C "$source_repo" cat-file -e "$ref^{commit}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
git -C "$source_repo" archive "$ref" ai-knop | tar -xf - -C "$tmp"
grep -q 'android:versionName="10.6"' "$tmp/ai-knop/AndroidManifest.xml"
# Runner hooks exist only in this disposable source copy. No checked-in
# production source is modified. Its default constructor has no proof provider.
(cd "$tmp" && git apply --check "$here/runner-hooks.patch" && git apply "$here/runner-hooks.patch")
sed 's/^package route20x;/package nl.lokaal.aiknop;/' "$here/../java/RouteKernel.java" > "$tmp/ai-knop/RouteKernel.java"
cp "$here/RouteKernelBridge.java" "$here/StructuralRows.java" "$tmp/ai-knop/"
# Some complete API-stub jars expose hidden android.view.InputFilter.
# Resolve these two baseline wildcard-import collisions in TEMP ONLY.
sed -i 's/new InputFilter\[\]/new android.text.InputFilter[]/g; s/new InputFilter\.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$tmp/ai-knop/Companion.java" "$tmp/ai-knop/LivePanel.java"
compile(){
    if command -v javac >/dev/null 2>&1;then javac -source 8 -target 8 "$@"
    else java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 "$@"
    fi
}
mkdir "$tmp/classes" "$tmp/test"
compile -cp "$sdk_jar" -d "$tmp/classes" "$tmp"/ai-knop/*.java
printf 'Compiled pinned 10.6 source + isolated runner hooks: %s classes\n' "$(find "$tmp/classes" -name '*.class' | wc -l)"
compile -d "$tmp/test" "$here/StructuralRows.java" "$here/StructuralRowsTest.java"
java -cp "$tmp/test" nl.lokaal.aiknop.StructuralRowsTest
sh "$here/../java/run.sh"
python3 "$here/check_hooks.py" "$tmp/ai-knop"
sh "$here/run_fixtures.sh"
