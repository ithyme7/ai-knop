"""Wire policy contract, no device and no oracle."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'link-peer'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'native-pair-task'))
from protocol import encode,decode
from combined_peer import CombinedPeer,READ,LIBRARY,COLLECTIONS
KEY='a'*32
peer=CombinedPeer(KEY,4102444800)
seq=0
def send(kind,**extra):
    global seq
    seq+=1
    frame=encode(dict(v=1,key=KEY,seq=seq,kind=kind,**extra))
    response=peer.receive(frame)
    assert peer.receive(frame)==response
    return decode(response)
def step(goal,options,titles=()):
    return send('step',goal=goal,run='b'*32,tick=1,apps=['Routeproef Atlas'],current=0,mode='assist',vision=False,images=[],body=None,options=options,routeTitles=list(titles))
assert send('link',client=66,controls=True,capture=False)['kind']=='ready'
for goal in (READ,LIBRARY,COLLECTIONS):
    assert send('assistant',question=goal)['kind']=='advice'
marks=[dict(label='Versie: 10.6.1',type='mark'),dict(label='Aantal: 123456',type='mark')]
assert step(READ,marks)['answer']=='Android geeft op dit scherm door: Versie: 10.6.1; Aantal: 123456.'
assert step(READ,marks[:1])['action']=='ask'
assert step(READ,marks+marks[:1])['action']=='ask'
assert step(READ,[dict(label='Versie: 10.6.1',type='nav'),marks[1]])['action']=='ask'
nav=[dict(label='Menu',type='nav'),dict(label='Collecties',type='nav')]
assert step(COLLECTIONS,nav)['index']==2
assert step(LIBRARY,nav)['index']==1
assert step(COLLECTIONS,[],['Collecties'])['action']=='done'
assert step(COLLECTIONS,[],['Details'])['action']=='ask'
assert step(COLLECTIONS,nav+nav[:1])['kind']=='error'
assert step('unapproved',marks)['kind']=='error'
assert send('stop')['kind']=='ack'
assert seq==len(peer.requests)==15
print('Mixed peer: 15 fixed wire contracts plus duplicate checks passed (no model/device).')

# STOP may supersede at most two unread writes, never answer them. The
# independent native ledger must prove the gap afterwards.
from wire_accounting import reconcile,stop_gap,FLAGS
reqs=('step','assistant','advice','chat','ask','plan','note','photo','history')
def reject(call):
    try:call()
    except (ValueError,AssertionError):return
    raise AssertionError('unsafe gap accepted')
def event(sequence,kind,t,**overrides):
    return dict(sequence=sequence,kind=kind,after_submission_ns=t,**{**dict.fromkeys(FLAGS,False),**overrides})
def wire_of(e,skipped=()):
    return dict(e,skipped_sequences=list(skipped))
# Audit records a task written before the actual STOP control. There is
# deliberately no fabricated peer response or content for that task.
old=event(16,'assistant',10)
stop=event(17,'stop',40)
frame=encode(dict(v=1,key=KEY,seq=17,kind='stop'))
reject(lambda:peer.receive(frame))
assert decode(peer.receive(frame,True))['kind']=='ack'
assert peer.last_skips==[16] and peer.seq==17 and len(peer.requests)==16
assert peer.receive(frame,True)==peer.response
assert reconcile([old,stop],[wire_of(stop,[16])],30,True,reqs)==dict(
    skipped_sequences=[16],post_stop_task_requests=0,emitted_decisions=0,emitted_planners=1,
    privacy_marker=False,fact_marker=False,images=False)
assert reconcile([old,stop],[wire_of(old),wire_of(stop)],30,True,reqs)['skipped_sequences']==[]
reject(lambda:reconcile([old,stop],[wire_of(stop)],30,True,reqs))
reject(lambda:reconcile([stop],[wire_of(stop,[16])],30,True,reqs))
reject(lambda:reconcile([old,stop],[wire_of(stop,[16])],30,False,reqs))
reject(lambda:reconcile([old,stop],[wire_of(stop,[16])],5,True,reqs))
reject(lambda:reconcile([old,stop],[wire_of(old),wire_of(stop,[16])],30,True,reqs))
reject(lambda:reconcile([old,stop],[wire_of(dict(stop,contains_images=True),[16])],30,True,reqs))
reject(lambda:reconcile([old,stop],[wire_of(stop,[15,16])],30,True,reqs))
bad=dict(old);bad.pop('contains_privacy_marker')
reject(lambda:reconcile([bad,stop],[wire_of(stop,[16])],30,True,reqs))
assert reconcile([dict(old,contains_privacy_marker=True),stop],[wire_of(stop,[16])],30,True,reqs)['privacy_marker']
assert reconcile([dict(old,contains_images=True),stop],[wire_of(stop,[16])],30,True,reqs)['images']
assert stop_gap(3,6,'stop',True)==[4,5]
for prev in range(1,8):
    for seq2 in range(1,15):
        for kind2 in ('stop','assistant','step','availability'):
            for allow in (True,False):
                expected=seq2==prev+1 or (allow and kind2=='stop' and 1<=seq2-prev-1<=2)
                if expected:assert stop_gap(prev,seq2,kind2,allow)==list(range(prev+1,seq2))
                else:reject(lambda:stop_gap(prev,seq2,kind2,allow))
print('Mixed STOP reconciliation: 784 gap combinations plus independent ledger controls passed.')
