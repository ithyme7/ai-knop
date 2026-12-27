"""Test the proposal protocol without an Android launcher or private app inventory."""
from pathlib import Path
import tempfile,sys,json,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
import model_link as m,goal_advice as a
goal='Ik wil met de trein van Amsterdam naar Utrecht. Zoek de reis op en laat de opties zien.'
valid=dict(voorstel='Vergelijk de reistijden.',apps=['Maps'],beeld=True)
for properties in [dict(apps=['app.test']),dict(apps=['Maps','maps']),dict(apps=['A','B','C','D']),
        dict(apps=['http://test']),dict(beeld=1),dict(voorstel=''),dict(action='start'),dict(apps=['C\nT'])]:
    try:a.checked(json.dumps(dict(valid,**properties)))
    except a.LiveError:pass
    else:raise AssertionError(properties)
assert a.checked(json.dumps(dict(valid,apps=[])))['vision']==False
with tempfile.NamedTemporaryFile() as temp:
    s=m.Session(temp.fileno(),'c'*32)
    def send(kind,**payload):
        seq=s.last+1
        m.write_frame(s.fd,0,dict(kind=kind,seq=seq,key=s.key,v=1,**payload))
        s.process(s.incoming())
        frame=m.read_frame(s.fd,m.REPLY)
        assert frame['seq']==seq
        return frame
    with patch.object(a.Advisor,'structured',return_value=json.dumps(valid)) as fake:
        assert send('link',client=14)['kind']=='ready'
        assert send('advice',goal=goal)['kind']=='error'
        assert send('link',client=15)['advice']==1
        for extra in [dict(images=[]),dict(apps=['private']),dict(prior='private'),dict(goal='a\nb')]:
            assert send('advice',**dict({'goal':goal},**extra))['kind']=='error'
        fake.assert_not_called()
        s.previous={'vraag':'private'}
        response=send('advice',goal=goal)
        assert s.previous is None and not s.pending
        assert response['kind']=='advice' and response['apps']==['Maps'] and response['vision']
        assert fake.call_args.args[:2]==({'doel':goal},[])
        assert send('stop')['kind']=='ready'
    def interrupt(*args):
        m.write_frame(s.fd,0,dict(kind='stop',seq=s.last+1,key=s.key,v=1))
        assert args[2]()
        return json.dumps(valid)
    with patch.object(a.Advisor,'structured',side_effect=interrupt):
        assert send('advice',goal=goal)['kind']=='busy'
        s.process(s.incoming())
        assert m.read_frame(s.fd,m.REPLY)['kind']=='ready'
    with patch.object(a.PublicQueries,'structured',return_value='{"termen":["routes langs de kust"]}') as planner:
        assert send('advice',goal=goal,publicQueries=True)['kind']=='error'
        assert send('link',client=71)['kind']=='ready'
        for extra in [dict(images=[]),dict(publicQueries=1),dict(prior='secret'),dict(apps=['A'])]:
            assert send('advice',**dict(dict(goal=goal,publicQueries=True),**extra))['kind']=='error'
        planner.assert_not_called()
        s.previous={'vraag':'private'}
        assert send('advice',goal=goal,publicQueries=True)['publicQueries']==['routes langs de kust']
        assert s.previous is None and planner.call_args.args[:2]==({'doel':goal},[])
        for bad in [['abc.com'],[''],['a b','a b'],['x@y.test'],['wachtwoord geheim'],['een',0],['abc']*4]:
            planner.return_value=json.dumps(dict(termen=bad))
            assert send('advice',goal=goal,publicQueries=True)['publicQueries']==[]
    with patch.object(a.PublicQueries,'structured',side_effect=interrupt):
        assert send('advice',goal=goal,publicQueries=True)['kind']=='busy'
        s.process(s.incoming())
        assert m.read_frame(s.fd,m.REPLY)['kind']=='ready'
    if '--real' in sys.argv:
        start=time.monotonic()
        out=send('advice',goal=goal)
        print(out['kind'],out.get('apps'),out.get('vision'),out.get('answer'),round(time.monotonic()-start,2),'s')
        assert out['kind']=='advice' and out['apps']
print('OK goal-only planning, no app inventory, STOP, client compatibility')
