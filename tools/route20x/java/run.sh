#!/bin/sh
# Pure JVM tests; nothing on Android or Termux is installed or modified.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT HUP INT TERM
if command -v javac >/dev/null 2>&1; then
    javac -source 8 -target 8 -d "$build" "$here"/*.java
else
    java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 -d "$build" "$here"/*.java
fi
java -cp "$build" route20x.RouteKernelTest
if [ "${1:-}" = "--bench" ]; then
    java -cp "$build" route20x.RouteKernelBench
fi
