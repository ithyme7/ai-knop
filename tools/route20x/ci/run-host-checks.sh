#!/usr/bin/env bash
# Isolated compile and synthetic tests. Never signs, installs or runs an APK,
# accesses a device, sends a model request, or generates signed study evidence.
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cd "$root"
export PYTHONDONTWRITEBYTECODE=1
baseline=d1594ba79c2d2b8d6ce050c3e1059e5e1e9519f3
git cat-file -e "$baseline^{commit}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

echo '=== Node CLI self-tests (synthetic only) ==='
for module in corpus renderer floor journal; do
    node "tools/route20x/corpus/$module.mjs" --self-test
done
node tools/route20x/corpus/corpus.mjs 42 > "$tmp/corpus.json"
node tools/route20x/corpus/corpus.mjs 42 --binding > "$tmp/binding.json"
node tools/route20x/corpus/renderer.mjs 42 case-0060 1234567890abcdef1234567890abcdef a > "$tmp/atlas.json"
node tools/route20x/corpus/floor.mjs 42 > "$tmp/floor.json"
PYTHONPATH="$root/tools" python3 "$root/tools/route20x/ci/binding_check.py" "$tmp/corpus.json" "$tmp/binding.json" "$tmp/atlas.json" "$tmp/floor.json"

echo '=== Pure Java cross-intent learned-prefix controls ==='
mkdir "$tmp/transfer-classes"
javac -encoding UTF-8 -source 8 -target 8 -d "$tmp/transfer-classes" tools/route20x/java/RouteKernel.java tools/route20x/java/RouteTransferTest.java
java -cp "$tmp/transfer-classes" route20x.RouteTransferTest > "$tmp/transfer-one.json"
java -cp "$tmp/transfer-classes" route20x.RouteTransferTest > "$tmp/transfer-two.json"
cmp "$tmp/transfer-one.json" "$tmp/transfer-two.json"
cat "$tmp/transfer-one.json"
python3 tools/route20x/heading-routes/compare_heading_routes.py

echo '=== Android isolated source compile checks ==='
sdk=${ANDROID_SDK_ROOT:-${ANDROID_HOME:-/usr/local/lib/android/sdk}}
jar="$sdk/platforms/android-35/android.jar"
if [ ! -f "$jar" ]; then
    echo "Missing Android API 35 SDK stub: cannot claim Android compile validation." >&2
    exit 2
fi
python3 tools/route20x/exact-read/compare_exact_read.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-entry/compare_exact_entry.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-scan/compare_exact_scan.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-retry/compare_exact_retry.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-pair/compare_exact_pair.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-language/compare_exact_language.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-question/compare_exact_question.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-plain-question/compare_exact_plain_question.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-burst/compare_exact_burst.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-root-handoff/compare_exact_root_handoff.py "$root" --android-jar "$jar"
python3 tools/route20x/current-destination/compare_current_destination.py "$root" --android-jar "$jar"
python3 tools/route20x/literal-destination/compare_literal_destination.py "$root" --android-jar "$jar"
python3 tools/route20x/literal-entry/compare_literal_entry.py "$root" --android-jar "$jar"
python3 tools/route20x/literal-named-review/compare_literal_named_review.py "$root" --android-jar "$jar"
python3 tools/route20x/literal-named-recovery/compare_literal_named_recovery.py "$root" --android-jar "$jar"
python3 tools/route20x/literal-proof-recovery/compare_literal_proof_recovery.py "$root" --android-jar "$jar"
python3 tools/route20x/closed-nav-review/compare_closed_nav_review.py "$root" --android-jar "$jar"
python3 tools/route20x/literal-load-wait/compare_literal_load_wait.py "$root" --android-jar "$jar"
python3 tools/route20x/literal-loading-recovery/compare_literal_loading_recovery.py "$root" --android-jar "$jar"
python3 tools/route20x/current-destination-entry/compare_current_destination_entry.py "$root" --android-jar "$jar"
python3 tools/route20x/current-destination-retry/compare_current_destination_retry.py "$root" --android-jar "$jar"
python3 tools/route20x/catalog-overlap/compare_catalog_overlap.py "$root" --android-jar "$jar"
python3 tools/route20x/combined/compare_combined.py "$root" --android-jar "$jar"
python3 tools/route20x/route-commit/compare_route_commit.py "$root" --android-jar "$jar"
python3 tools/route20x/route-receipt-wait/compare_route_receipt_wait.py "$root" --android-jar "$jar"
python3 tools/route20x/combined-language/compare_combined_language.py "$root" --android-jar "$jar"
python3 tools/route20x/composer-handoff/compare_composer_handoff.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-private-notice/compare_exact_private_notice.py "$root" --android-jar "$jar"
python3 tools/route20x/composer-wait-budget/compare_composer_wait_budget.py "$root" --android-jar "$jar"
python3 tools/route20x/exact-command-only/compare_exact_command_only.py "$root" --android-jar "$jar"
python3 tools/route20x/heading-routes/compare_android_heading.py "$root" --android-jar "$jar"
python3 tools/route20x/heading-retry/compare_heading_retry.py "$root" --android-jar "$jar"

echo '=== Frozen portable regression suite against layered patch ==='
mkdir "$tmp/checkout" "$tmp/shim"
git archive "$baseline" ai-knop termux tools | tar -xf - -C "$tmp/checkout"
for patch in exact-read/exact-read.patch exact-entry/exact-entry.patch exact-retry/exact-retry.patch exact-pair/exact-pair.patch; do
    (cd "$tmp/checkout"; git apply --check "$root/tools/route20x/$patch"; git apply "$root/tools/route20x/$patch")
done
for executable in python3 sh sleep; do
    ln -s "$(command -v "$executable")" "$tmp/shim/$executable"
done
ln -s "$(command -v python3)" "$tmp/shim/python"
(cd "$tmp/checkout"; "$tmp/shim/python" tools/check_offline.py --timings)

echo '=== Unsigned native fixture APK build (no install) ==='
build_tools=35.0.0
if [ ! -x "$sdk/build-tools/$build_tools/aapt2" ]; then
    echo "Missing pinned build-tools $build_tools: no fixture APK build." >&2
    exit 2
fi
sh tools/route20x/corpus/android/build-fixtures.sh "$sdk" "$build_tools" "$tmp/fixture-output"
test -s "$tmp/fixture-output/routeproef-a-unsigned.apk"
test -s "$tmp/fixture-output/routeproef-b-unsigned.apk"
echo '=== Read-only deterministic task peer (no model, no device) ==='
python3 tools/route20x/ci/native-task/test_peer.py
python3 tools/route20x/ci/native-pair-task/test_pair_peer.py
python3 tools/route20x/ci/native-language-task/test_language_peer.py
python3 tools/route20x/ci/native-task/test_phase_report.py
python3 tools/route20x/ci/native-pair/test_grade.py

echo '=== Deterministic navigation peer and independent journal grading ==='
python3 tools/route20x/ci/native-route/test_route_peer.py
python3 tools/route20x/ci/native-route/test_grade.py
python3 tools/route20x/ci/native-transfer/test_transfer.py
python3 tools/route20x/ci/native-combined/test_combined_peer.py
python3 tools/route20x/ci/native-combined-language/test_grade.py
python3 tools/route20x/ci/native-receipt-wait/test_profile.py
python3 tools/route20x/ci/native-root-handoff/test_grade.py
python3 tools/route20x/ci/native-exact-burst/test_grade.py
python3 tools/route20x/ci/native-plain-question/test_grade.py
python3 tools/route20x/ci/full-study-task/test_grade.py
python3 tools/route20x/ci/native-heading-routes/test_heading_peer.py
python3 tools/route20x/ci/native-destination-task/test_destination_peer.py
python3 tools/route20x/ci/full-corpus-navigation/test_grade.py
python3 tools/route20x/ci/full-closed-nav-review/test_grade.py
python3 tools/route20x/ci/full-literal-load-wait/test_grade.py
python3 tools/route20x/ci/full-literal-diagnostic/test_trace.py

echo '=== Unsigned synthetic file-protocol peer fixture (no install) ==='
bash tools/route20x/ci/link-peer/android/build.sh "$sdk" "$tmp/link-peer"
test -s "$tmp/link-peer/peer-unsigned.apk"
echo 'All requested host checks passed; no physical/device result or speedup.'
