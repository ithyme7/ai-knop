package nl.lokaal.aiknop;
import java.util.*;
import java.io.*;
import java.nio.charset.StandardCharsets;

public class TestPhone {
    static int checks;
    static void expect(boolean pass){if(!pass)throw new AssertionError("case "+checks);checks++;}
    static Phone.Entry app(String name,String pkg){return new Phone.Entry(name,name,pkg,pkg+".Main");}
    public static void main(String[] args)throws Exception{
        List<Phone.Entry> list=Arrays.asList(app("Instagram","com.instagram.android"),
            app("Threads","com.instagram.barcelona"),app("Insta","demo.unrelated"),
            app("Zoeken","test.een"),app("Zoeken","test.twee"),app("Wérk Lijst","test.drie"),
            app("Ta\u200bken","test.vier"),app("Instagram Lite","com.instagram.lite"));
        for(String s:new String[]{"open insta","Open de app Instagram","Kun jij even de app Insta openen?","Zou je Insta kunnen openen?","Open Instagram voor mij","Ga naar Insta!","start IG","ik wil graag insta openen"}){
            String name=Phone.requested(s);
            Phone.Matches selected=Phone.match(name,list);
            expect(selected.one()&&selected.all.get(0)==list.get(0));
        }
        expect(Phone.match("Insta",list.subList(1,list.size())).all.isEmpty());
        expect(Phone.match("Insta Lite",list).all.get(0)==list.get(7));
        expect(Phone.match("werk-lijst",list).one());
        expect(Phone.match("taken",list).one());
        expect(Phone.match("Zoeken",list).all.size()==2&&!Phone.match("Zoeken",list).one());
        expect(!Phone.match("Werk",list).one()&&Phone.match("Werk",list).all.size()==1);
        expect(Phone.match("test.twee",list).one());
        expect(Phone.match("onbekend",list).all.isEmpty());
        expect(app("Betaal\u202e","example.test").label.equals("example.test"));
        for(String s:new String[]{"","open","start","open https://foo.com","open file:/system","open niet insta","hoe kan ik insta openen?",
            "Open Instagram en klik op betalen","open Insta en tik midden","Open Insta\u202e","open Insta\nOf niet","Open insta;whoami",
            "Waar staat Zoeken?","Wat wil je openen?","Open geen app","open Insta en daarna verwijder","open app $test","stop!"})
            expect(Phone.requested(s).isEmpty());
        for(String s:new String[]{"terug","recente apps","snelpaneel","meldingenpaneel"}){
            String command=Phone.navigation(s);
            expect(!Phone.navTitle(command).isEmpty());
            Proposal pending=new Proposal();pending.offer(s,45);
            expect(pending.take(46).equals(s));
            expect(pending.take(47).isEmpty());
            pending.offer(s,100);pending.clear();expect(pending.peek(101).isEmpty());
            String raw="1798201234567\n"+s;
            expect(Proposal.read(new ByteArrayInputStream(raw.getBytes(StandardCharsets.UTF_8)),1798201234568L).equals(s));
        }
        for(String s:new String[]{"open recente apps en tik op Verstuur","ga terug naar betalen","back","open","betaal", "snelpaneel\nterug","terug 4x","STOP"}){
            expect(Phone.navigation(s).isEmpty());
        }
        for(String s:new String[]{"volume","geluid","locatie","helderheid","appbeheer","beeldscherm","vliegtuigstand","datum","wifi","bluetooth"}){
            expect(!Commands.parse("open "+s).isEmpty());
        }
        System.out.println(checks+" phone checks OK (names, aliases, ambiguity, navigation, draft, permissions, STOP)");
    }
}
