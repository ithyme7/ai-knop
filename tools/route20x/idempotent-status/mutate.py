#!/usr/bin/env python3
"""Skip only redundant exact literal plain-text overlay writes."""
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
'Controls.java':[
 (''' void liveStatus(String label){
  if(ModelLink.testActive())label="LOG · "+label;
  if(ribbon!=null){ribbon.setText(label);ribbon.setContentDescription(label+". Houd vast om de balk te verplaatsen.");}
 }''',''' void liveStatus(String label){liveStatus(label,false);}
 void liveStatus(String label,boolean exactLiteral){
  if(ModelLink.testActive())label="LOG · "+label;
  if(ribbon!=null){
   String description=label+". Houd vast om de balk te verplaatsen.";
   if(!exactLiteral||StatusWrite.needed(true,ribbon.getText(),label))ribbon.setText(label);
   if(!exactLiteral||StatusWrite.needed(true,ribbon.getContentDescription(),description))ribbon.setContentDescription(description);
  }
 }''')],
'LiveAgent.java':[
 ('''        summary=progress+msg;c.second.setText(phase);
        c.liveStatus((run.vision?"BEELD":"LIVE")+"  ·  "+summary);''','''        summary=progress+msg;
        // Preserve each actual content/description change, using current view state.
        // No text is retained in a deduplication cache.
        boolean exactLiteral=literalDirect&&literalDestination!=null;
        if(!exactLiteral||StatusWrite.needed(true,c.second.getText(),phase))c.second.setText(phase);
        c.liveStatus((run.vision?"BEELD":"LIVE")+"  ·  "+summary,exactLiteral);''')]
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
    target=src/'StatusWrite.java'
    if target.exists():raise ValueError('unexpected status source')
    for name,s in replacements.items():(src/name).write_text(s)
    target.write_bytes((HERE/target.name).read_bytes())
    return digest(src)
if __name__=='__main__':print(mutate(Path(sys.argv[1])))
