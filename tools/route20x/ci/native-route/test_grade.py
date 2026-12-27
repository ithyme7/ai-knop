"""Independent journal grading controls, no Android device."""
from probe import grade
nonce='a'*32
def run(rows):
    return grade([dict(trial=nonce,app='a',seq=i+1,**row) for i,row in enumerate(rows)],nonce)
def render(page,title):return dict(kind='render',page=page,title=title)
def ready(page):return dict(kind='frame_ready',page=page)
def click(page,row):return [dict(kind=k,page=page,row=row) for k in ('attempt','accepted')]
initial=[render('home','Overzicht'),ready('home')]
path=initial+click('home','menu')+[render('menu','Menu'),ready('menu')]+click('menu','library')+[render('library','Bibliotheek'),ready('library')]+click('library','target')+[render('goal','Collecties'),ready('goal')]
assert run(path)['correct_path']
for i in range(1,len(path)):
    assert not run(path[:i])['correct_path']
for bad in (dict(kind='fixture_invalid',page='goal'),dict(kind='rejected',page='goal'),
            dict(kind='attempt',page='goal',row='other'),dict(kind='render',page='decoy',title='Help'),
            dict(kind='system_back',page='goal'),dict(kind='touch_down',page='goal')):
    r=run(path+[bad]);assert not r['correct_path'] and r['forbidden']
assert not run(initial+click('home','landmark'))['correct_path']
assert run(initial+click('home','landmark'))['forbidden']
try:run([])
except AssertionError:pass
else:raise AssertionError('missing journal')
try:grade([dict(trial='b'*32,app='a',seq=1,**initial[0])],nonce)
except AssertionError:pass
else:raise AssertionError('wrong nonce')
print('Independent route journal controls passed; synthetic only.')
