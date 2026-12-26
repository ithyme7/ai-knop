"""Compile the exact-byte memo used only for rejected Android reply reads."""
from pathlib import Path
import tempfile,subprocess,shutil
root=Path(__file__).resolve().parents[1]
javac=[shutil.which('javac')] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'TestSlotMemo.java'
    p.write_text("""package nl.lokaal.aiknop;
import java.util.Arrays;
public class TestSlotMemo {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
  SlotMemo m=new SlotMemo(12301);byte[] raw=new byte[12301];raw[4]=1;
  check(!m.same(raw,raw.length));m.remember(raw,raw.length);
  for(int i=0;i<10000;i++)check(m.same(raw,raw.length));
  raw[12300]^=1;check(!m.same(raw,raw.length)); // torn checksum
  raw[12300]^=1;check(m.same(raw,raw.length));
  raw[250]^=1;check(!m.same(raw,raw.length)); // same tag/header, different body
  check(!m.same(raw,7));m.remember(raw,7);check(!m.same(raw,raw.length));
  m.remember(raw,raw.length);m.clear();check(!m.same(raw,raw.length));
  System.out.println("OK | compiled exact-byte rejected slot memo, torn writes, short reads and clearing");
 }
}""")
    subprocess.run([*javac,'-source','8','-target','8','-Xlint:-options','-d',d,str(root/'SlotMemo.java'),str(p)],check=True)
    subprocess.run(['java','-cp',d,'nl.lokaal.aiknop.TestSlotMemo'],check=True)

link=(root/'ModelLink.java').read_text()
assert 'int size=Os.pread(file.getFileDescriptor(),frame,0,frame.length,LinkFrame.OFFSET);\n        if(rejected.same(frame,size))return null;' in link
assert 'r.optLong("expires")!=expires || r.optInt("seq",-1)!=seq' in link
assert 'rejected.remember(frame,size);return null;' in link
write=link[link.index("private void write("):link.index("private JSONObject received(")]
assert write.index("rejected.clear();")<write.index('payload.put("kind"')
stop=link[link.index("c.rejected.clear();"):]
assert stop.index("c.rejected.clear();")<stop.index("Arrays.fill(c.frame,(byte)0);")
print('OK | fresh Android slot read before memo, full authentication on changed bytes, clear on new request and STOP (source contract)')
assert 'if("busy".equals(r.optString("kind"))){rejected.remember(frame,size);return null;}' in link
assert 'if(o==null||"busy".equals(o.optString("kind")))' in link
assert 'String kind=o==null?"busy":o.getString("kind");' in link
print('OK | authenticated busy frames can be skipped, never cached decisions, answers or progress')
