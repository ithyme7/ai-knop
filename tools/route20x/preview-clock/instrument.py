#!/usr/bin/env python3
"""Pin and instrument only the exact accepted alternate-route emulator source."""
import hashlib,json,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REFERENCE='5d110daf63b486a7081fcc2c2342e64e7b7d25afa6b0ccd6d944df0a23bd2091'
def digest(src):
    inputs=sorted(list(src.glob('*.java'))+[src/'AndroidManifest.xml']+[p for p in (src/'res').rglob('*') if p.is_file()])
    if not inputs or not all(p.is_file() and not p.is_symlink() for p in inputs):raise ValueError('not exact source')
    paths={str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    return hashlib.sha256(json.dumps(paths,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
PREVIEWS=(
 ('start','calm?340:60'),
 ('prefix_preflight','15'),
 ('named_dispatch','18'),
 ('review_presentation','calm?720:350'),
 ('approved_dispatch','calm?470:135'),
 ('action_dispatch','preview'),
 ('point_display','3200'),
 ('fresh_preflight','200'),
 ('relocation','redraws==0?22:47'),
 ('result_preview','remaining'))
GROUPS={
'Companion.java':[
 ('    void submit(String value){','    void submit(String value){\n        PreviewClockDiag.mark("submit_enter");'),
 ('            c.draft=s;c.typed=true;c.livePanel.requestLiteral(s);return;','            PreviewClockDiag.mark("literal_selected");\n            c.draft=s;c.typed=true;c.livePanel.requestLiteral(s);return;'),
 ('    void liveResult(String goal,String message,boolean ok,int count,int turns,int milliseconds,boolean audio,boolean demo,String basis,boolean inference){','    void liveResult(String goal,String message,boolean ok,int count,int turns,int milliseconds,boolean audio,boolean demo,String basis,boolean inference){\n        PreviewClockDiag.mark("result_card_begin");'),
 ('        resultVisible=true;\n        if(!demo&&c.direct()){','        resultVisible=true;PreviewClockDiag.mark("result_card_ready");\n        if(!demo&&c.direct()){')],
'LivePanel.java':[
 ('        c.preparing("Apps controleren…");\n        lookup=PhoneApps.available(c,null,items->{\n            if(turn!=generation||!c.gate.current(epoch)||!literalEntry||c.mode!=VERIFY||!c.stopReady())return;','        c.preparing("Apps controleren…");\n        PreviewClockDiag.mark("catalog_begin");\n        lookup=PhoneApps.available(c,null,items->{\n            if(turn!=generation||!c.gate.current(epoch)||!literalEntry||c.mode!=VERIFY||!c.stopReady())return;\n            PreviewClockDiag.mark("catalog_ready");'),
 ('        else if(direct&&explicitLiteral)c.live.startLiteralApproved(text,approved,audio);','        else if(direct&&explicitLiteral){PreviewClockDiag.mark("literal_begin");c.live.startLiteralApproved(text,approved,audio);}')],
'Controls.java':[
 ('  final long ticket=gate.epoch();\n  preparing(label);','  final long ticket=gate.epoch();\n  PreviewClockDiag.mark("arm_begin");\n  preparing(label);'),
 ('   execute.run();\n  },allApps()&&!label.startsWith("Beeld · ")?160:320);','   PreviewClockDiag.mark("arm_ready");\n   execute.run();\n  },allApps()&&!label.startsWith("Beeld · ")?160:320);')],
'LiveAgent.java':[
 ('        if(timing==null)return;\n        timing.enter(state,now());','        if(timing==null)return;\n        if(state!=PREVIEW)PreviewClockDiag.mark("nonpreview");\n        timing.enter(state,now());'),
 ('        started=now();timing=new RunTiming(started);','        started=now();PreviewClockDiag.mark("run_start");timing=new RunTiming(started);'),
 ('    private void delay(int state,long milliseconds,Runnable work){','    private void previewDelay(String reason,long milliseconds,Runnable work){\n        PreviewClockDiag.mark(reason);delay(PREVIEW,milliseconds,work);\n    }\n    private void delay(int state,long milliseconds,Runnable work){'),
 ('        long end=now();long[] times=timing.values(end);','        long end=now();PreviewClockDiag.mark("run_stop");long[] times=timing.values(end);')]
}
def instrument(src):
    if digest(src)!=REFERENCE:raise ValueError('unexpected preinstrumentation source')
    groups={k:list(v) for k,v in GROUPS.items()}
    for reason,expr in PREVIEWS:groups['LiveAgent.java'].append(('delay(PREVIEW,'+expr+',','previewDelay("preview_'+reason+'",'+expr+','))
    before={p.name:p.read_bytes() for p in src.glob('*.java')}
    replacements={}
    for name,pairs in groups.items():
        s=before[name].decode()
        for old,new in pairs:
            if s.count(old)!=1:raise ValueError('anchor mismatch: '+name+' '+old[:60])
            s=s.replace(old,new)
        replacements[name]=s
    if replacements['LiveAgent.java'].count('delay(PREVIEW,')!=1:raise ValueError('unclassified preview call')
    target=src/'PreviewClockDiag.java'
    if target.exists():raise ValueError('unexpected diagnostic source')
    for name,s in replacements.items():(src/name).write_text(s)
    target.write_bytes((HERE/target.name).read_bytes())
    return digest(src)
if __name__=='__main__':
    print(instrument(Path(sys.argv[1])))
