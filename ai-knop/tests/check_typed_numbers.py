"""Compile the actual typed input gate and brief codec on a standard JVM."""
from pathlib import Path
import tempfile,subprocess,shutil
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
  check(Assistant.clean("森 🌿 0001",100),"valid Unicode rejected");
  for(String invalid:new String[]{String.valueOf((char)0xd800),String.valueOf((char)0xdc00),new String(Character.toChars(0xe0001)), "x"+(char)0x200b})
   check(!Assistant.clean(invalid,100),"invalid scalar or format accepted");
  System.out.println("OK | genuine long typed numbers (including leading zeros) unchanged, contextual secrets still local");
 }
}'''
}
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,src in sources.items():(p/name).write_text(src)
    subprocess.run([*javac,'-source','8','-target','8','-Xlint:-options','-d',d,
                    *[str(root/f) for f in ('Assistant.java','Commands.java','Moves.java','Brief.java','GoalInput.java')],
                    *[str(p/f) for f in sources]],check=True)
    subprocess.run(['java','-cp',d,'nl.lokaal.aiknop.TestTypedNumbers'],check=True)
