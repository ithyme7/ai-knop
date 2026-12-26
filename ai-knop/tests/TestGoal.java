package nl.lokaal.aiknop;
import java.util.*;
import java.util.concurrent.TimeUnit;
public final class TestGoal {
    static int checks;
    static void expect(boolean a){if(!a)throw new AssertionError("case "+checks);checks++;}
    static void test(String raw,String app,String action,String value){
        Goal g=Goal.local(raw);
        if(g==null||!app.equals(g.app)||!action.equals(g.action)||!value.equals(g.value))
            throw new AssertionError(raw+" -> "+(g==null?"null":g.app+" / "+g.action+" / "+g.value));
        checks++;
    }
    public static void main(String[] args){
        test("Zoek op YouTube naar origami","YouTube","search","origami");
        test("zoek origami op YouTube","YouTube","search","origami");
        test("zoek naar een camping in Google Maps","Google Maps","search","een camping");
        test("open Insta en zoek naar fotografie","Insta","search","fotografie");
        test("open YouTube en ga naar Bibliotheek","YouTube","navigate","Bibliotheek");
        test("ga in YouTube naar Bibliotheek","YouTube","navigate","Bibliotheek");
        test("Ga naar Menu in YouTube","YouTube","navigate","Menu");
        test("Kun je de knop Help vinden?", "", "find", "Help");
        test("taak vind de knop Help in YouTube","YouTube","find","Help");
        test("zoek de knop Proefknop","","find","Proefknop");
        test("scroll omlaag tot je de knop Meer ziet","","find","Meer");
        test("open YouTube en tik op Zoeken","YouTube","navigate","Zoeken");
        test("vind de knop Help","","find","Help");
        test("zoek in Google Maps naar een bakker","Google Maps","search","een bakker");
        for(String s:new String[]{"open insta","hoe laat is het?","waar is Zoeken?","open Instagram en tik op Verstuur","zoek de knop Betalen",
                "stort 1000000 in Cake Wallet","zoek naar een pincode","zoek wachtwoord","zoek op YouTube naar a\nb","tik op Zoeken","ga naar Verwijder","ga naar Toestaan","zoek https://example.com","zoek met €12345678"}){
            expect(Goal.local(s)==null);
        }
        for(String bad:new String[]{"com.example.bank.app","cakewallet","com.termux","com.android.systemui","com.google.android.permissioncontroller","com.demo.passwordsafe"})
            expect(Goal.sensitive(bad));
        String raw="Ik wil op YouTube meer leren over origami";
        Goal spec=Goal.checked(raw,"YouTube","search","origami");
        expect(spec!=null&&spec.description().contains("origami"));
        expect(Goal.checked(raw,"You","search","origami")==null);
        expect(Goal.checked(raw,"YouTube","search","ander onderwerp")==null);
        expect(Goal.checked(raw,"YouTube","navigate","Verstuur")==null);
        expect(Goal.checked(raw,"YouTube","execute","Zoeken")==null);
        expect(Goal.checked(raw,"Instagram","navigate","Help")==null);
        expect(Goal.checked(raw,"YouTube","search","orig")==null);
        expect(Goal.draft("taak "+raw)&&!Goal.draft("taak doe een betaling"));
        String pkg="com.google.android.youtube";
        Goal.Run run=new Goal.Run(spec,pkg,0);
        long id=run.id();
        expect(run.valid(id,25,pkg,true));
        run.pause();expect(!run.active(id,32)&&!run.scroll(id,32));
        expect(run.resume(60));expect(!run.active(id,61));
        id=run.id();
        for(int i=0;i<3;i++)expect(run.scroll(id,90+i));
        expect(!run.scroll(id,106));
        run.other();expect(run.index(2)==1);run.other();expect(run.index(2)==0);
        expect(!run.valid(id,120,"other.app",true)&&!run.active(id,121));
        expect(!run.resume(150));expect(!run.valid(id,200,pkg,true));
        for(int i=0;i<250;i++){
            run=new Goal.Run(spec,pkg,i);
            id=run.id();run.stop();
            expect(!run.active(id,i+1)&&!run.resume(i+2)&&!run.valid(id,i+3,pkg,true));
            run=new Goal.Run(spec,pkg,i);expect(!run.valid(run.id(),i+1,pkg,false)&&!run.active(run.id(),i+2));
            run=new Goal.Run(spec,pkg,i);expect(!run.active(run.id(),45000+i));
        }
        System.out.println(checks+" goal checks OK (spoken tasks, app and query origin, STOP, pause, corrections, handoff, timeout)");
    }
}
