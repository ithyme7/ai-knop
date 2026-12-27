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
    mkdir -p "$tmp/task-destination-$lane-source" "$tmp/task-destination-$lane-classes" "$tmp/task-destination-$lane-dex"
    git archive "$baseline" ai-knop | tar -xf - -C "$tmp/task-destination-$lane-source"
    src="$tmp/task-destination-$lane-source/ai-knop"
    if [ "$lane" = candidate ]; then
        for patch in current-destination/current-destination.patch current-destination-entry/current-destination-entry.patch current-destination-retry/current-destination-retry.patch; do
            (cd "$tmp/task-destination-$lane-source"; git apply --check "$root/tools/route20x/$patch"; git apply "$root/tools/route20x/$patch")
        done
    fi
    for name in Companion.java LivePanel.java; do
        sed -i -e 's/new InputFilter\[\]/new android.text.InputFilter[]/g' -e 's/new InputFilter.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$src/$name"
    done
    cp tools/route20x/ci/native-destination-task/RouteTaskProbe.java tools/route20x/ci/native-combined/TaskWireAudit.java "$src/"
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
p=src/'ModelLink.java';s=p.read_text()
old='if(Os.pwrite(file.getFileDescriptor(),slot,0,slot.length,0)!=slot.length)throw new IOException();'
assert s.count(old)==1
p.write_text(s.replace(old,old+'\n            TaskWireAudit.record(kind,seq,raw,payload);'))
if sys.argv[2]=='candidate':
    p=src/'Controls.java';s=p.read_text()
    old='final LiveAgent live=new LiveAgent(this);'
    assert s.count(old)==1
    p.write_text(s.replace(old,'final LiveAgent live=new LiveAgent(this,true);'))
    p=src/'LiveAgent.java';s=p.read_text()
    def replace_one(before,after):
        global s
        assert s.count(before)==1, before
        s=s.replace(before,after)
    replace_one('''            if(experimentalCurrentDestination&&routeScope()&&prior==null&&!spoken&&!run.reading&&''',
        '''            TaskWireAudit.note("destination_preview",routeScope()?1:0,run.task?1:0,run.reading?1:0);
            if(experimentalCurrentDestination&&routeScope()&&prior==null&&!spoken&&!run.reading&&''')
    replace_one('''                if(currentDestination!=null)destinationWindow=c.targetId;''',
        '''                if(currentDestination!=null)destinationWindow=c.targetId;
                TaskWireAudit.note("destination_parse",currentDestination!=null?1:0,contentEvents,0);''')
    replace_one('''    private void dropCurrentDestination(){
        currentDestination=null;destinationWindow=-1;''',
        '''    private void dropCurrentDestination(){
        if(currentDestination!=null)TaskWireAudit.note("destination_drop",destinationTried?1:0,contentEvents,0);
        currentDestination=null;destinationWindow=-1;''')
    replace_one('''    private boolean currentDestination(LiveScreen first){
        if(destinationRetryPending){''',
        '''    private boolean currentDestination(LiveScreen first){
        TaskWireAudit.note("destination_first",first.destinationProof!=null?1:0,first.destinationEvents,contentEvents);
        if(destinationRetryPending){''')
    replace_one('''                String title=currentDestination.title;destinationConfirmed=true;dropCurrentDestination();''',
        '''                TaskWireAudit.note("destination_confirmed",1,events,contentEvents);
                String title=currentDestination.title;destinationConfirmed=true;dropCurrentDestination();''')
    replace_one('''    private void destinationWindowEvent(AccessibilityEvent e){
        CharSequence source=e.getPackageName();''',
        '''    private void destinationWindowEvent(AccessibilityEvent e){
        CharSequence source=e.getPackageName();
        TaskWireAudit.note("destination_window_event",e.getEventType(),e.getWindowId()==destinationWindow?1:0,
            source==null?0:apps[index].pkg.contentEquals(source)?1:c.getPackageName().contentEquals(source)?2:3);''')
    replace_one('''        destinationRetryUsed=true;destinationRetryPending=true;destinationGeneration++;''',
        '''        destinationRetryUsed=true;destinationRetryPending=true;destinationGeneration++;
        TaskWireAudit.note("destination_retry_armed",destinationGeneration,contentEvents,movement);''')
    replace_one('''        delay(APP,35,this::observe);return true;
    }
    private void refuseDestination(){''',
        '''        TaskWireAudit.note("destination_retry_resumed",destinationGeneration,contentEvents,movement);
        delay(APP,35,this::observe);return true;
    }
    private void refuseDestination(){
        TaskWireAudit.note("destination_refused",destinationFinishing?1:0,0,0);''')
    replace_one('''        dropCurrentDestination();destinationFinishing=true;destinationTried=false;''',
        '''        dropCurrentDestination();destinationFinishing=true;destinationTried=false;
        TaskWireAudit.note("destination_final_check",1,run.turns(),run.count());''')
    p.write_text(s)
    p=src/'LiveScreen.java';s=p.read_text()
    replace_one('''            destinationFrame.see(text,desc,eligible,eligible?new HeadingSource(n,box):null);''',
        '''            TaskWireAudit.note("destination_source",eligible?1:0,0,0);
            destinationFrame.see(text,desc,eligible,eligible?new HeadingSource(n,box):null);''')
    replace_one('''        destinationFrame=null;
        if(proof==null)return;''',
        '''        destinationFrame=null;
        TaskWireAudit.note("destination_frame",proof!=null?1:0,0,0);
        if(proof==null)return;''')
    replace_one('''            destinationProof=proof;''',
        '''            destinationProof=proof;
            TaskWireAudit.note("destination_verified",1,0,0);''')
    p.write_text(s)
PY
    python3 tools/route20x/ci/native-task/phase_instrument.py "$src"
    javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$tmp/task-destination-$lane-classes" "$src/"*.java
    "$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/task-destination-$lane-dex" "$tmp/task-destination-$lane-classes/nl/lokaal/aiknop/"*.class
    "$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/task-destination-$lane-unsigned.apk"
    (cd "$tmp/task-destination-$lane-dex"; "$bt/aapt" add "$tmp/task-destination-$lane-unsigned.apk" classes.dex)
    "$bt/zipalign" -f 4 "$tmp/task-destination-$lane-unsigned.apk" "$tmp/task-destination-$lane-aligned.apk"
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/task-destination-$lane.apk" "$tmp/task-destination-$lane-aligned.apk"
    "$bt/apksigner" verify "$tmp/task-destination-$lane.apk"
    perms=$("$bt/aapt" dump permissions "$tmp/task-destination-$lane.apk" | grep uses-permission | sort)
    test "$(printf '%s\n' "$perms" | wc -l)" = 2
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE'"
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE_SPECIAL_USE'"
done
bash tools/route20x/ci/link-peer/android/build.sh "$sdk" "$tmp/task-destination-peer"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/task-destination-peer.apk" "$tmp/task-destination-peer/peer-unsigned.apk"
"$bt/apksigner" verify "$tmp/task-destination-peer.apk"
