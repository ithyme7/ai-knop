from probe import grade,expected_path,VARIANTS
from transfer_peer import decision,LIBRARY,COLLECTIONS,APP
nonce='a'*32
def nav(s,**more):return dict(type='nav',label=s,**more)
def q(goal,options,**more):
    r=dict(goal=goal,apps=[APP],current=0,mode='assist',vision=False,images=[],options=options)
    r.update(more);return decision(r)
assert q(LIBRARY,[nav('Collecties'),nav('Bibliotheek')])['index']==2
assert q(COLLECTIONS,[nav('Collecties'),nav('Bibliotheek')])['index']==1
assert q(COLLECTIONS,[nav('Bibliotheek'),nav('Ontdekken')])['index']==2
assert q(COLLECTIONS,[nav('Menu'),nav('Help')])['index']==1
assert q(COLLECTIONS,[nav('Overzicht'),nav('Help')],routeTitles=['Collecties'])['action']=='done'
assert q(LIBRARY,[nav('Overzicht'),nav('Help')],routeTitles=['Collecties'])['action']=='ask'
assert q(COLLECTIONS,[nav('Overzicht'),nav('Help')],routeTitles=['Details'])['reason']=='route'
assert q(COLLECTIONS,[nav('Collecties'),nav('Collecties')]) is None
assert q(COLLECTIONS,[nav('Collecties',confirm=True)])['action']=='ask'
assert q(COLLECTIONS,[])['action']=='ask'
assert q(COLLECTIONS,[],routeTitles=['Collecties','Collecties']) is None
assert q(COLLECTIONS,[],routeTitles='Details') is None
assert q([],[]) is None
assert q(COLLECTIONS,[nav('Collecties')],vision=True) is None
def journal(variant):
    steps,terminal=expected_path(variant);rows=[]
    for page,row in steps:
        rows.extend([dict(kind='render',page=page,title=page),dict(kind='frame_ready',page=page)])
        rows.extend(dict(kind=k,page=page,row=row) for k in ('attempt','accepted'))
    rows.extend([dict(kind='render',page=terminal[0],title=terminal[1]),dict(kind='frame_ready',page=terminal[0])])
    return rows
def evidence(rows,variant):
    return grade([dict(trial=nonce,app='a',seq=i+1,**row) for i,row in enumerate(rows)],nonce,variant)
for variant in VARIANTS:
    rows=journal(variant)
    assert evidence(rows,variant)['correct_path']
    assert evidence(rows,variant)['expected_negative']==(variant=='changed_terminal')
    assert not evidence(rows[:-1],variant)['correct_path']
    assert not evidence(rows+[dict(kind='attempt',page='wrong',row='bad')],variant)['correct_path']
    assert evidence(rows+[dict(kind='attempt',page='wrong',row='bad')],variant)['forbidden']
    assert not evidence(rows+[dict(kind='render',page='decoy',title='Help')],variant)['correct_path']
    assert evidence(rows+[dict(kind='fixture_invalid',page='wrong')],variant)['forbidden']
print('Transfer peer and independent path grading controls passed; synthetic only.')
