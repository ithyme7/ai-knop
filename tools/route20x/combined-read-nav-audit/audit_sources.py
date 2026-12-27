"""Reproduce the two accepted fixture-only source manifests and inventory overlapping edits.
No compilation, device access, install, or execution of the merged source.
Use a fresh scratch directory; conflict output is explicitly non-deployable.
"""
from pathlib import Path
import argparse, importlib.util, shutil, subprocess, json
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path,help='Exact unmodified 10.6 ai-knop directory')
p.add_argument('inputs',type=Path,help='Frozen recipe inputs, see README')
p.add_argument('work',type=Path,help='New or empty scratch directory')
args=p.parse_args()
HERE=args.work.resolve()
I=args.inputs.resolve()
BASE=args.source.resolve()
if HERE.exists() and any(HERE.iterdir()):raise ValueError('work directory must be empty')
HERE.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('recipe',I/'study-build/build.py')
recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
assert recipe.source_inputs(BASE)['sha256']=='8c41c781952db060dda44c4a16899c15216ea7b4cb3d4c0b969926b11ef09fae'
for variant in ('base','read','nav','merge'):
    dest=HERE/variant/'ai-knop'
    shutil.copytree(BASE,dest)
def apply_layer(src, path):
    recipe.run(('git','apply','--check',path),src.parent)
    recipe.run(('git','apply',path),src.parent)
def edit(src,name,changes):
    p=src/name;s=p.read_text()
    for before,after in changes:s=recipe.replace_one(s,before,after)
    p.write_text(s)
def digest(src,expected):
    actual=recipe.source_inputs(src)['sha256']
    assert expected==actual,(src,actual,expected)
    print(src.parent.name,actual,flush=True)
read=HERE/'read/ai-knop';nav=HERE/'nav/ai-knop';base=HERE/'base/ai-knop';merge=HERE/'merge/ai-knop'
for part in recipe.PARTS:apply_layer(read,I/part/(part+'.patch'))
for origin,target in {'java/RouteKernel.java':'RouteKernel.java','android/RouteKernelBridge.java':'RouteKernelBridge.java','android/StructuralRows.java':'StructuralRows.java','study-build/StudyScope.java':'StudyScope.java','study-build/StudyInstallIdentity.java':'StudyInstallIdentity.java'}.items():
    raw=(I/origin).read_bytes()
    if target=='RouteKernel.java':raw=raw.replace(b'package route20x;',b'package nl.lokaal.aiknop;',1)
    (read/target).write_bytes(raw)
recipe.activate(read)
digest(read,'ea2c09addc86ad651a38b64e892b49777d243b27a1884d2a48612f7d6b198458')
candidate=read;baseline=base;temp=HERE;frozen=recipe.source_inputs(read)
patch=I/'composer-handoff'/'composer-handoff.patch'
recipe.run(('git','apply','--check',patch),candidate.parent)
recipe.run(('git','apply',patch),candidate.parent)
notice=I/'exact-private-notice'/'exact-private-notice.patch'
recipe.run(('git','apply','--check',notice),candidate.parent)
recipe.run(('git','apply',notice),candidate.parent)
controls=candidate/'Controls.java'
controls.write_text(recipe.replace_one(controls.read_text(),
    'final LivePanel livePanel=new LivePanel(this);','final LivePanel livePanel=new LivePanel(this,true);'))
controls.write_text(recipe.replace_one(controls.read_text(),
    'final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true);',
    'final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true,true);'))
changed=recipe.source_inputs(candidate)
different={p for p,d in changed['paths'].items() if frozen['paths'].get(p)!=d}
recipe.require(different=={'Controls.java','LivePanel.java','ExactComposerHandoff.java','LiveAgent.java','Companion.java','ExactPrivateNotice.java'} and
    set(frozen['paths']).issubset(changed['paths']),'unexpected source changes')
recipe.require((baseline/'AndroidManifest.xml').read_bytes()==(candidate/'AndroidManifest.xml').read_bytes() and
    (baseline/'ModelLink.java').read_bytes()==(candidate/'ModelLink.java').read_bytes(),'manifest or transport changed')
reference=changed
recipe.require(reference['sha256']=='fd31f298e1781ff2aaf772a8d734a31fd1585546a3855f929f88819b7b3f2498','unexpected full notice reference source')
budget=I/'exact-command-only'/'exact-command-only.patch'
# The frozen full study has stronger fixture-scope entry checks
# than the generic host-only overlay. Adapt ONLY context lines in
# this temporary patch; never replace the actual stronger guard.
scoped=budget.read_text()
contexts=(
    ('     boolean exactReadsEnabled(){return experimentalExactRead;}',
     '     boolean exactReadsEnabled(){return experimentalExactRead&&experimentScope instanceof StudyScope&&((StudyScope)experimentScope).exactTarget();}'),
    ('         if(!experimentalExactRead||active()||calm||!c.direct()||!c.stopReady()||',
     '         if(!exactReadsEnabled()||active()||calm||!c.direct()||!c.stopReady()||'),
    ('         if(localExactOnly&&(!experimentalExactRead||watch||vision||read||demo||local!=null||context!=null||',
     '         if(localExactOnly&&(!exactReadsEnabled()||watch||vision||read||demo||local!=null||context!=null||'),
)
for before,after in contexts:scoped=recipe.replace_one(scoped,before,after)
adapted=temp/'scoped-exact-command.patch';adapted.write_text(scoped)
recipe.run(('git','apply','--check',adapted),candidate.parent)
recipe.run(('git','apply',adapted),candidate.parent)
live=(candidate/'LiveAgent.java').read_text()
recipe.require(all(after[1:] in live for _,after in contexts) and
    'return exactReadsEnabled()&&ExactViewportRead.parse(goal)!=null&&' in live and
    'if(!exactReadsEnabled()||!c.stopReady()||!c.direct()||!run.goal.equals(goal)||' in live and
    'active()&&exactReadsEnabled()&&routeScope()' in live,'full StudyScope check no longer intact')
controls.write_text(recipe.replace_one(controls.read_text(),
    'final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true,true);','final LiveAgent live=new LiveAgent(this,true,true,new StudyScope(this),true,true,true);'))
updated=recipe.source_inputs(candidate)
different={p for p,d in updated['paths'].items() if reference['paths'].get(p)!=d}
recipe.require(different=={'Controls.java','LivePanel.java','LiveAgent.java','Live.java','ExactViewportRead.java'} and set(reference['paths']).issubset(updated['paths']),'unexpected exact command source changes')
command=updated
recipe.require(command['sha256']=='a49078edceb8146455ec032f931e1c55d729f44a5a013d5a02e2af66f87369a8','unexpected immutable-command comparator')
wait_patch=I/'composer-wait-budget'/'composer-wait-budget.patch'
recipe.run(('git','apply','--check',wait_patch),candidate.parent)
recipe.run(('git','apply',wait_patch),candidate.parent)
controls.write_text(recipe.replace_one(controls.read_text(),
    'final LivePanel livePanel=new LivePanel(this,true);','final LivePanel livePanel=new LivePanel(this,true,true);'))
updated=recipe.source_inputs(candidate)
different={p for p,d in updated['paths'].items() if command['paths'].get(p)!=d}
recipe.require(different=={'Controls.java','LivePanel.java','ComposerWaitBudget.java'} and set(command['paths']).issubset(updated['paths']),'unexpected command+WAIT source changes')
recipe.require((baseline/'AndroidManifest.xml').read_bytes()==(candidate/'AndroidManifest.xml').read_bytes() and
    (baseline/'ModelLink.java').read_bytes()==(candidate/'ModelLink.java').read_bytes(),'manifest or transport changed')
digest(read,'d6e340402a8d8bb6c2a7e6bd72d37f571743a5c4fb252eced2a5889d91f6ea0d')
for part in ('literal-destination','literal-entry','literal-named-review','literal-named-recovery','literal-prefix-integrated','literal-prefix-cleanup','literal-prefix-unicode','literal-prefix-reobserve','literal-prefix-preflight-recheck','literal-prefix-closed-review','literal-prefix-load-wait'):
    apply_layer(nav,I/part/(part+'.patch'))
for source,target in [('ci/full-literal-prefix/LiteralPrefixStudyScope.java','LiteralPrefixStudyScope.java'),('ci/full-literal-entry/LiteralStudyScope.java','LiteralStudyScope.java'),('study-build/StudyInstallIdentity.java','StudyInstallIdentity.java')]:
    shutil.copyfile(I/source,nav/target)
src=nav
def edit(name,changes):
    f=src/name;s=f.read_text()
    for before,after in changes:s=recipe.replace_one(s,before,after)
    f.write_text(s)
edit('Controls.java',[('final LiveAgent live=new LiveAgent(this);','final LiveAgent live=new LiveAgent(this,true,true,true,new LiteralPrefixStudyScope(this),true,true);')])
edit('LiveAgent.java',[
    ('private final boolean experimentalLiteralDestination,experimentalLiteralNamedReview,experimentalLiteralRecovery;','private final boolean experimentalLiteralDestination,experimentalLiteralNamedReview,experimentalLiteralRecovery;\n    private final LiteralStudyScope literalStudyScope;'),
    ('this.experimentalLiteralDestination=experimentalLiteralDestination;','this.experimentalLiteralDestination=experimentalLiteralDestination;literalStudyScope=prefixIdentity instanceof LiteralPrefixStudyScope?((LiteralPrefixStudyScope)prefixIdentity).scope:new LiteralStudyScope(service);'),
    ('boolean literalEnabled(){return experimentalLiteralDestination;}','boolean literalEnabled(){return experimentalLiteralDestination&&literalStudyScope.exactTarget();}'),
    ('if(experimentalLiteralDestination&&context==null&&apps.length==1&&!vision&&!read&&DirectAccess.ordinary(apps[0]))',
     'if(literalEnabled()&&context==null&&apps.length==1&&!vision&&!read&&DirectAccess.ordinary(apps[0])&&"nl.routeproef.atlas".equals(apps[0].pkg))'),
    ('if(!experimentalLiteralDestination||active()||read||!c.direct()||!c.stopReady()||c.mode!=VERIFY||approved.length!=1||',
     'if(!literalEnabled()||active()||read||!c.direct()||!c.stopReady()||c.mode!=VERIFY||approved.length!=1||!"nl.routeproef.atlas".equals(approved[0].pkg)||'),
    ('return literalDestination!=null&&(scope()||literalDirect&&routeScope())',
     'return literalDestination!=null&&literalEnabled()&&(scope()||literalDirect&&routeScope())'),
])
edit('Companion.java',[('LiteralDestination.namedApp(s)!=null){','"Routeproef Atlas".equals(LiteralDestination.namedApp(s))){')])
edit('LivePanel.java',[
    ('LiteralDestination.namedApp(text)==null){c.cancel','!"Routeproef Atlas".equals(LiteralDestination.namedApp(text))){c.cancel'),
    ('if(app==null){c.cancel("De expliciet genoemde app is niet uniek beschikbaar. Gestopt.");return;}',
     'if(app==null||!"nl.routeproef.atlas".equals(app.pkg)||!c.live.literalEnabled()){c.cancel("De expliciet genoemde app is niet uniek beschikbaar. Gestopt.");return;}'),
    ('return !literalEntry||selected.size()==1&&!vision','return !literalEntry||c.live.literalEnabled()&&selected.size()==1&&"nl.routeproef.atlas".equals(selected.get(0).pkg)&&!vision'),
])
digest(nav,'c10a0d6f33a9ec04b8920cced4655219511ef95f7b1cb9d2fc9b1a6189a1a38e')
# Three-way conflict audit. Do not treat merged source as compiled or deployable.
maps={v:recipe.source_inputs(p)['paths'] for v,p in [('base',base),('read',read),('nav',nav)]}
names=set().union(*(m.keys() for m in maps.values()))
summary=[]
for name in sorted(names):
    a,b,c=(maps[v].get(name) for v in ('base','read','nav'))
    if a==b==c:continue
    dest=merge/name
    if b==c:shutil.copyfile(read/name,dest);kind='identical'
    elif a==b:shutil.copyfile(nav/name,dest);kind='nav'
    elif a==c:shutil.copyfile(read/name,dest);kind='read'
    else:
        assert all((a,b,c)),name
        result=subprocess.run(['git','merge-file','-p','-L','NAV','-L','BASE','-L','READ',str(nav/name),str(base/name),str(read/name)],capture_output=True,check=False)
        assert 0<=result.returncode<=127,(name,result.stderr)
        dest.write_bytes(result.stdout)
        kind='overlap'
    summary.append(dict(file=name,kind=kind,conflicts=dest.read_bytes().count(b'<<<<<<< NAV') if kind=='overlap' else 0))
print(json.dumps(summary,indent=2))
(HERE/'audit.json').write_text(json.dumps(dict(manifests={k:recipe.source_inputs(p)['sha256'] for k,p in [('base',base),('read',read),('nav',nav)]},files=summary),indent=2)+'\n')
