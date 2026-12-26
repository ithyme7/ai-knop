"""Real Java codec byte parity on a portable JVM."""
from pathlib import Path
import tempfile,subprocess,shutil
root=Path(__file__).resolve().parents[1]
javac=[shutil.which('javac')] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
sources={
'Goal.java':'package nl.lokaal.aiknop; final class Goal {}',
'TestLinkCodec.java':r'''package nl.lokaal.aiknop;
import java.util.Arrays;
public class TestLinkCodec {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
  String[] bodies={"{}", "{\"q\":\"000123456789012345678901234567890 森 🌿\"}",new String(new char[12288]).replace('\0','x')};
  for(String body:bodies){
   byte[] packet=LinkFrame.encode(body),slot=LinkFrame.slot(packet),direct=LinkFrame.pack(body);
   java.util.zip.CRC32 crc=new java.util.zip.CRC32();crc.update(packet);
   java.nio.ByteBuffer reference=java.nio.ByteBuffer.wrap(Arrays.copyOf(packet,LinkFrame.SLOT));
   reference.putInt(LinkFrame.SLOT-8,0x41494b32).putInt(LinkFrame.SLOT-4,(int)crc.getValue());
   check(Arrays.equals(reference.array(),direct)&&Arrays.equals(slot,direct)&&LinkFrame.intact(direct,direct.length));
   check(body.equals(LinkFrame.decode(direct,direct.length))&&body.equals(LinkFrame.checkedDecode(direct,direct.length)));
   check(LinkFrame.checkedDecode(packet,packet.length)==null&&LinkFrame.checkedDecode(direct,direct.length-1)==null);
   direct[5]^=1;check(!LinkFrame.intact(direct,direct.length)&&LinkFrame.checkedDecode(direct,direct.length)==null);
  }
  for(String body:new String[]{"", "x",new String(new char[12289]).replace('\0','x')}){
   try{LinkFrame.pack(body);throw new AssertionError();}catch(IllegalArgumentException expected){}
  }
  for(String raw:bodies){
   RunSignals a=new RunSignals(),b=new RunSignals();
   for(int i=0;i<32;i++){a.add(i,1,RunSignals.BUSY);b.add(i,1,RunSignals.BUSY);}
   check(Arrays.equals(LinkFrame.slot(a.frame(raw)),b.slot(raw))&&a.size()==0&&b.size()==0);
  }
  System.out.println("OK | packed slots are byte-identical including length, padding, checksum and Unicode");
 }
}'''
}
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,src in sources.items():(p/name).write_text(src)
    subprocess.run([*javac,'-source','8','-target','8','-Xlint:-options','-d',d,
                    *[str(root/f) for f in ('Assistant.java','Commands.java','Moves.java','LinkFrame.java','RunSignals.java')],
                    *[str(p/f) for f in sources]],check=True)
    subprocess.run(['java','-cp',d,'nl.lokaal.aiknop.TestLinkCodec'],check=True)
