package nl.lokaal.aiknop;
import java.util.*;
import static nl.lokaal.aiknop.StopGate.*;
public class TestStopGate{
 static int n;
 static void ok(boolean b){if(!b)throw new AssertionError("case "+n);n++;}
 public static void main(String[] args){
  for(int mode=0;mode<14;mode++){
   for(boolean second:new boolean[]{false,true}){
    StopGate g=new StopGate();
    long action=g.epoch();
    if(second)ok(g.touch(true,true,false,false,5)==PASS);
    ok(g.touch(!second,true,false,true,15)==STOP);
    g.pressed(15);
    ok(!g.current(action));
    ok(g.touch(false,false,false,true,21)==CONSUME);
    ok(g.touch(false,true,false,false,24)==CONSUME);
    ok(g.touch(false,false,true,false,50)==CONSUME);
    ok(g.touch(true,true,false,false,99)==CONSUME);
    ok(g.touch(false,false,true,false,200)==CONSUME);
    ok(g.touch(true,true,false,false,350)==PASS);
    ok(g.touch(false,false,true,false,399)==PASS);
    long later=g.epoch();g.invalidate();ok(!g.current(later));
    ok(g.touch(true,true,false,true,425)==STOP);
   }
  }
  Phone.Entry a=new Phone.Entry("Reader","Reader","nl.reader.app","Initial");
  Phone.Entry b=new Phone.Entry("Reader","Reader","nl.reader.second","Other");
  Phone.Entry c=new Phone.Entry("Reader","Reader","nl.reader.app","Replacement");
  DirectAccess book=new DirectAccess();
  List<Phone.Entry> one=Arrays.asList(a);
  String goal="Open de bibliotheek in Reader";
  ok(clearPath(55,20,155,90,54,30,54,85));
  ok(!clearPath(55,20,155,90,80,40,80,40));
  ok(!clearPath(55,20,155,90,3,44,260,44));
  ok(!clearPath(55,20,155,90,80,120,80,0));
  ok(!clearPath(55,20,155,90,155,90,200,94));
  ok(!clearPath(0,0,0,0,30,40,55,60));
  ok(book.allows(goal,one,one,a.pkg,true,false));
  ok(!book.allows(goal,one,Arrays.asList(a,b),a.pkg,true,false));
  ok(!book.allows("Open Reader niet",one,one,a.pkg,true,true));
  ok(!book.allows("Doe een betaling in Reader",one,one,a.pkg,true,true));
  ok(!book.allows("Open Reader",one,Arrays.asList(c),a.pkg,true,true));
  ok(!book.imagesAllowed(one));book.rememberImages(one);
  ok(book.imagesAllowed(one));ok(!book.imagesAllowed(Arrays.asList(c)));
  book.forgetImages();ok(!book.imagesAllowed(one));
  for(String pkg:new String[]{"android","com.termux","nl.lokaal.aiknop","com.android.settings","com.android.systemui","nl.wallet.demo","com.bank.app","com.android.permissioncontroller"}){
   List<Phone.Entry> entries=Arrays.asList(new Phone.Entry("Reader","Reader",pkg,"Main"));
   ok(!book.allows(goal,entries,entries,pkg,true,true));
   book.rememberImages(entries);ok(!book.imagesAllowed(entries));
  }
  ok(!book.allows(goal,one,one,a.pkg));book.remember(new Phone.Entry[]{a});
  ok(book.allows(goal,one,one,a.pkg));
  ok(!book.allows(goal,one,Arrays.asList(a,b),a.pkg));
  ok(!book.allows(goal,Arrays.asList(c),Arrays.asList(c),a.pkg));
  ok(!book.allows("Kijk mee in Reader",one,one,a.pkg));
  ok(!book.allows("Doe een betaling in Reader",one,one,a.pkg));
  ok(!book.allows("Geef me hulp",one,one,a.pkg));
  ok(book.allows("Zoek hier de bibliotheek",one,one,a.pkg));
  ok(!book.allows("Zoek hier de bibliotheek",one,one,b.pkg));
  book.forget();ok(!book.allows(goal,one,one,a.pkg));
  for(String kind:new String[]{"review","write","back","compose","app"}){
   ok(!DirectAccess.navigation("Open Favorieten",new Live.Choice(kind,"Favorieten","a")));
  }
  for(String label:new String[]{"Verzenden","Verwijderen","OK","Kopen","Doorgaan","Nieuwe notitie","Andere knop"}){
   ok(!DirectAccess.navigation("Open "+label,new Live.Choice("named",label,"a")));
  }
  System.out.println(n+" checks for STOP touch stream, stale tickets, app scope, revoked access, protected actions");
 }
}
