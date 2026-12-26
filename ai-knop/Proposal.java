package nl.lokaal.aiknop;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.regex.Pattern;

/** Only an editable, short-lived suggestion. No action may be triggered on receipt. */
final class Proposal {
 static final long TTL=120000;
 static final int LIMIT=3*Live.MAX_GOAL+64;
 static final String DEMO="tik op Proefknop, swipe omhoog 3x";
 private static final Pattern PATH=Pattern.compile(
   "/data/data/com[.]termux/files/home/[.]local/share/ai/voorstel-[a-f0-9]{32}[.]txt");
 private String text="";
 private long until;

 static boolean allowedPath(String path){return path!=null && PATH.matcher(path).matches();}
 static String read(InputStream source,long now) throws IOException {
  byte[] buf=new byte[LIMIT+1];int used=0;
  while(used<buf.length){
   int n=source.read(buf,used,buf.length-used);
   if(n<0)break;
   if(n==0)throw new IOException("Leeg bericht");
   used+=n;
  }
  if(used>LIMIT)throw new IOException("Te groot");
  String data=new String(buf,0,used,StandardCharsets.UTF_8);
  int split=data.indexOf('\n');
  if(split!=13 || !data.substring(0,split).matches("[0-9]{13}"))throw Moves.bad("Geen tijdstip");
  long created=Long.parseLong(data.substring(0,split));
  if(created>now || now-created>=TTL)throw Moves.bad("Dit voorstel is verlopen.");
  String value=data.substring(split+1);
  validate(value);
  return value;
 }
 private static void validate(String value){
  if(value==null||value.trim().isEmpty()||value.length()>(value.startsWith("taak live ")?Live.MAX_GOAL+10:400))throw Moves.bad("Ongeldige lengte");
  for(int i=0;i<value.length();i++){
   char c=value.charAt(i);
   if(Character.isISOControl(c)||Character.getType(c)==Character.FORMAT||
      c==0xfffd||c==0x2028||c==0x2029)throw Moves.bad("Ongeldig teken");
  }
  if(!Goal.draft(value)&&Phone.navigation(value).isEmpty())Moves.parse(value);
 }
 void offer(String value,long clock){
  validate(value);
  text=value;until=clock+TTL;
 }
 String peek(long clock){
  if(clock>=until)clear();
  return text;
 }
 String take(long clock){
  String result=peek(clock);clear();return result;
 }
 void clear(){text="";until=0;}
}
