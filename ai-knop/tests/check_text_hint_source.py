"""Static client/server contract; actual APK lifecycle needs an Android test."""
from pathlib import Path
import re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/".local/share/ai"))
import model_link
root=Path(__file__).resolve().parents[1]
link=(root/'ModelLink.java').read_text()
sheet=(root/'TextSheet.java').read_text()
assert int(re.search(r'TEXT_HINT=(\d+)',link)[1])==model_link.TEXT_HINT
assert model_link.REPLY+model_link.SLOT<=model_link.TEXT_HINT<model_link.MEDIA
assert 'new byte[]{(byte)next}' in link and 'new byte[]{0}' in link
assert 'now-c.hintedAt<15000' in link and 'c.textOwner==owner' in link
assert 'ModelLink.textHint(this,true)' in sheet and 'ModelLink.textHint(this,false)' in sheet
assert 'isShowing()&&!waiting&&s.length()>0' in sheet
assert 'clearTextHint();' in link
print('OK | matching private editor hint byte, owner scope and bounded client renewal (source contract only)')

companion=(root/'Companion.java').read_text()
controls=(root/'Controls.java').read_text()
assert 'ModelLink.textHint(Companion.this,true)' in companion
assert 'void editorClosed(){ModelLink.textHint(this,false);}' in companion
assert 'if(mode==WRITE&&next!=WRITE){' in controls
assert 'if(next==VERIFY&&reply==null&&direct()&&stopReady())ModelLink.typingToTask(helper);' in controls
assert 'else helper.editorClosed();' in controls
assert 'if(mode==VERIFY&&next!=VERIFY&&next!=LIVE)helper.editorClosed();' in controls
bridge=link.split('static void typingToTask(Object owner){')[1].split('static void textHint(')[0]
assert 'c.textOwner!=owner' in bridge and 'c.handoff=c::clearTextHint' in bridge
assert 'ui.postDelayed(c.handoff,1500)' in bridge and 'pwrite' not in bridge
assert 'if(c.handoff!=null)c.clearTextHint();' in link
assert 'private void clearTextHint(){\n        cancelHandoff();' in link
assert 'editorClosed();endInline();' in companion
print('OK | only a direct transition can keep the empty preparation briefly after editor exit (source contract only)')
