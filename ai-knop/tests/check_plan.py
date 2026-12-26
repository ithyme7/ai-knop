"""One real model call only when requested. Default uses a private fixture."""
from pathlib import Path
import tempfile,sys,os,json,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m
q='Ik wil op YouTube de zoekresultaten voor origami bekijken.'
req={'vraag':q,'knoppen':[]}
def result(**values):
    a=dict(answer='Zoek naar origami.',action='search',app='YouTube',value='origami')
    a.update(values)
    return m.plan_answer(json.dumps(a),req)
if '--live-test' in sys.argv:
    t=time.monotonic();a=m.ask(req,plan=True)
    assert a['action']=='search' and a['value'].lower()=='origami' and a['app'].lower()=='youtube'
    print('Codex • natuurlijk doel naar gecontroleerd zoekplan in %.1f s'%(time.monotonic()-t))
    sys.exit(0)
assert result()['app']=='YouTube'
for values in (dict(action='shell'),dict(action='pay'),dict(action='tap'),dict(app='You'),dict(value='origa'),
                dict(app='Chrome'),dict(value='internet'),dict(value=''),dict(value='a\nb'),dict(value='--'),dict(app=None),
                dict(action='navigate',value='foo@bar.com')):
    try:result(**values)
    except m.LinkError:pass
    else:raise AssertionError(values)
with tempfile.TemporaryFile() as f,patch.object(m,'ask',return_value=result()) as ask,patch.object(m.phone,'select') as select:
    session=m.Session(f.fileno(),'c1'*16);session.connected=True
    def send(**extra):
        obj=dict(v=1,key=session.key,seq=session.last+1,kind='plan',question=q,labels=[],images=[],follow=False)
        obj.update(extra);m.write_frame(session.fd,0,obj);session.process(session.incoming())
        return m.read_frame(session.fd,m.REPLY)
    plan=send()
    assert plan['kind']=='answer' and plan['app']=='YouTube' and plan['value']=='origami'
    assert session.pending is None and session.previous is None
    assert ask.call_args.args[0]==req and ask.call_args.kwargs==dict(plan=True)
    select.assert_not_called()
    for arg in (dict(labels=['Help']),dict(images=[55]),dict(follow=True)):
        assert send(**arg)['kind']=='error'
    assert ask.call_count==1
    assert send(kind='stop')['kind']=='ready'
    select.assert_not_called()
print('Codex-plan • privé vraag, app en zoekterm uit eigen tekst, geen uitvoering, bijlagen en foute acties geweigerd')
