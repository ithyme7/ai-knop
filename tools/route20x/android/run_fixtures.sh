#!/bin/sh
# Host-only fixtures: actual adapter and kernel, minimal Android/runner doubles.
# No SDK runtime, no use of real user/apps, no physical actions or model calls.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
sed 's/^package route20x;/package nl.lokaal.aiknop;/' "$here/../java/RouteKernel.java" > "$tmp/RouteKernel.java"
mkdir "$tmp/classes"
if command -v javac >/dev/null 2>&1;then compiler(){ javac -source 8 -target 8 "$@"; }
else compiler(){ java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 "$@"; };fi
compiler -d "$tmp/classes" "$tmp/RouteKernel.java" "$here/RouteKernelBridge.java" "$here/StructuralRows.java" \
    "$here"/fixtures/*.java "$here"/fixtures/android/graphics/*.java "$here"/fixtures/android/os/*.java
java -cp "$tmp/classes" nl.lokaal.aiknop.BridgeFixtureTest
