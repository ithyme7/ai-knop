#!/usr/bin/env python3
"""Exact finite second signed fixture admission; no general app expansion."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REFERENCE='5d110daf63b486a7081fcc2c2342e64e7b7d25afa6b0ccd6d944df0a23bd2091'
def digest(src):
    inputs=sorted(list(src.glob('*.java'))+[src/'AndroidManifest.xml']+[p for p in (src/'res').rglob('*') if p.is_file()])
    if not inputs or not all(p.is_file() and not p.is_symlink() for p in inputs):raise ValueError('not exact source')
    paths={str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    return hashlib.sha256(json.dumps(paths,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
EDITS={
'Companion.java':[
 ('"Routeproef Atlas".equals(LiteralDestination.namedApp(s))','LiteralFixtureNames.matches(c.targetPackage,LiteralDestination.namedApp(s))')],
'LivePanel.java':[
 ('!"Routeproef Atlas".equals(LiteralDestination.namedApp(text))','!LiteralFixtureNames.matches(c.targetPackage,LiteralDestination.namedApp(text))'),
 ('app==null||!"nl.routeproef.atlas".equals(app.pkg)||!c.live.literalEnabled()','app==null||!LiteralFixtureNames.selected(c.targetPackage,app.pkg,app.label,LiteralDestination.namedApp(goal))||!c.live.literalEnabled()'),
 ('selected.size()==1&&"nl.routeproef.atlas".equals(selected.get(0).pkg)&&!vision','selected.size()==1&&LiteralFixtureNames.selected(c.targetPackage,selected.get(0).pkg,selected.get(0).label,LiteralDestination.namedApp(goal))&&!vision')],
'LiveAgent.java':[
 ('approved.length!=1||!"nl.routeproef.atlas".equals(approved[0].pkg)||','approved.length!=1||!LiteralFixtureNames.selected(c.targetPackage,approved[0].pkg,approved[0].label,LiteralDestination.namedApp(goal))||'),
 ('DirectAccess.ordinary(apps[0])&&"nl.routeproef.atlas".equals(apps[0].pkg))','DirectAccess.ordinary(apps[0])&&LiteralFixtureNames.selected(c.targetPackage,apps[0].pkg,apps[0].label,LiteralDestination.namedApp(goal)))')],
'LiteralStudyScope.java':[
 ('Study-only scope adapter for the independently built Atlas fixture.','Study-only scope adapter for independently built Atlas and Kompas fixtures.'),
 ('int code="nl.routeproef.atlas".equals(pkg)?1:0;','int code=LiteralFixtureNames.fixture(pkg);'),
 ('return "nl.routeproef.atlas".equals(pkg)&&bound(pkg)!=null;','return LiteralFixtureNames.fixture(pkg)!=0&&bound(pkg)!=null;')],
'LiteralPrefixStudyScope.java':[
 ('Only the exact previously checked signed Atlas install on the owned','Only the exact previously checked signed fixture install on the owned'),
 ('    private final Object token=new Object();\n    LiteralPrefixStudyScope(Controls service){scope=new LiteralStudyScope(service);}\n    public Object current(){return scope.exactTarget()?token:null;}',
  '    private final Controls c;\n    private final LiteralFixtureNames.Tokens tokens=new LiteralFixtureNames.Tokens();\n    LiteralPrefixStudyScope(Controls service){c=service;scope=new LiteralStudyScope(service);}\n    public Object current(){return tokens.forFixture(c.targetPackage,scope.exactTarget());}')]
}
def mutate(src):
    if digest(src)!=REFERENCE:raise ValueError('unexpected pre-change source')
    replacements={}
    for name,pairs in EDITS.items():
        s=(src/name).read_text()
        for old,new in pairs:
            if s.count(old)!=1:raise ValueError('anchor mismatch: '+name+' '+old[:60])
            s=s.replace(old,new)
        replacements[name]=s
    target=src/'LiteralFixtureNames.java'
    if target.exists():raise ValueError('unexpected admission source')
    for name,s in replacements.items():(src/name).write_text(s)
    target.write_bytes((HERE/target.name).read_bytes())
    return digest(src)
if __name__=='__main__':print(mutate(Path(sys.argv[1])))
