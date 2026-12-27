"""Instrument temporary clients only. Record categorical phase timestamps.
No payloads, real apps, permission changes, delay changes or task shortcuts.
All original conditions and calls still execute in their original order.
"""
from pathlib import Path
import sys

def instrument(path, pairs):
    p=path
    s=p.read_text()
    for before,after in pairs:
        assert s.count(before)==1, (p.name,before)
        s=s.replace(before,after)
    p.write_text(s)

def note(kind,a='0',b='0',c='0'):
    return f'TaskWireAudit.note("{kind}",{a},{b},{c});'

def before(anchor,name,indent='        ',a='0'):
    return (anchor,indent+note(name,a)+'\n'+anchor)
def after(anchor,name,indent='        ',a='0'):
    return (anchor,anchor+'\n'+indent+note(name,a))

def main(src):
    instrument(src/'Controls.java',[
        after(' void read(){','submit_read','  '),
        after(' void layout(int next){','layout_enter','  ','next'),
        ('  dock.apply(true);dock.changed();\n }\n // This entry point has no caller-supplied steps.',
         '  dock.apply(true);dock.changed();\n  '+note('layout_exit','next')+'\n }\n // This entry point has no caller-supplied steps.'),
        after(' boolean startWindow(){','pinned_root_enter','  '),
        ('  return id>=0&&window(true,null,true)!=null&&targetId==id&&pkg.equals(targetPackage);',
         '  boolean current=id>=0&&window(true,null,true)!=null&&targetId==id&&pkg.equals(targetPackage);\n'
         '  '+note('pinned_root_exit','current?1:0')+'\n  return current;'),
        after(' void armDirect(String label,Runnable execute){','grace_enter','  '),
        after('  preparing(label);','grace_scheduled','  '),
        ('  actions.postDelayed(()->{\n   if(!gate.current(ticket)||closing||mode!=VERIFY)return;',
         '  actions.postDelayed(()->{\n   '+note('grace_fired')+'\n   if(!gate.current(ticket)||closing||mode!=VERIFY)return;'),
    ])
    instrument(src/'Companion.java',[
        after('    void submit(String value){','composer_submit'),
        after('    void liveResult(String goal,String message,boolean ok,int count,int turns,int milliseconds,boolean audio,boolean demo,String basis,boolean inference){','result_enter'),
    ])
    instrument(src/'LivePanel.java',[
        after('    private boolean schedule(int turn,boolean suggested){','schedule_enter'),
        after('    private void begin(LiveFast local,boolean imageIfNeeded,boolean whole){','panel_begin'),
    ])
    instrument(src/'PhoneApps.java',[
        ('        return worker.submit(()->{\n            ArrayList<Phone.Entry> choices=new ArrayList<>();',
         '        final long ticket=TaskWireAudit.catalogTicket();\n'
         '        TaskWireAudit.catalog(ticket,"catalog_enqueued",pkg==null?0:1);\n'
         '        return worker.submit(()->{\n'
         '            TaskWireAudit.catalog(ticket,"catalog_worker_enter",pkg==null?0:1);\n'
         '            ArrayList<Phone.Entry> choices=new ArrayList<>();'),
        ('                for(Phone.Entry item:read(c,pkg)){',
         '                for(Phone.Entry item:read(c,pkg,ticket)){'),
        ('            if(!Thread.currentThread().isInterrupted())ui.post(()->cb.done(choices));',
         '            TaskWireAudit.catalog(ticket,"catalog_worker_exit",choices.size());\n'
         '            if(!Thread.currentThread().isInterrupted())ui.post(()->{\n'
         '                TaskWireAudit.catalog(ticket,"catalog_callback",choices.size());cb.done(choices);\n'
         '            });'),
        ('    private static List<Phone.Entry> read(Context c,String pkg){',
         '    private static List<Phone.Entry> read(Context c,String pkg){return read(c,pkg,0);}\n'
         '    private static List<Phone.Entry> read(Context c,String pkg,long ticket){'),
        ('        if(pkg==null&&recent!=null&&SystemClock.elapsedRealtime()-queried<45000)return recent;',
         '        if(pkg==null&&recent!=null&&SystemClock.elapsedRealtime()-queried<45000){'
         'TaskWireAudit.catalog(ticket,"catalog_cache_hit",0);return recent;}'),
    ])
    instrument(src/'LiveAgent.java',[
        before('        started=now();timing=new RunTiming(started);run=new Live.Run(goal,watch,vision,started,demo?LiveLab.longTest():local==null);','agent_start'),
        before('        delay(PREVIEW,calm?340:60,()->{','agent_preview_scheduled'),
        after('        delay(PREVIEW,calm?340:60,()->{','agent_preview_fired','            '),
    ])
    print('Native phase trace installed in temporary client; no changed scheduling policy.')

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: phase_instrument.py TEMPORARY_CLIENT_SOURCE')
    src=Path(sys.argv[1])
    if not src.name=='ai-knop' or not src.parent.name.startswith('task-') or not src.parent.name.endswith('-source'):
        raise SystemExit('refusing to instrument non-disposable source')
    main(src)
