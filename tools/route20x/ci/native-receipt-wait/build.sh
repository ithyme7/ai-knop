#!/usr/bin/env bash
# Two identical layered experimental clients; optional receipt wait is the only flag difference.
# Owned GitHub-hosted AVD only, never production sources/phone.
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
for lane in strict wait; do
    mkdir -p "$tmp/task-combined-$lane-source" "$tmp/combined-$lane-classes" "$tmp/combined-$lane-dex"
    git archive "$baseline" ai-knop | tar -xf - -C "$tmp/task-combined-$lane-source"
    src="$tmp/task-combined-$lane-source/ai-knop"
    if [ "$lane" = strict ] || [ "$lane" = wait ]; then
        for part in exact-read exact-entry exact-retry exact-pair combined route-commit; do
            (cd "$tmp/task-combined-$lane-source"; git apply --check "$root/tools/route20x/$part/$part.patch"; git apply "$root/tools/route20x/$part/$part.patch")
        done
        sed 's/^package route20x;/package nl.lokaal.aiknop;/' tools/route20x/java/RouteKernel.java > "$src/RouteKernel.java"
        cp tools/route20x/android/RouteKernelBridge.java tools/route20x/android/StructuralRows.java tools/route20x/ci/native-route/FixtureScope.java "$src/"
        (cd "$tmp/task-combined-$lane-source"; git apply --check "$root/tools/route20x/route-receipt-wait/route-receipt-wait.patch"; git apply "$root/tools/route20x/route-receipt-wait/route-receipt-wait.patch")
    fi
    for name in Companion.java LivePanel.java; do
        sed -i -e 's/new InputFilter\[\]/new android.text.InputFilter[]/g' -e 's/new InputFilter.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$src/$name"
    done
    cp tools/route20x/ci/native-receipt-wait/RouteNavProbe.java tools/route20x/ci/native-receipt-wait/TaskWireAudit.java "$src/"
    cp tools/route20x/ci/native-route/AndroidManifest.xml "$src/AndroidManifest.xml"
    cp tools/route20x/ci/native-route/route_nav_probe.xml "$src/res/xml/"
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
        if(c instanceof RouteNavProbe)((RouteNavProbe)c).observedResult(goal,result.getText().toString(),ok,basis,turns);
        if(!demo&&c.direct()){'''))
p=src/'ModelLink.java';s=p.read_text()
old='if(Os.pwrite(file.getFileDescriptor(),slot,0,slot.length,0)!=slot.length)throw new IOException();'
assert s.count(old)==1
p.write_text(s.replace(old,old+'\n            TaskWireAudit.record(kind,seq,raw,payload);'))
if sys.argv[2] in ('strict','wait'):
    p=src/'Controls.java';s=p.read_text()
    old='final LiveAgent live=new LiveAgent(this);'
    assert s.count(old)==1
    p.write_text(s.replace(old,'final LiveAgent live=new LiveAgent(this,true,true,new FixtureScope(this),true,'+('true' if sys.argv[2]=='wait' else 'false')+');'))
    p=src/'LiveAgent.java';s=p.read_text()
    def replace_one(before,after):
        global s
        assert s.count(before)==1, before
        s=s.replace(before,after)
    replace_one('''                if(mode==RouteKernelBridge.OFF)return false;
                experimentTerminal=terminal;''','''                TaskWireAudit.note("route_begin",mode,experiment.transferring()?1:0,0);
                if(mode==RouteKernelBridge.OFF)return false;
                experimentTerminal=terminal;''')
    replace_one('''                int mode=experiment.observed(experimentLease,screen);''','''                int mode=experiment.observed(experimentLease,screen);
                TaskWireAudit.note("route_observed",mode,0,0);
                if(!experimentalReceiptWait&&c instanceof RouteNavProbe)((RouteNavProbe)c).afterReceiptObservation();''')
    replace_one('''                    experiment.publishOnVerifiedFinish(experimentLease,screen,true);''','''                    boolean learned=experiment.publishOnVerifiedFinish(experimentLease,screen,true);
                    TaskWireAudit.note("route_published",learned?1:0,0,0);''')
    replace_one('''                experimentProposal.decision.routeCandidate=true;''','''                experimentProposal.decision.routeCandidate=true;
                TaskWireAudit.note("route_replay_proposal",1,0,0);''')
    replace_one('''                final long[] actionAt={0};''',
        '''                final long[] actionAt={0};
                final boolean[] physicalAttempt={false};''')
    replace_one('''                                return actual.control.performAction(actual.action);''',
        '''                                physicalAttempt[0]=true;
                                return actual.control.performAction(actual.action);''')
    replace_one('''                if(!success){
                    abandonExperiment();
                    if(reservation.refused()){''','''                TaskWireAudit.note("route_dispatch",success?1:0,physicalAttempt[0]?1:0,experiment.transferring()?1:0);
                TaskWireAudit.note("route_reservation",reservation.refused()?1:0,reservation.uncertain()?1:0,run.count());
                if(!success){
                    abandonExperiment();
                    if(reservation.refused()){''')
    replace_one('''            experimentAwaiting=true;
            experimentReceiptAt=experimentalReceiptWait&&d.routeCandidate&&experiment.mode()==RouteKernelBridge.REPLAY?now():-1;''','''            experimentAwaiting=true;
            TaskWireAudit.note("route_receipt",1,0,0);
            experimentReceiptAt=experimentalReceiptWait&&d.routeCandidate&&experiment.mode()==RouteKernelBridge.REPLAY?now():-1;''')
    replace_one('''                            experimentReceiptWaitUsed=true;delay(APP,waitMs,this::observe);return true;''',
        '''                            experimentReceiptWaitUsed=true;
                            TaskWireAudit.note("route_receipt_wait",(int)waitMs,(int)(now()-experimentReceiptAt),0);
                            delay(APP,waitMs,this::observe);
                            if(c instanceof RouteNavProbe)((RouteNavProbe)c).afterReceiptObservation();
                            return true;''')
    replace_one('''            if(answer!=null&&sameWindow(second)&&valid(owner,tag)&&exactAllowed()&&
                proofGeneration==exactGeneration&&observed==contentEvents){''',
        '''            TaskWireAudit.note("confirm",answer!=null?1:0,observed,contentEvents);
            if(answer!=null&&sameWindow(second)&&valid(owner,tag)&&exactAllowed()&&
                proofGeneration==exactGeneration&&observed==contentEvents){''')
    replace_one('''        exactRetryUsed=true;exactRetryPending=true;exactGeneration++;''',
        '''        exactRetryUsed=true;exactRetryPending=true;exactGeneration++;
        TaskWireAudit.note("retry_armed",exactGeneration,contentEvents,movement);''')
    p.write_text(s)
    p=src/'LiveScreen.java';s=p.read_text()
    replace_one('''                    ReadSource source=pairSource(match.label,match.box,node,box);''',
        '''                    ReadSource source=pairSource(match.label,match.box,node,box);
                    TaskWireAudit.note("pair_source",source!=null?1:0,match.index,0);''')
    replace_one('''            exactVerified=p;''','''            exactVerified=p;
            TaskWireAudit.note("source_verified",1,0,0);''')
    p.write_text(s)
PY
    python3 tools/route20x/ci/native-task/phase_instrument.py "$src"
    javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$tmp/combined-$lane-classes" "$src/"*.java
    "$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/combined-$lane-dex" "$tmp/combined-$lane-classes/nl/lokaal/aiknop/"*.class
    "$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/combined-$lane-unsigned.apk"
    (cd "$tmp/combined-$lane-dex"; "$bt/aapt" add "$tmp/combined-$lane-unsigned.apk" classes.dex)
    "$bt/zipalign" -f 4 "$tmp/combined-$lane-unsigned.apk" "$tmp/combined-$lane-aligned.apk"
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/combined-$lane.apk" "$tmp/combined-$lane-aligned.apk"
    "$bt/apksigner" verify "$tmp/combined-$lane.apk"
    perms=$("$bt/aapt" dump permissions "$tmp/combined-$lane.apk" | grep uses-permission | sort)
    test "$(printf '%s\n' "$perms" | wc -l)" = 2
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE'"
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE_SPECIAL_USE'"
done
bash tools/route20x/ci/link-peer/android/build.sh "$sdk" "$tmp/combined-peer"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/combined-peer.apk" "$tmp/combined-peer/peer-unsigned.apk"
"$bt/apksigner" verify "$tmp/combined-peer.apk"
