package nl.lokaal.aiknop;
import java.util.*;

class TestMoves {
 static int count;
 static void expect(boolean ok){count++;if(!ok)throw new AssertionError("case "+count);}
 static void reject(String text){
  try{Moves.parse(text);throw new AssertionError("Accepted: "+text);}
  catch(IllegalArgumentException ex){count++;}
 }
 public static void main(String[] args){
  Moves.Step tap=Moves.tap(.2f,.7f),swipe=new Moves.Step(.9f,.2f,.2f,.2f);
  expect(Moves.arm(true)==170&&Moves.arm(false)==1100);
  expect(Moves.duration(tap,true)+Moves.gap(tap,true)==100);
  expect(Moves.duration(swipe,true)+Moves.gap(swipe,true)==310);
  expect(Moves.duration(tap,false)+Moves.gap(tap,false)==905);
  expect(Moves.gap(new Moves.Step("Zoeken"),true)>Moves.gap(tap,true));
  List<Moves.Step> p=Moves.parse("Tik op Proefknop, swipe omhoog 3x");
  expect(p.size()==4 && "Proefknop".equals(p.get(0).label));
  expect(p.get(1).v<p.get(1).y);
  expect(Moves.parse("tik midden, swipe omhoog 3x").size()==4);
  expect(Moves.parse("tik twee keer op zoeken en veeg drie keer naar links").size()==5);
  expect(Moves.parse("tik op Zoeken en dan scroll omlaag").get(1).v<.5f);
  expect(Moves.parse("tik 50% 65%").get(0).y==.65f);
  expect(Moves.parse("tik op vak 12").get(0).x>.8f);
  expect(Moves.parse("tik rechtsonder").get(0).y>.8f);
  expect(Moves.parse("tik op \"3\"").get(0).label.equals("3"));
  expect(Moves.parse("veeg naar links").get(0).u<.5f);
  expect(Moves.parse("swipe rechts").get(0).u>.5f);
  expect(Moves.parse("scroll omhoog").get(0).v>.5f);
  expect(Moves.parse("tik 5; swipe omlaag\ntik 7").size()==3);
  for(int n=1;n<=12;n++){
   Moves.Step a=Moves.cell(n);
   expect(a.tap()&&a.x>0&&a.x<1&&a.y>0&&a.y<1);
  }
  for(String s:new String[]{"","tik 13","tik 0","tik 100% 20%","tik 50% 100%","swipe midden","klik op",
   "tik midden 0x","swipe omhoog 13 keer","tik 3 12x, tik 2","voer uit","open camera","stop","swipe links, stop"})reject(s);
  for(int n=1;n<=12;n++){
   List<Moves.Step> all=Moves.parse("swipe omhoog "+n+"x");
   for(int cut=0;cut<n;cut++){
    Moves.Run run=new Moves.Run();long token=run.begin(all);
    for(int i=0;i<cut;i++){
     expect(run.take(token,true)!=null);
     expect(run.take(token,true)==null);
     expect(run.finish(token,i,true));
     expect(!run.finish(token,i,true));
    }
    run.stop();expect(!run.current(token));expect(run.take(token,true)==null);
    token=run.begin(all);expect(run.take(token,true)!=null);run.stop();
    long next=run.begin(all);
    expect(!run.finish(token,0,true));expect(run.take(token,true)==null);
    expect(run.take(next,true)!=null);expect(!run.finish(next,0,false));expect(!run.active());
    long bad=run.begin(all);expect(run.take(bad,false)==null && !run.active());
   }
   Moves.Run run=new Moves.Run();long id=run.begin(all);
   for(int i=0;i<n;i++){expect(run.take(id,true)!=null);expect(run.finish(id,i,true)==(i+1<n));}
   expect(!run.active());expect(run.take(id,true)==null);
  }
  System.out.println(count+" checks OK (text, coordinates, cancellation, late callbacks, restart)");
 }
}
