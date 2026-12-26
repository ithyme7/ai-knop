"""Compile the actual typed input gate and brief codec on a standard JVM."""
from pathlib import Path
import tempfile,subprocess,shutil,sys
root=Path(__file__).resolve().parents[1]
javac=[shutil.which('javac')] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
sources={
'Live.java':'''package nl.lokaal.aiknop;
final class Live {
 static final int MAX_GOAL=100000;
 static boolean restricted(String s){return false;}
 static boolean privateText(String s){return false;}
}''',
'NoteRequest.java':'''package nl.lokaal.aiknop;
final class NoteRequest {
 static boolean accepts(String s){return false;}
 static boolean needsScreen(String s){return false;}
}''',
'TestTypedNumbers.java':'''package nl.lokaal.aiknop;
import java.nio.*;
import java.nio.charset.StandardCharsets;
public class TestTypedNumbers {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 public static void main(String[] args){
  String number="000123456789012345678901234567890";
  String[] permitted={number,"Bereken "+number+" plus 5","Zoek productnummer "+number,
          "Schrijf letterlijk "+number,"Vergelijk 1000000 inwoners met 2000000 inwoners"};
  for(String s:permitted){
   check(GoalInput.allowed(s),"ordinary number rejected");
   byte[] blob=Brief.encode(7,s,"");
   ByteBuffer b=ByteBuffer.wrap(blob);int sequence=b.getInt(),n=b.getInt(),k=b.getInt();
   byte[] raw=new byte[n];b.get(raw);check(sequence==7&&k==0&&s.equals(new String(raw,StandardCharsets.UTF_8)),"text changed");
  }
  for(String s:new String[]{"Mijn pincode 234567","Geen code 123456","mijn telefoonnummer is +31 612345678",
        "BSN: 123456789","Accountnummer 123456789","IBAN NL11TEST0000000000",
        "token=abc","mijn wachtwoord: demo","mail a@example.com"})
   check(!GoalInput.allowed(s),"private number accepted");
  String huge="BSN: "+new String(new char[99995]).replace((char)0,'7');
  check(!GoalInput.allowed(huge),"long contextual ID not blocked");
  String digits=new String(new char[100000]).replace((char)0,'0');
  check(GoalInput.allowed(digits),"full size ordinary number rejected");
  check(Assistant.clean("森 🌿 0001",100),"valid Unicode rejected");
  for(String invalid:new String[]{String.valueOf((char)0xd800),String.valueOf((char)0xdc00),new String(Character.toChars(0xe0001)), "x"+(char)0x200b})
   check(!Assistant.clean(invalid,100),"invalid scalar or format accepted");
  for(int cp=0;cp<=0x10ffff;cp+=11){
   String value="a"+new String(Character.toChars(cp));
   int type=Character.getType(cp);
   boolean allowed=!Character.isISOControl(cp)&&type!=Character.FORMAT&&type!=Character.SURROGATE
       &&cp!=0xfffd&&cp!=0x2028&&cp!=0x2029;
   check(Assistant.clean(value,10)==allowed,"Unicode clean parity "+cp);
  }
  for(int cp=0;cp<128;cp++)check(Assistant.clean("a"+(char)cp,10)==(cp>=32&&cp<=126),"ASCII clean parity");
  StringBuilder builder=new StringBuilder();for(int i=0;i<50000;i++)builder.appendCodePoint(0x1f33f);String unicode=builder.toString();
  byte[] full=Brief.encode(99,unicode,number);
  ByteBuffer in=ByteBuffer.wrap(full);check(in.getInt()==99&&in.getInt()==200000&&in.getInt()==number.length(),"wrong UTF-8 sizes");
  byte[] main=new byte[200000],old=new byte[number.length()];in.get(main).get(old);
  check(unicode.equals(new String(main,StandardCharsets.UTF_8))&&number.equals(new String(old,StandardCharsets.UTF_8)),"large prior roundtrip");
  Brief.Memo memo=new Brief.Memo();byte[] first=memo.encode(5,"run",unicode,number);
  byte[] saved=first.clone();long before=Brief.checksum(first);
  byte[] second=memo.encode(6,"run",unicode,number);
  check(first==second&&ByteBuffer.wrap(second).getInt()==6&&before!=Brief.checksum(second),"same goal memo failed");
  check(java.util.Arrays.equals(java.util.Arrays.copyOfRange(saved,4,saved.length),java.util.Arrays.copyOfRange(second,4,second.length)),"body changed");
  byte[] other=memo.encode(7,"different run",unicode,number);
  check(other!=second&&java.util.Arrays.equals(second,new byte[second.length]),"prior run body retained");
  memo.clear();check(java.util.Arrays.equals(other,new byte[other.length]),"retired body not erased");
  try{Brief.encode(1,"a"+(char)0xd800,"");throw new AssertionError("lone surrogate accepted");}catch(IllegalArgumentException expected){}
  java.util.Random random=new java.util.Random(13);
  for(int i=0;i<2000;i++){
   StringBuilder b=new StringBuilder();for(int j=0;j<20;j++)b.append((char)random.nextInt(160));
   String value=b.toString();check(ModelText.command(value).equals(value.trim().replaceAll("\\\\s+"," ")),"command normalization changed");
  }
  String already="Bereken "+number+" plus 5";
  check(ModelText.command(already)==already,"ordinary command unnecessarily reconstructed");
  String padded="  Bereken  "+number+"  plus 5  ";
  check(ModelText.exact(padded,ModelText.command(padded),100000).equals(padded),"printable spacing changed");
  check(ModelText.exact("a\\tb",ModelText.command("a\\tb"),100000).equals("a b"),"legacy whitespace behavior");
  for(String invalid:new String[]{(char)0+"a","a"+(char)0,"a"+(char)0x1f,"a"+(char)0xd800}){
   check(ModelText.exact(invalid,ModelText.command(invalid),100000).equals(invalid),"invalid scalar removed by trim");
  }
  String jarvis="  Jarvis:  Bereken   "+number+"  plus 5  ";
  check(ModelText.addressed(jarvis,ModelText.command(jarvis),"Bereken "+number+" plus 5",100000)
      .equals("Bereken   "+number+"  plus 5  "),"address prefix collapsed original content");
  check(ModelText.addressed(jarvis,ModelText.command(jarvis),ModelText.command(jarvis),100000)
      .equals(jarvis),"unaddressed request changed");
  StringBuilder oversize=new StringBuilder();for(int i=0;i<100001;i++)oversize.append(' ');
  check(ModelText.exact(oversize.toString(),"",100000).length()==100001,"oversize trimmed to pass limit");
  if(args.length>0)benchmark(unicode,number);
  System.out.println("OK | genuine long typed numbers (including leading zeros) unchanged, contextual secrets still local");
 }
 static void benchmark(String goal,String prior){
  final int count=250;long[][] samples=new long[2][5];long sink=0;
  for(int round=-2;round<5;round++)for(int k=0;k<2;k++){
   int mode=(k+Math.max(round,0))%2;Brief.Memo memo=new Brief.Memo();long start=System.nanoTime();
   for(int i=1;i<=count;i++){
    byte[] b=mode==0?Brief.encode(i,goal,prior):memo.encode(i,"run",goal,prior);
    sink^=Brief.checksum(b);if(mode==0)java.util.Arrays.fill(b,(byte)0);
   }
   memo.clear();if(round>=0)samples[mode][round]=System.nanoTime()-start;
  }
  java.util.Arrays.sort(samples[0]);java.util.Arrays.sort(samples[1]);
  System.out.printf(java.util.Locale.ROOT,"JVM synthetic brief (%d rounds, median 5): full %.2f ms; exact body reuse %.2f ms; checksum %d%n",count,samples[0][2]/1e6,samples[1][2]/1e6,sink);
 }
}'''
}
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,src in sources.items():(p/name).write_text(src)
    subprocess.run([*javac,'-source','8','-target','8','-Xlint:-options','-d',d,
                    *[str(root/f) for f in ('Assistant.java','Commands.java','Moves.java','Brief.java','GoalInput.java','ModelText.java')],
                    *[str(p/f) for f in sources]],check=True)
    subprocess.run(['java','-cp',d,'nl.lokaal.aiknop.TestTypedNumbers',*(['benchmark'] if '--benchmark' in sys.argv else [])],check=True)

sheet=(root/'TextSheet.java').read_text()
assert "String s=ModelText.exact(raw,normalized,Live.MAX_GOAL);" in sheet
assert "ModelLink.chat(s,thread,route," in sheet
companion=(root/'Companion.java').read_text()
assert 'String exact=ModelText.addressed(value,normalized,s,Live.MAX_GOAL);' in companion
assert 'if(takeover.equals(s))takeover=exact;' in companion
assert 'try{route(exact,false);}' in companion
print('OK | overlay submit uses the original printable goal in routing and direct text responses')
assert 'String exact=ModelText.exact(value,source,Live.MAX_GOAL);' in companion
assert 'else preview(request.text.equals(source)?exact:request.text);' in companion
assert 'if(ModelLink.ready()){preview(exact);return;}' in companion
print('OK | model fallback preview preserves original printable text; explicit legacy command transformation remains')
assert 'String goal=ModelText.exact(value,normalized,Live.MAX_GOAL);' in companion
assert 'goal=goal.replaceFirst("(?iu)^ *(?:live|help +live|kijk +mee)(?:[, ]+|$)","");' in companion
print('OK | Live mode prefix removal does not collapse spacing within the actual goal')

link=(root/'ModelLink.java').read_text()
assert 'bodyRun!=null?longBody.encode(seq,bodyRun,now,old):Brief.encode(seq,now,old)' in link
assert 'c.longBody.clear();Arrays.fill(c.frame' in link and 'longBody.clear();Arrays.fill(frame' in link
print('OK | large brief memo is limited to Live and cleared on stop or disconnect')
