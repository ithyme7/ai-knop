"""Real Java codec byte parity on a portable JVM."""
from pathlib import Path
import tempfile,subprocess,shutil,sys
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
  if(args.length>0)benchmark(bodies[2]);
  System.out.println("OK | packed slots are byte-identical including length, padding, checksum and Unicode");
 }
 static void benchmark(String body){
  final int count=2000;long[][] samples=new long[2][5];long sink=0;
  for(int round=-2;round<5;round++)for(int k=0;k<2;k++){
   int mode=(k+Math.max(round,0))%2;long start=System.nanoTime();
   for(int i=0;i<count;i++){
    byte[] packet=mode==0?LinkFrame.encode(body):null;
    byte[] slot=mode==0?LinkFrame.slot(packet):LinkFrame.pack(body);
    if(packet!=null)Arrays.fill(packet,(byte)0);
    check(LinkFrame.checkedDecode(slot,slot.length).equals(body));sink+=slot[slot.length-1];
    Arrays.fill(slot,(byte)0);
   }
   if(round>=0)samples[mode][round]=System.nanoTime()-start;
  }
  Arrays.sort(samples[0]);Arrays.sort(samples[1]);
  System.out.printf(java.util.Locale.ROOT,"JVM synthetic full-size slots (%d rounds, median 5): copy %.2f ms; pack %.2f ms; checksum %d%n",count,samples[0][2]/1e6,samples[1][2]/1e6,sink);
 }

}'''
}
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,src in sources.items():(p/name).write_text(src)
    subprocess.run([*javac,'-source','8','-target','8','-Xlint:-options','-d',d,
                    *[str(root/f) for f in ('Assistant.java','Commands.java','Moves.java','LinkFrame.java','RunSignals.java')],
                    *[str(p/f) for f in sources]],check=True)
    subprocess.run(['java','-cp',d,'nl.lokaal.aiknop.TestLinkCodec',*(['benchmark'] if '--benchmark' in sys.argv else [])],check=True)
