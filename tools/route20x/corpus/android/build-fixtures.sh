#!/bin/sh
# Compile-only fixture build. No Gradle/network fetch, signing, ADB, install
# or start. An independently authorized maintainer supplies the SDK.
set -eu
[ "$#" = 3 ] || { echo "usage: $0 ANDROID_SDK_ROOT BUILD_TOOLS_VERSION NEW_OUTPUT_DIRECTORY" >&2; exit 2; }
sdk=$(cd "$1" && pwd)
build="$sdk/build-tools/$2"
api="$sdk/platforms/android-35/android.jar"
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out="$3"
[ ! -e "$out" ] || { echo "output already exists" >&2; exit 2; }
[ -f "$api" ] && [ -x "$build/aapt2" ] && [ -x "$build/d8" ] && [ -x "$build/zipalign" ] || { echo "missing API 35/build-tools" >&2; exit 2; }
command -v javac >/dev/null
command -v jar >/dev/null
command -v zip >/dev/null
mkdir -p "$out"
out=$(cd "$out" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir "$tmp/classes" "$tmp/dex" "$tmp/res" "$tmp/res/values"
printf '%s\n' '<resources><string name="fixture_marker">Synthetic route fixture</string></resources>' > "$tmp/res/values/strings.xml"
javac -encoding UTF-8 -source 8 -target 8 -cp "$api" -d "$tmp/classes" "$src/FixtureActivity.java"
jar cf "$tmp/classes.jar" -C "$tmp/classes" .
"$build/d8" --min-api 26 --lib "$api" --output "$tmp/dex" "$tmp/classes.jar"
[ -f "$tmp/dex/classes.dex" ] && [ ! -e "$tmp/dex/classes2.dex" ] || { echo "unexpected DEX output" >&2; exit 2; }
"$build/aapt2" compile --dir "$tmp/res" -o "$tmp/res.zip"
for side in a b; do
    "$build/aapt2" link -I "$api" --manifest "$src/manifest-$side.xml" -o "$tmp/$side.apk" "$tmp/res.zip"
    (cd "$tmp/dex" && zip -q "$tmp/$side.apk" classes.dex)
    "$build/zipalign" -f 4 "$tmp/$side.apk" "$out/routeproef-$side-unsigned.apk"
    "$build/zipalign" -c 4 "$out/routeproef-$side-unsigned.apk"
done
printf '%s\n' "Unsigned fixture artifacts only; never install on the user's existing device."
