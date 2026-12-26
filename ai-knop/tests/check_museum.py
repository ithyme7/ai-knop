"""Android phrase -> private slot -> open museum -> validated JPEG. No app, screen or gesture."""
from pathlib import Path
import tempfile,sys,os,time,subprocess as sp
from unittest.mock import patch
src=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(src.parent/'.local/share/ai'))
import model_link as m,public_photo as photos
def topic(s):
    return sp.check_output(['java','-cp','classes:tests','nl.lokaal.aiknop.TestPicture',s],cwd=src,text=True)
ref='1958.31'
fixture=dict(share_license_status='CC0',type='Painting',title='Title',accession_number=ref,creation_date='1890',
    creators=[dict(name='Vincent van Gogh',role='artist')],images={'web':{'url':'https://openaccess-cdn.clevelandart.org/1958.31/1958.31_web.jpg'}})
bad=[dict(fixture,creators=[dict(name='Other',role='artist')]),dict(fixture,share_license_status='Copyright'),
     dict(fixture,images={'web':dict(url='https://invalid.example/1.jpg')}),dict(fixture,accession_number='1958.31/../x'),
     dict(fixture,type='Drawing'),dict(fixture,creators=[dict(name='Vincent van Gogh',role='artist',qualifier='after')])]
with patch.object(photos,'museum_fetch',return_value={'data':bad+[fixture]}):
    assert len(photos.museum('schilderij','van Gogh'))==1
    assert not photos.museum('schilderij','Claude Monet')
with patch.object(photos,'museum_fetch') as fetch:
    try:photos.find('schilderij van Vincent van Gogh',lambda:True)
    except m.live_brain.Interrupted:pass
    else:raise AssertionError('STOP')
    assert fetch.call_count==0
print('OK CC0, object type, creator, strict museum URL, cancellation',flush=True)
if '--real' not in sys.argv:sys.exit(0)
with tempfile.TemporaryFile() as f:
    s=m.Session(f.fileno(),'c'*32)
    seq=0
    def request(kind,**kwargs):
        global seq
        seq+=1
        op=dict(kind=kind,seq=seq,key=s.key,v=1,**kwargs)
        m.write_frame(s.fd,0,op)
        s.process(op)
        frame=m.read_frame(s.fd,m.REPLY)
        assert frame['kind']!='error',frame.get('answer')
        return frame
    assert request('link',client=20)['kind']=='ready'
    skip=[];thread='1'*32
    for goal in ['zoek een schilderij op van vincent van gogh','zoek een schilderij op van vincent van gogh','toon een schilderij van Claude Monet']:
        subject=topic(goal);t=time.monotonic()
        r=request('photo',topic=subject,thread=thread,skip=skip)
        assert r['kind']=='photo' and r['ref'] not in skip
        img=os.pread(s.fd,r['length'],m.PHOTO)
        assert len(img)==r['length'] and photos.jpeg(img)
        assert photos.artist_match(r['creator'],subject.split(' van ',1)[1])
        if '--preview' in sys.argv and not skip:(src/'test-60-museum.jpg').write_bytes(img)
        print(subject,r['answer'],r['ref'],len(img),round(time.monotonic()-t,2),'s',flush=True)
        skip.append(r['ref'])
        assert s.previous['inline']==thread and s.previous['turns'][0]['antwoord']==r['answer']
        if '--follow' in sys.argv and len(skip)==1:
            answer=request('chat',thread=thread,question='Wat is de titel van dit schilderij? Geef alleen de titel.')
            assert r['title'].casefold() in answer['answer'].casefold()
            print('Text follow-up refers to the displayed title',answer['answer'],flush=True)
    assert request('stop')['kind']=='ready' and s.previous is None
