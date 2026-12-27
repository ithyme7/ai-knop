"""Build the isolated default-off catalog-overlap experiment.
No SDK stubs simulated as Android proof; JVM controls only, no timing.
"""
import argparse,io,json,sys,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'exact-entry'))
from compare_exact_entry import REF,run,compile_java

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    parser.add_argument('--android-jar',required=True,type=Path)
    args=parser.parse_args();sdk=args.android_jar.resolve()
    with tempfile.TemporaryDirectory(prefix='catalog-overlap-') as tmp:
        root=Path(tmp)
        with tarfile.open(fileobj=io.BytesIO(run(['git','archive',REF,'ai-knop'],args.checkout)),mode='r:') as tar:
            tar.extractall(root,filter='data')
        src=root/'ai-knop'
        for part in ('exact-read','exact-entry','exact-retry'):
            patch=HERE.parent/part/(part+'.patch')
            run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        patch=HERE/'catalog-overlap.patch'
        run(['git','apply','--check',patch],root);run(['git','apply',patch],root)
        live=(src/'LiveAgent.java').read_text();screen=(src/'LiveScreen.java').read_text()
        panel=(src/'LivePanel.java').read_text();apps=(src/'PhoneApps.java').read_text()
        checks=[
            'LivePanel(Controls service){this(service,false);}' in panel,
            'new LivePanel(this)' in (src/'Controls.java').read_text(),
            'load(turn,null);\n                c.preparing("Even kijken…");' in panel,
            'CatalogOverlapGate.cancel(turn==generation,c.mode==VERIFY,c.stopReady(),c.closing)' in panel,
            'if(turn==generation){clear();c.cancel(' in panel,
            'if(turn!=generation||c.mode!=(quick?VERIFY:CARD)||!c.stopReady()||c.closing)return;' in panel,
            'lookup.cancel(true)' in panel,
            'ui.post(()->cb.done(choices))' in apps,
            'if(!exactStart())' in panel,
            'access.allows(goal,selected,catalog,current' in panel,
            'c.armDirect(label' in panel,
            'if(access!=ModelLink.approvals()||!allowedNow(access,suggested))' in panel,
            'delay(PREVIEW,calm?340:60,()->{' in live,
            'exactRetryUsed=true;exactRetryPending=true;exactGeneration++;' in live
        ]
        if not all(checks):raise ValueError('incomplete source wiring '+str([i for i,v in enumerate(checks) if not v]))
        for name in ('Companion.java','LivePanel.java'):
            f=src/name
            f.write_text(f.read_text().replace('new InputFilter[]','new android.text.InputFilter[]')
                .replace('new InputFilter.LengthFilter','new android.text.InputFilter.LengthFilter'))
        output=root/'classes';output.mkdir()
        compile_java(sorted(src.glob('*.java')),output,sdk)
        test=root/'test';test.mkdir()
        compile_java([HERE/'CatalogOverlapTest.java'],test,output)
        cmd=['java','-cp',f'{test}:{output}:{sdk}','nl.lokaal.aiknop.CatalogOverlapTest']
        a=json.loads(run(cmd));b=json.loads(run(cmd))
        if a!=b:raise ValueError('nonidentical proof test')
        print(json.dumps(dict(baseline_ref=REF,measurement='compile_and_jvm_catalog_overlap',
            actual_model_calls=0,device_runs=0,source_wiring_assertions=len(checks),
            compiled_android_source_classes=len(list(output.rglob('*.class'))),proof=a),indent=2))
if __name__=='__main__':main()
