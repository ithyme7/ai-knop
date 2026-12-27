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
for lane in strict burst; do
    mkdir -p "$tmp/task-language-$lane-source" "$tmp/task-language-$lane-classes" "$tmp/task-language-$lane-dex"
    git archive "$baseline" ai-knop | tar -xf - -C "$tmp/task-language-$lane-source"
    src="$tmp/task-language-$lane-source/ai-knop"
    if [ "$lane" = strict ] || [ "$lane" = burst ]; then
        for patch in exact-read/exact-read.patch exact-entry/exact-entry.patch exact-retry/exact-retry.patch exact-pair/exact-pair.patch; do
            (cd "$tmp/task-language-$lane-source"; git apply --check "$root/tools/route20x/$patch"; git apply "$root/tools/route20x/$patch")
        done
    fi
    if [ "$lane" = strict ] || [ "$lane" = burst ]; then
        for part in exact-language exact-question exact-burst; do
            (cd "$tmp/task-language-$lane-source"; git apply --check "$root/tools/route20x/$part/$part.patch"; git apply "$root/tools/route20x/$part/$part.patch")
        done
    fi
    for name in Companion.java LivePanel.java; do
        sed -i -e 's/new InputFilter\[\]/new android.text.InputFilter[]/g' -e 's/new InputFilter.LengthFilter/new android.text.InputFilter.LengthFilter/g' "$src/$name"
    done
    cp tools/route20x/ci/native-exact-burst/RouteTaskProbe.java tools/route20x/ci/native-combined/TaskWireAudit.java "$src/"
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
if sys.argv[2] in ('strict','burst'):
    p=src/'Controls.java';s=p.read_text()
    old='final LiveAgent live=new LiveAgent(this);'
    assert s.count(old)==1
    p.write_text(s.replace(old,'final LiveAgent live=new LiveAgent(this,true,true,'+('true' if sys.argv[2]=='burst' else 'false')+');'))
    p=src/'LiveAgent.java';s=p.read_text()
    def replace_one(before,after):
        global s
        assert s.count(before)==1, before
        s=s.replace(before,after)
    replace_one('''            if(experimentalExactRead&&routeScope()&&prior==null&&!spoken&&!run.reading&&run.task&&''',
        '''            TaskWireAudit.note("preview",routeScope()?1:0,run.task?1:0,(run.reading?1:0)|(c.stopReady()?2:0));
            if(experimentalExactRead&&routeScope()&&prior==null&&!spoken&&!run.reading&&run.task&&''')
    replace_one('''                if(exactRead!=null)exactWindow=c.targetId;''',
        '''                if(exactRead!=null)exactWindow=c.targetId;
                TaskWireAudit.note("parse",exactRead!=null?1:0,exactWindow==c.targetId?1:0,contentEvents);''')
    replace_one('''        exactRead=null;exactWindow=-1;exactTried=false;''',
        '''        if(exactRead!=null)TaskWireAudit.note("drop",exactTried?1:0,contentEvents,0);
        exactRead=null;exactWindow=-1;exactTried=false;''')
    replace_one('''        return !exactRetryPending&&exactProofScope();''',
        '''        boolean allowed=!exactRetryPending&&exactProofScope();
        TaskWireAudit.note("allowed",allowed?1:0,exactRead!=null?1:0,contentEvents);
        return allowed;''')
    replace_one('''    private boolean exactLocal(LiveScreen first){
''',
        '''    private boolean exactLocal(LiveScreen first){
        // If no actual eligible first event occurred during the first scan,
        // inject one now in this disposable probe only. No OS event is hidden.
        if(c instanceof RouteTaskProbe&&active()&&run.localExactOnly&&!exactRetryUsed&&
           !exactRetryPending&&exactRead!=null&&exactAllowed())((RouteTaskProbe)c).seedBurst(this);
        if(!active())return true; // actual STOP can occur in the injected test
        TaskWireAudit.note("local",first.exactEvents,contentEvents,
            (first.exactAvailable()?1:0)|(first.exactUnstable?2:0)|(exactRead!=null?4:0));
''')
    replace_one('''            if(answer!=null&&sameWindow(second)&&valid(owner,tag)&&exactAllowed()&&
                proofGeneration==exactGeneration&&observed==contentEvents){''',
        '''            TaskWireAudit.note("confirm",answer!=null?1:0,observed,contentEvents);
            if(answer!=null&&sameWindow(second)&&valid(owner,tag)&&exactAllowed()&&
                proofGeneration==exactGeneration&&observed==contentEvents){''')
    replace_one('''    private void exactWindowEvent(AccessibilityEvent e){
        CharSequence source=e.getPackageName();''',
        '''    private void exactWindowEvent(AccessibilityEvent e){
        CharSequence source=e.getPackageName();
        TaskWireAudit.note("window_event",e.getEventType(),e.getWindowId()==c.targetId?1:0,
            source==null?0:apps[index].pkg.contentEquals(source)?1:c.getPackageName().contentEquals(source)?2:3);''')
    replace_one('''        exactRetryUsed=true;exactRetryPending=true;exactGeneration++;''',
        '''        exactRetryUsed=true;exactRetryPending=true;exactGeneration++;
        TaskWireAudit.note("retry_armed",exactGeneration,contentEvents,movement);''')
    replace_one('''        exactRetryBounds=new Rect(c.targetBounds);
    }
    private boolean retryExact(){''',
        '''        exactRetryBounds=new Rect(c.targetBounds);
        if(c instanceof RouteTaskProbe)((RouteTaskProbe)c).injectBurst(this);
    }
    private boolean retryExact(){''')
    replace_one('''                exactBurstMerged=true;exactGeneration++;''',
        '''                exactBurstMerged=true;exactGeneration++;
                TaskWireAudit.note("burst_merged",exactGeneration,contentEvents,movement);''')
    replace_one('''        delay(APP,35,this::observe);return true;''',
        '''        TaskWireAudit.note("retry_resumed",exactGeneration,contentEvents,movement);
        delay(APP,35,this::observe);return true;''')
    p.write_text(s)
    p=src/'LiveScreen.java';s=p.read_text()
    replace_one('''                    ReadSource source=pairSource(match.label,match.box,node,box);''',
        '''                    ReadSource source=pairSource(match.label,match.box,node,box);
                    TaskWireAudit.note("pair_source",source!=null?1:0,match.index,0);''')
    replace_one('''        boolean eligible=exactNode(node,box);
        exactFrame.see''','''        boolean eligible=exactNode(node,box);
        TaskWireAudit.note("source",eligible?1:0,exactRequest.labelOf(text),exactRequest.labelOf(desc));
        exactFrame.see''')
    replace_one('''        pendingPairs=null;exactFrame=null;
        if(p==null)return;''','''        pendingPairs=null;exactFrame=null;
        TaskWireAudit.note("frame_prove",p!=null?1:0,0,0);
        if(p==null)return;''')
    replace_one('''                if(!n.refresh()){exactUnstable=true;return;}''',
        '''                if(!n.refresh()){TaskWireAudit.note("source_refresh_failed",i,0,0);exactUnstable=true;return;}''')
    replace_one('''            exactVerified=p;''','''            exactVerified=p;
            TaskWireAudit.note("source_verified",1,0,0);''')
    p.write_text(s)
PY
    python3 tools/route20x/ci/native-task/phase_instrument.py "$src"
    javac -encoding UTF-8 -source 8 -target 8 -cp "$jar" -d "$tmp/task-language-$lane-classes" "$src/"*.java
    "$bt/d8" --min-api 35 --lib "$jar" --output "$tmp/task-language-$lane-dex" "$tmp/task-language-$lane-classes/nl/lokaal/aiknop/"*.class
    "$bt/aapt" package -f -M "$src/AndroidManifest.xml" -S "$src/res" -I "$jar" -F "$tmp/task-language-$lane-unsigned.apk"
    (cd "$tmp/task-language-$lane-dex"; "$bt/aapt" add "$tmp/task-language-$lane-unsigned.apk" classes.dex)
    "$bt/zipalign" -f 4 "$tmp/task-language-$lane-unsigned.apk" "$tmp/task-language-$lane-aligned.apk"
    "$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/task-exact-burst-$lane.apk" "$tmp/task-language-$lane-aligned.apk"
    "$bt/apksigner" verify "$tmp/task-exact-burst-$lane.apk"
    perms=$("$bt/aapt" dump permissions "$tmp/task-exact-burst-$lane.apk" | grep uses-permission | sort)
    test "$(printf '%s\n' "$perms" | wc -l)" = 2
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE'"
    printf '%s\n' "$perms" | grep -q "android.permission.FOREGROUND_SERVICE_SPECIAL_USE'"
done
bash tools/route20x/ci/link-peer/android/build.sh "$sdk" "$tmp/task-language-peer"
"$bt/apksigner" sign --ks "$tmp/throwaway.p12" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$tmp/task-exact-burst-peer.apk" "$tmp/task-language-peer/peer-unsigned.apk"
"$bt/apksigner" verify "$tmp/task-exact-burst-peer.apk"
