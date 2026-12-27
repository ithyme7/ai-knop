package nl.lokaal.aiknop;
import java.util.*;

/** Only language recognition changes; the actual evidence/entry rules stay intact. */
final class ExactLanguageTest {
    private static int checks,accepted;
    private static void check(boolean yes,String name){checks++;if(!yes)throw new AssertionError(name);}
    private static String quote(String s){return "‘"+s+"’";}
    private static ExactViewportRead.Proof<String> proof(ExactViewportRead.Request r,String[] values,boolean pair,boolean duplicate,boolean changed){
        ExactViewportRead.Frame<String> f=new ExactViewportRead.Frame<>(r);
        for(int i=0;i<values.length;i++){
            String label=r.labels.get(i),source="native/"+i+(changed&&i==0?"/changed":"");
            if(pair)f.seePair(label,null,values[i],null,true,source);
            else f.see(label+": "+values[i],null,true,source);
        }
        if(duplicate)f.see(r.labels.get(0)+": "+values[0],null,true,"duplicate");
        return f.prove();
    }
    private static void forms(String[] labels,String[] values){
        String tail="";
        for(int i=0;i<labels.length;i++)tail+=(i==0?"":i==labels.length-1?" en ":", ")+quote(labels[i]);
        String noun=labels.length==1?"waarde":"waarden";
        String original="Lees op dit scherm de "+noun+" bij "+tail+".";
        for(boolean pair:new boolean[]{false,true}){
            ExactViewportRead.Request standard=ExactViewportRead.parse(original,pair);
            check(standard!=null,"previous form "+original);
            String[] forms={original,"Geef op dit scherm de "+noun+" bij "+tail+".",
                "Wat staat er op dit scherm bij "+tail+"?","Wat staat er op dit scherm bij "+tail,
                "Wat staat er bij "+tail+" op dit scherm?","Wat staat er bij "+tail+" op dit scherm",
                "WAT STAAT ER OP DIT SCHERM BIJ "+tail.toUpperCase(Locale.ROOT)+"?"};
            for(String goal:forms){
                ExactViewportRead.Request r=ExactViewportRead.parse(goal,pair);
                check(r!=null&&r.nativePairs==pair&&r.labels.size()==labels.length,"supported form "+goal);
                for(int i=0;i<labels.length;i++)check(r.labels.get(i).equalsIgnoreCase(labels[i]),"literal label order");
                ExactViewportRead.Proof<String> p=proof(r,values,pair,false,false);
                check(p!=null,"local literal proof");
                check(p.same(proof(r,values,pair,false,false)),"independent source/values");
                check(!p.same(proof(r,values,pair,false,true)),"changed native source refused");
                check(proof(r,values,pair,true,false)==null,"duplicate refused");
                check(!p.same(proof(ExactViewportRead.parse(goal,pair),values,pair,false,false)),"new request not old proof");
                accepted++;
            }
        }
    }
    public static void main(String[] args){
        forms(new String[]{"Versie"},new String[]{"10.6.1"});
        forms(new String[]{"Aantal"},new String[]{"12346"});
        forms(new String[]{"Duur"},new String[]{"52 ms"});
        forms(new String[]{"Temperatuur"},new String[]{"12 °C"});
        forms(new String[]{"Versie","Aantal"},new String[]{"10.6.1","12346"});
        forms(new String[]{"Versie","Aantal","Duur"},new String[]{"10.6.1","12346","52 ms"});
        for(int i=1;i<=200;i++)forms(new String[]{"Versie","Aantal"},new String[]{"10.6."+i,""+(i*7)});
        String[] denied={
            "Wat staat er bij ‘Versie’?", "Wat staat er op het vorige scherm bij ‘Versie’?",
            "Wat staat er op dit scherm bij Versie?", "Wat staat er op dit scherm bij ‘Versie’ of ‘Aantal’?",
            "Wat staat er op dit scherm bij ‘Versie’, ‘Aantal’?", "Wat staat er op dit scherm bij ‘Versie’ en ‘versie’?",
            "Wat staat er op dit scherm bij ‘Wachtwoord’?", "Wat staat er op dit scherm bij ‘Naam’?",
            "Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’ en ‘Duur’?",
            "Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’ en klik op Menu?",
            "Wat staat er op dit scherm bij ‘Versie’? Verstuur het.", "Wat staat er bij ‘Versie’ op dit scherm, daarna open Menu?",
            "Wat staat er op dit scherm bij ‘Versie’??", "Wat staat er bij ‘Versie’ op dit scherm??",
            "Wat staat er op dit scherm bij ‘Versie\u200b’?", "Wat staat er op dit scherm bij ‘Versie’\n?",
            "Geef op dit scherm de waarden bij ‘Versie’.", "Geef op dit scherm de waarde bij ‘Versie’ en ‘Aantal’.",
            "Geef in een andere app de waarde bij ‘Versie’.", "Geef op dit scherm de waarde bij ‘Versie’ zonder iets te tikken.",
            "Geef op dit scherm de waarde bij ‘Versie’. En deel het.",
            "Wat staat er op dit scherm bij ‘Versie’ (schat als je het niet weet)?",
            "Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’, ‘Duur’?",
            "Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’ op dit scherm?",
            " Wat staat er op dit scherm bij ‘Versie’?", "Wat staat er op dit scherm bij ‘Versie’? ",
            "Wat staat er op dit scherm bij ‘Versie’, ‘Aantal’, ‘Duur’, ‘Lengte’, ‘Breedte’, ‘Hoogte’ en ‘Afstand’?"
        };
        for(String goal:denied)for(boolean pair:new boolean[]{false,true})
            check(ExactViewportRead.parse(goal,pair)==null,"refuse "+goal);
        for(String goal:new String[]{"Wat staat er op dit scherm bij ‘Versie’?","Geef op dit scherm de waarde bij ‘Versie’."}){
            ExactViewportRead.Request r=ExactViewportRead.parse(goal,true);
            for(String v:new String[]{"Wachtwoord: 1234","1.2.3-beta","123456789","1:2","https://example.org"}){
                ExactViewportRead.Frame<String> f=new ExactViewportRead.Frame<>(r);
                f.seePair("Versie",null,v,null,true,"native");
                check(f.prove()==null,"same original numeric/privacy gate");
            }
        }
        System.out.println("{\"natural_read_controls\":"+checks+",\"accepted_form_cases\":"+accepted+"}");
    }
}
