"""No Android session or publication on the real device."""
from pathlib import Path
import tempfile,sys,os
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(root.parent/'.local/share/ai')]
import model_link as m,release
from unittest.mock import patch
with tempfile.TemporaryDirectory() as h:
    sandbox=Path(h)
    work=sandbox/'ai-knop'
    runtime=sandbox/'.local/share/ai'
    (work/'tests').mkdir(parents=True)
    runtime.mkdir(parents=True)
    for path in (work/'test.sh',work/'Main.java',work/'tests/sample.py',runtime/'model_link.py'):
        path.write_text('original')
    (runtime/'private.bin').write_text('private')
    (work/'local.p12').write_text('private')
    frozen=release.release_sources(work)
    assert len(frozen)==4 and all(raw==b'original' for raw in frozen.values())
    release.verify_sources(frozen,work)
    for path in frozen:
        path.write_text('modified')
        try:release.verify_sources(frozen,work)
        except SystemExit:pass
        else:raise AssertionError(path.name)
        path.write_text('original')
    with patch.object(release,'ROOT',work),patch.object(release.sp,'run') as command:
        (work/'test.sh').write_text('later edit')
        release.run_script(frozen,'test.sh')
        command.assert_called_once_with(['sh','-c','original','test.sh'],check=True)
    print('OK original test script, changed sources block publication, private files excluded')
with tempfile.TemporaryDirectory() as h,tempfile.TemporaryFile() as f:
    folder=Path(h);fd=f.fileno()
    apk=(root/'AI-knop.apk').read_bytes()
    assert m.REPLY+m.LIMIT+5<m.UPDATE_STATE<m.MEDIA and m.PHOTO+m.IMAGE_LIMIT<m.UPDATE_SLOT
    out=folder/'release.bin'
    offer=lambda client=27:m.offer_release(fd,out,client)
    m.write_frame(fd,m.REPLY,{'kind':'ready'})
    os.pwrite(fd,b'test',m.MEDIA)
    assert not offer()
    release.publish(folder,release.pack(28,apk))
    assert not offer()
    os.pwrite(fd,b'\x02',m.UPDATE_STATE)
    assert not offer()
    os.pwrite(fd,b'\x03',m.UPDATE_STATE)
    assert not offer(26) and not offer(28) and not offer(29)
    assert offer()==28 and offer()==28
    assert os.pread(fd,len(apk),m.UPDATE_SLOT+12)==apk and os.pread(fd,4,m.MEDIA)==b'test'
    assert m.read_frame(fd,m.REPLY)=={'kind':'ready'}
    os.ftruncate(fd,m.MEDIA)
    assert offer()==28 and os.pread(fd,len(apk),m.UPDATE_SLOT+12)==apk
    for bad in (b'',b'?',release.pack(28,apk)[:-1],b'BAD!'+release.pack(28,apk)[4:]):
        release.publish(folder,bad);assert not offer()
    release.publish(folder,release.pack(29,apk))
    out.chmod(0o644);assert not offer()
    out.chmod(0o600);assert offer()==29
print('OK update transport, version, opt-out, media separation, retry, malformed or public file rejected')
