package nl.lokaal.aiknop;
import java.io.*;
import java.nio.charset.StandardCharsets;

class TestProposal {
 static final long now=1798201234567L;
 static String read(String s) throws IOException {
  return Proposal.read(new ByteArrayInputStream(s.getBytes(StandardCharsets.UTF_8)),now);
 }
 static void expect(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args) throws Exception {
  String prefix="/data/data/com.termux/files/home/.local/share/ai/voorstel-";
  String file="01abdeff01abdeff01abdeff01abdeff.txt";
  expect(Proposal.allowedPath(prefix+file));
  expect(!Proposal.allowedPath(prefix+"../"+file));
  expect(!Proposal.allowedPath(prefix+file+"/../"));
  expect(!Proposal.allowedPath("/storage/emulated/0/Download/"+file));
  expect(!Proposal.allowedPath(null));
  String demo=Proposal.DEMO;
  String at=now+"\n";
  expect(read(at+demo).equals(demo));
  String full="taak live "+"森".repeat(Live.MAX_GOAL);
  expect(read(at+full).equals(full));
  expect(read((now-119999)+"\nveeg drie keer omhoog").equals("veeg drie keer omhoog"));
  for(String raw:new String[]{at+full+"x",at+"taak "+"a".repeat(401),at+"x".repeat(Proposal.LIMIT),at+"stop",at+"open camera",at+"tik 1 13x",at+"tik 2\nswipe links",
      at+"tik op \u202eSTOP",at+"tik op \u0000",at+"tik op \ufffd",at+"tik "+"a".repeat(2200),
      "x\ntik 5",at,(now+1)+"\ntik 5",(now-120000)+"\ntik 5"}){
   boolean rejected=false;
   try{read(raw);}catch(IOException|IllegalArgumentException ex){rejected=true;}
   expect(rejected);
  }
  Proposal p=new Proposal();
  p.offer(demo,1);expect(p.peek(120000).equals(demo));expect(p.take(120001).isEmpty());
  p.offer(demo,500000);expect(p.take(500001).equals(demo));expect(p.take(500002).isEmpty());
  p.offer(demo,600000);p.clear();expect(p.peek(600001).isEmpty());
  System.out.println("Proposal source path, body, expiration, consume once and clear OK");
 }
}
