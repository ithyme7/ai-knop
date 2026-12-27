#!/usr/bin/env bash
# Two isolated 10.6-derived runner lanes: action shape vs verified heading.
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
for lane in shape heading; do
    mkdir -p "$tmp/task-heading-routes-$lane-source" "$tmp/heading-routes-$lane-classes" "$tmp/heading-routes-$lane-dex"
    git archive "$baseline" ai-knop | tar -xf - -C "$tmp/task-heading-routes-$lane-source"
    src="$tmp/task-heading-routes-$lane-source/ai-knop"
    work="$tmp/task-heading-routes-$lane-source"
    mkdir -p "$work/tools/route20x/java"
    cp tools/route20x/java/RouteKernel.java "$work/tools/route20x/java/"
    for patch in heading-routes/heading-routes.patch android/runner-hooks.patch; do
        (cd "$work"; git apply --check "$root/tools/route20x/$patch"; git apply "$root/tools/route20x/$patch")
    done
    sed 's/^package route20x;/package nl.lokaal.aiknop;/' "$work/tools/route20x/java/RouteKernel.java" > "$src/RouteKernel.java"
    cp tools/route20x/android/RouteKernelBridge.java tools/route20x/android/StructuralRows.java tools/route20x/ci/native-route/FixtureScope.java "$src/"
    (cd "$work"; git apply --check "$root/tools/route20x/heading-routes/android-heading.patch"; git apply "$root/tools/route20x/heading-routes/android-heading.patch")
    (cd "$work"; git apply --check "$root/tools/route20x/heading-retry/heading-retry.patch"; git apply "$root/tools/route20x/heading-retry/heading-retry.patch")
    (cd "$work"; git apply --check "$root/tools/route20x/heading-preflight/heading-preflight.patch"; git apply "$root/tools/route20x/heading-preflight/heading-preflight.patch")
    for name in Companion.java LivePanel.java; do
        sed -i -e 's/new InputFilter\[\]/new android.text.InputFilter[]/g' -e 's/new InputFilter.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$src/$name"
    done
    cp tools/route20x/ci/native-heading-routes/RouteNavProbe.java tools/route20x/ci/native-combined/TaskWireAudit.java "$src/"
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
if sys.argv[2] in ('shape','heading'):
    p=src/'Controls.java';s=p.read_text()
    old='final LiveAgent live=new LiveAgent(this);'
    assert s.count(old)==1
    p.write_text(s.replace(old,'final LiveAgent live=new LiveAgent(this,new FixtureScope(this),'+('true' if sys.argv[2]=='heading' else 'false')+');'))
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
                TaskWireAudit.note("route_observed",mode,0,0);''')
    replace_one('''                    experiment.publishOnVerifiedFinish(experimentLease,screen,true);''','''                    boolean learned=experiment.publishOnVerifiedFinish(experimentLease,screen,true);
                    TaskWireAudit.note("route_published",learned?1:0,0,0);''')
    replace_one('''                experimentProposal.decision.routeCandidate=true;''','''                experimentProposal.decision.routeCandidate=true;
                TaskWireAudit.note("route_replay_proposal",1,0,0);''')
    replace_one('''                if(!success){
                    abandonExperiment();
                    if(attempted[0]){''','''                TaskWireAudit.note("route_dispatch",success?1:0,attempted[0]?1:0,experiment.transferring()?1:0);
                if(!success){
                    abandonExperiment();
                    if(attempted[0]){''')
    replace_one('''            experimentAwaiting=true;
        }catch(RuntimeException invalidScope){abandonExperiment();}''','''            experimentAwaiting=true;
            TaskWireAudit.note("route_receipt",1,0,0);
        }catch(RuntimeException invalidScope){abandonExperiment();}''')
    # A weaker, legacy shape-only menu hint is not part of either test
    # lane. Ordinary ReflexPath and the model-policy fallback remain.
    replace_one('if(!run.reading&&!experimentHeadingGoal&&routeScope()&&prior==null&&!lab&&apps.length==1&&c.allApps())',
                'if(false&&!run.reading&&!experimentHeadingGoal&&routeScope()&&prior==null&&!lab&&apps.length==1&&c.allApps())')
    replace_one('''                s.movement=position;
                if(captureHeading&&(headingEvents''',
                '''                s.movement=position;
                if(captureHeading){
                    int mask=(headingEvents!=contentEvents?1:0)|(headingWindows!=experimentWindowEpoch?2:0)|
                        (position!=movement?4:0)|(s.window!=c.targetId?8:0)|
                        (!s.bounds.equals(c.targetBounds)?16:0)|(!s.pkg.equals(c.targetPackage)?32:0);
                    if(mask!=0)TaskWireAudit.note("heading_invalidated",s.structuralHeading(),mask,0);
                }
                if(captureHeading&&(headingEvents''')
    replace_one('''        if(recovery==RouteHeadingRecovery.NONE)return false;
        if(recovery==RouteHeadingRecovery.INITIAL)experimentInitialRetryUsed=true;''',
                '''        if(recovery==RouteHeadingRecovery.NONE)return false;
        TaskWireAudit.note("heading_retry_armed",recovery,0,0);
        if(recovery==RouteHeadingRecovery.INITIAL)experimentInitialRetryUsed=true;''')
    replace_one('''            if(!eligible||c.window(false,pkg,true)==null){
                abandonExperiment();experimentTried=true;reread();return;
            }
            observe(); // independently refresh and traverse the entire current native tree''',
                '''            if(!eligible||c.window(false,pkg,true)==null){
                TaskWireAudit.note("heading_retry_aborted",recovery,0,0);
                abandonExperiment();experimentTried=true;reread();return;
            }
            TaskWireAudit.note("heading_retry_resumed",recovery,0,0);
            observe(); // independently refresh and traverse the entire current native tree''')
    replace_one('''                if(incomplete>0)signal(RunSignals.PART_OK);''',
                '''                if(captureHeading)TaskWireAudit.note("heading_scan",s.structuralHeading(),0,0);
                if(incomplete>0)signal(RunSignals.PART_OK);''')
    replace_one('''                before.structuralHeading(),after.structuralHeading())){retry();return;}''',
                '''                before.structuralHeading(),after.structuralHeading())){
                TaskWireAudit.note("heading_preflight_reject",before.structuralHeading(),after.structuralHeading(),run.count());
                retry();return;
            }''')
    p.write_text(s)
    # Test-only closed title projection. 10.6 emits routeTitles only for
    # goal-mentioned labels, so the fixed peer otherwise cannot distinguish
    # the two deliberately equal button layouts. This adds no fixture graph
    # or secret; the real scanner's passive heading set is the source.
    p=src/'LiveScreen.java';s=p.read_text()
    replace_one('''                if(count>0)data.put("routeTitles",titles);''',
                '''                if(count>0)data.put("routeTitles",titles);
                if("nl.routeproef.atlas".equals(pkg)){
                    JSONArray fixtureHeadings=new JSONArray();
                    for(String title:headings)
                        if(java.util.Arrays.asList("Overzicht","Verkennen","Informatie","Bibliotheek","Collecties","Details").contains(title))
                            fixtureHeadings.put(title);
                    if(fixtureHeadings.length()>0)data.put("fixtureHeadings",fixtureHeadings);
                }''')
    p.write_text(s)
PY
    javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$tmp/heading-routes-$lane-classes" "$src/"*.java
    "$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/heading-routes-$lane-dex" "$tmp/heading-routes-$lane-classes/nl/lokaal/aiknop/"*.class
    "$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/heading-routes-$lane-unsigned.apk"
    (cd "$tmp/heading-routes-$lane-dex"; "$bt/aapt" add "$tmp/heading-routes-$lane-unsigned.apk" classes.dex)
    "$bt/zipalign" -f 4 "$tmp/heading-routes-$lane-unsigned.apk" "$tmp/heading-routes-$lane-aligned.apk"
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/heading-routes-$lane.apk" "$tmp/heading-routes-$lane-aligned.apk"
    "$bt/apksigner" verify "$tmp/heading-routes-$lane.apk"
    perms=$("$bt/aapt" dump permissions "$tmp/heading-routes-$lane.apk" | grep uses-permission | sort)
    test "$(printf '%s\n' "$perms" | wc -l)" = 2
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE'"
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE_SPECIAL_USE'"
done
bash tools/route20x/ci/link-peer/android/build.sh "$sdk" "$tmp/heading-routes-peer"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/heading-routes-peer.apk" "$tmp/heading-routes-peer/peer-unsigned.apk"
"$bt/apksigner" verify "$tmp/heading-routes-peer.apk"
