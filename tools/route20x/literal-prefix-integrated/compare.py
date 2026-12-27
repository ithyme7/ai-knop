"""Compile isolated Android prefix composition and check original gate wiring.
No native execution, performance or physical result in this job.
"""
import argparse,io,json,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--android-jar',required=True,type=Path)
    a=p.parse_args();sdk=a.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='literal-prefix-integrated-') as name:
        root=Path(name)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],a.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        manifest=(src/'AndroidManifest.xml').read_bytes();transport=(src/'ModelLink.java').read_bytes()
        patches=[HERE.parent/folder/(folder+'.patch') for folder in ('literal-destination','literal-entry','literal-named-review','literal-named-recovery')]
        patches.append(HERE/'literal-prefix-integrated.patch')
        for patch in patches:
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        run(['git','apply','--reverse','--check',patches[-1]],root)
        agent=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        live=(src/'Live.java').read_text();menu=(src/'MenuStore.java').read_text();main=(src/'Main.java').read_text()
        controls=(src/'Controls.java').read_text()
        memory=(HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemory.java').read_text()
        expected=memory.replace('    private boolean sceneKey(Fingerprint f)','    static boolean structural(String label){return code(label)>=0;}\n    private boolean sceneKey(Fingerprint f)').replace(
            '    void abort(Session s){if(s==current)close(s,false);}','    void abort(Session s){if(s==current)close(s,false);}\n    void reject(Session s){if(s==current)close(s,true);}')
        checks={
            'manifest unchanged':(src/'AndroidManifest.xml').read_bytes()==manifest,
            'transport unchanged':(src/'ModelLink.java').read_bytes()==transport,
            'original default constructor':'final LiveAgent live=new LiveAgent(this);' in controls,
            'default no provider':'this(service,experimentalLiteralDestination,experimentalLiteralNamedReview,experimentalLiteralRecovery,null);' in agent,
            'provider only when all literal gates': 'this.prefixIdentity=experimentalLiteralDestination&&experimentalLiteralNamedReview&&experimentalLiteralRecovery?prefixIdentity:null;' in agent,
            'no production provider':'interface PrefixIdentity { Object current(); }' in agent and 'new LiteralPrefixMemory()' in agent,
            'closed helper identity':(src/'LiteralPrefixMemory.java').read_text()==expected,
            'shape helper identity':(src/'LiteralPrefixShape.java').read_bytes()==(HERE.parent/'literal-prefix-memory'/'LiteralPrefixShape.java').read_bytes(),
            'route setting':'getBoolean(MenuStore.SETTING,true)' in agent and 'c.allApps()' in agent,
            'link identity':'link!=prefixLink' in agent and 'link==ModelLink.approvals()' in agent,
            'scope provider':'Object token=prefixIdentity.current();' in agent,
            'explicit direct named goal':'!literalDirect||!literalNamedAllowed()' in agent and 'LiteralNamedReview.goal(run.goal,literalDestination.title)' in agent,
            'policy generation':'revision==MenuStore.prefixRevision()' in agent and 'prefixRevision.incrementAndGet()' in menu,
            'erase and toggles':'static void clear(Context c){prefixPolicyChanged();' in menu and main.count('MenuStore.prefixPolicyChanged();')==2,
            'full raw hierarchy':'prefixParents.add(count-1);' in screen and 'prefixFrame.invalidate();' in screen,
            'whole node safety':'!bounds.contains(box)||!own(n)' in screen and 'n.isEditable()||n.isCheckable()||n.isSelected()||n.isScrollable()' in screen,
            'complete fresh inspection':'scan.verifyPrefixShape();' in screen and 'literal!=null||scan.prefixFrame!=null' in screen,
            'privacy bounds':'masks.isEmpty()&&surfaces==0&&horizontalSurfaces==0&&repeatedNames.isEmpty()' in screen,
            'exact button':'screen.exactPrefixButton(h,proposal.label())' in agent and 'label.contentEquals(n.getText())' in screen,
            'strict epochs':'s.literalUnsafeWindows==literalUnsafeWindows' in agent and 's.literalUnsafeContents==literalUnsafeContents&&literalFresh(s)' in agent,
            'two exact structural observations':'!before.literalPrefixShape.equals(after.literalPrefixShape)||!before.key().equals(after.key())' in agent,
            'fresh named priority':'observePrefix(screen);\n            if(proposeLiteralNamed(screen))return;\n            if(proposePrefix(screen))return;' in agent,
            'actual approval ticket retained':'literalNamedTicket=new LiteralNamedReview.Ticket' in agent,
            'marker default off':'this(action,index,x,y,value,text,local,literalReview,false);' in live,
            'marker closed':'!LiteralPrefixMemory.structural(item.label)' in live,
            'no manual escalation':'if(decision.literalPrefix&&(manual||granted||browse)){retry();return;}' in agent,
            'one-use claim':'prefixMemory.claim(prefixSession,run,context.token,context.revision,offer' in agent,
            'original reserve':'if(!run.reserve(run.tag(),now(),after.visualKey(pixels)' in agent,
            'receipt only actual acceptance':'prefixAccepted(prefixReceipt,h,d);' in agent,
            'fresh proof before publish':'publishPrefix(second,request);\n                checkedFact=' in agent and 'prefixMemory.publish(prefixSession,run' in agent,
            'STOP and pause clear':'private void clearWork(){\n        abortPrefix(false);prefixStarted=true;' in agent,
            'refresh abandons stale':'abortPrefix(true);prefixStarted=true;' in agent,
            'failure aborts':'if(!success){\n                abortPrefix(true);' in agent,
        }
        start=agent.index('PrefixReceipt prefixReceipt=prefixPreflight')
        checks['claim before reserve before dispatch before receipt']=start<agent.index('if(!run.reserve(',start)<agent.index('if(d.literalPrefix&&!prefixReceiptCurrent(prefixReceipt,true))',start)<agent.index('success=h.control.performAction(h.action)',start)<agent.index('prefixAccepted(prefixReceipt,h,d);',start)
        checks['named approval before prefix preflight']=agent.rindex('literalNamedPending=null;',0,start)<start and agent.rfind('ticket.take(run,literalDestination',0,start)>0
        if not all(checks.values()):raise AssertionError([k for k,v in checks.items() if not v])
        for name in ('Companion.java','LivePanel.java'):
            f=src/name;f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]').replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        tests=[HERE.parent/'literal-prefix-memory'/'LiteralPrefixMemoryTest.java',HERE.parent/'literal-prefix-memory'/'LiteralPrefixShapeTest.java',HERE/'LiteralPrefixDispatchTest.java',HERE.parent/'literal-proof-recovery'/'LiteralProofRecoveryTest.java',HERE.parent/'literal-named-review'/'LiteralNamedReviewTest.java']
        compile_java(tests,test,output)
        proof={}
        for name in ('LiteralPrefixMemoryTest','LiteralPrefixShapeTest','LiteralPrefixDispatchTest','LiteralProofRecoveryTest','LiteralNamedReviewTest'):
            cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.'+name]
            x=run(cmd).decode().strip();y=run(cmd).decode().strip()
            if x!=y:raise AssertionError('nonidentical controls '+name)
            proof[name]=int(x.rsplit(' ',1)[1])
        print(json.dumps(dict(baseline_ref=REF,measurement='literal_prefix_integration_host_only',source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=proof,actual_model_calls=0,physical_device_runs=0),indent=2))
if __name__=='__main__':main()
