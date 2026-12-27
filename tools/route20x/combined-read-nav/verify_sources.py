"""Static regression controls for the exact integrated source manifest."""
from pathlib import Path
import argparse, importlib.util
NAV='c10a0d6f33a9ec04b8920cced4655219511ef95f7b1cb9d2fc9b1a6189a1a38e'
READ='d6e340402a8d8bb6c2a7e6bd72d37f571743a5c4fb252eced2a5889d91f6ea0d'
CANDIDATE='8d3951eb39923b4637059d4185ec9ba7738da81ab39a9d8e48049e54d9f337d0'
def require(ok,detail):
    if not ok:raise AssertionError(detail)
def verify(recipe,nav,read,candidate):
    before=recipe.source_inputs(nav);exact=recipe.source_inputs(read);after=recipe.source_inputs(candidate)
    require(before['sha256']==NAV and exact['sha256']==READ and after['sha256']==CANDIDATE,'source manifest mismatch')
    changed={p for p,d in after['paths'].items() if before['paths'].get(p)!=d}
    expected={'CombinedLane.java','Companion.java','ComposerWaitBudget.java','Controls.java','ExactComposerHandoff.java','ExactPrivateNotice.java','ExactRetryGate.java','ExactSubmissionGate.java','ExactViewportRead.java','Live.java','LiveAgent.java','LivePanel.java','LiveScreen.java'}
    require(changed==expected and set(before['paths']).issubset(after['paths']),'unexpected source changes')
    for f in ('ComposerWaitBudget.java','ExactComposerHandoff.java','ExactPrivateNotice.java','ExactRetryGate.java','ExactSubmissionGate.java','ExactViewportRead.java'):
        require(after['paths'][f]==exact['paths'][f],f+' changed from accepted read source')
    for f in ('AndroidManifest.xml','ModelLink.java','Main.java','MenuStore.java','LiteralStudyScope.java','LiteralPrefixStudyScope.java','StudyInstallIdentity.java'):
        require(after['paths'][f]==before['paths'][f],f+' changed from accepted navigation source')
    for f in ('RouteKernel.java','RouteKernelBridge.java','RouteDispatchGate.java','StudyScope.java','StructuralRows.java'):
        require(not (candidate/f).exists(),'old route executor present: '+f)
    for f in candidate.glob('*.java'):
        t=f.read_text()
        require('<<<<<<< NAV' not in t and '>>>>>>> READ' not in t,'merge marker: '+f.name)
        require('RouteKernelBridge' not in t,'old route executor reference: '+f.name)
    s={f:(candidate/f).read_text() for f in ('LiveAgent.java','Live.java','LivePanel.java','LiveScreen.java','Companion.java','Controls.java')}
    anchors={
        'LiveAgent.java':[
            'LiveAgent(Controls service){this(service,false);}',
            'prefixIdentity,experimentalClosedNav,experimentalLiteralLoading,false);',
            'boolean exactReadsEnabled(){return experimentalExactRead&&literalStudyScope.exactTarget();}',
            'if(run.localExactOnly&&exactReadsEnabled()&&routeScope()',
            'active()&&run.localExactOnly&&exactReadsEnabled()&&routeScope()',
            'active()&&!run.localExactOnly&&(scope()||literalDirect&&routeScope())',
            'if(prefixMemory==null||active()&&run.localExactOnly)return null;',
            'final LiteralPrefixMemory prefixScan=!r.localExactOnly',
            'if(exactLocal(screen))return;\n        if(run.localExactOnly){refuseExactQuestion();return;}\n        if(waitLiteralLoading(screen))return;',
            'if(active()&&run.localExactOnly){clear(image);refuseExactQuestion();return;}',
            'if(active()&&run.localExactOnly){refuseExactQuestion();return;}',
            'if(!exactReadsEnabled()||!run.localExactOnly||!c.stopReady()',
            'dropExactRead();exactRetryUsed=false;',
            'proofGeneration==exactGeneration&&observed==contentEvents',
        ],
        'Live.java':[
            'if(localExactOnly||!valid(tag,now)||pending||turns>=maxTurns)return false;',
            'if(localExactOnly||!valid(tag,now)||pending||watch||count()>=maxActions',
            'if(choice.closedReview!=closedPermit',
        ],
        'LiveScreen.java':[
            'if(!CombinedLane.scan(run.localExactOnly,read!=null,',
            '||scan.closedNav||scan.exactFrame!=null){',
            'if(scan.exactFrame!=null)scan.verifyExact();',
            'if(exactFrame!=null&&n.isVisibleToUser())exactFrame.invalidate();',
        ],
        'LivePanel.java':[
            'if(exactCurrent&&!localQuestion){c.cancel(',
            'if(exactCurrent){consent(false);return;}',
            'if(images||!exactQuestion()||!task()',
            'if(exactCurrent&&(share||!exactQuestion()))',
            'if(exactCurrent&&!exactQuestion()){c.cancel(',
            'c.live.startExactQuestion(text,approved,submittedWindow);return;',
        ],
        'Companion.java':['CombinedLane.entry(exactEntry,literalEntry)','experimentalLane==CombinedLane.REFUSE','!c.task.active()&&!liveInput&&c.live.localExactGoal(s)'],
        'Controls.java':['new LiveAgent(this,true,true,true,new LiteralPrefixStudyScope(this),true,true,true)','new LivePanel(this,true,true)'],
    }
    for f,checks in anchors.items():
        for anchor in checks:require(anchor in s[f],f+' missing '+anchor)
    print('verified',len(changed),'changed sources;',sum(map(len,anchors.values())),'isolation source assertions; six exact helpers unchanged')
    return after
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('recipe',type=Path);p.add_argument('nav',type=Path);p.add_argument('read',type=Path);p.add_argument('candidate',type=Path);a=p.parse_args()
    spec=importlib.util.spec_from_file_location('recipe',a.recipe);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
    verify(r,a.nav,a.read,a.candidate)
