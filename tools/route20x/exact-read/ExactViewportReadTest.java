package nl.lokaal.aiknop;

import java.util.*;

/** The real parser and collector against the compiled 10.6 policy classes. */
final class ExactViewportReadTest {
    private static int assertions;
    static void check(boolean ok,String msg){assertions++;if(!ok)throw new AssertionError(msg);}
    static String one(String label){return "Lees op dit scherm de waarde bij ‘"+label+"’.";}
    static ExactViewportRead.Request request(String goal){
        ExactViewportRead.Request r=ExactViewportRead.parse(goal);
        check(r!=null,"expected parse: "+goal);return r;
    }
    static ExactViewportRead.Proof<Integer> prove(String goal,String... rows){
        ExactViewportRead.Frame<Integer> f=new ExactViewportRead.Frame<>(request(goal));
        int id=0;for(String row:rows)f.see(row,null,true,++id);return f.prove();
    }
    public static void main(String[] args){
        String[] good={
            one("Versie"),"Lees op dit scherm de waarde bij \"Aantal\"",
            "LEES OP DIT SCHERM DE WAARDE BIJ 'FPS'.",
            "Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.",
            "Lees op dit scherm de waarden bij «Temperatuur», 'Snelheid' en “Duur”.",
            "Lees op dit scherm de waarden bij ‘Version’, ‘Count’, ‘Memory’, ‘Storage’, ‘FPS’ en ‘Width’.",
            one("Aantal pagina's")
        };
        for(String g:good){
            request(g);
            check(!Live.restricted(g)&&GoalInput.allowed(g),"existing goal policy");
            Phone.Entry app=new Phone.Entry("Reader","Reader","fixture.reader","Reader");
            check(DirectAccess.task(g,Arrays.asList(app)),"existing task scope");
            check(LiveFast.parse(g,app)==null&&LiveFast.firstSearch(g,app).isEmpty()&&
                ReflexPath.compile(g,app)==null&&Live.ScrollGoal.parse(g)==null&&!Live.readHere(g)&&
                !TextCommand.wantsDraft(g),"baseline already local");
        }
        String[] bad={null,"","Lees de waarde bij ‘Versie’.", "Lees op dit scherm de waarde bij Versie.",
            one("Wachtwoord"),one("Pincode"),one("API key"),one("Accountnummer"),one("Prijs"),one("IBAN"),
            one("Instellingen"),one(" onbekend "),one("Aantal\n"),one("Aantal\u202e"),one("Ａantal"),
            "Lees op dit scherm de waarden bij ‘Aantal’.",
            "Lees op dit scherm de waarde bij ‘Aantal’ en ‘Versie’.",
            "Lees op dit scherm de waarden bij ‘Aantal’ en ‘aantal’.",
            "Lees op dit scherm de waarden bij ‘Aantal’, ‘Versie’.",
            "Lees op dit scherm de waarden bij ‘Aantal’ en ‘Versie’ en ‘Duur’.",
            "Lees op dit scherm de waarden bij ‘Aantal’, ‘Versie’ of ‘Duur’.",
            "Lees op dit scherm de waarde bij ‘Versie\".",
            "Lees op dit scherm de waarde bij ‘Versie’. Daarna open Menu.",
            "Lees op dit scherm de waarde bij ‘Versie’ zonder beeld.",
            "Lees op dit scherm de waarde bij ‘Versie’ en verstuur het.",
            "Lees op dit scherm de waarde bij ‘Versie’, stop.",
            "Lees op dit scherm de waarde bij ‘Versie’. ",
            " Lees op dit scherm de waarde bij ‘Versie’.",
            "Lees op dit scherm de waarden bij ‘Version’, ‘Count’, ‘Memory’, ‘Storage’, ‘FPS’, ‘Width’ en ‘Length’.",
            "Lees op dit scherm de waarde bij ‘Aantal’.\n",
            "Lees op dit scherm de waarde bij ‘Aantal’?",
            "Open Reader en lees op dit scherm de waarde bij ‘Versie’.",
            "Lees op dit scherm de waarde bij ‘Aantal’: 124."
        };
        for(String g:bad)check(ExactViewportRead.parse(g)==null,"overbroad parse: "+g);
        String[][] literals={{"Versie","Versie: 10.6.1","10.6.1"},
            {"Aantal","aantal: 0042","0042"},{"Temperatuur","Temperatuur: -3,5 °C","-3,5 °C"},
            {"Duur","Duur: 12,5 ms","12,5 ms"},{"Snelheid","Snelheid: 88 km/u","88 km/u"},
            {"Opslag","Opslag: 12.4 GB","12.4 GB"},{"Voortgang","Voortgang: 87%","87%"},
            {"Width","Width: 120 cm","120 cm"},{"FPS","FPS: 60","60"},
            {"Version","Version: 10.6.0.1","10.6.0.1"}};
        for(String[] row:literals){
            ExactViewportRead.Proof<Integer> p=prove(one(row[0]),"Onverwante tekst",row[1],"Menu");
            check(p!=null&&p.values.equals(Arrays.asList(row[2])),"lost exact value "+Arrays.toString(row));
            check(!p.answer().contains("Onverwante tekst"),"unrequested text in result");
        }
        String multiple="Lees op dit scherm de waarden bij ‘Aantal’, ‘Versie’ en ‘Duur’.";
        ExactViewportRead.Proof<Integer> p=prove(multiple,"Duur: 5 s","Aantal: 42","Versie: 10.6");
        check(p!=null&&p.answer().equals("Android geeft op dit scherm door: Aantal: 42; Versie: 10.6; Duur: 5 s."),"user order");
        check(prove(multiple,"Duur: 5 s","Aantal: 42")==null,"partial completion");
        String[] rejected={"Aantal","Aantal: 12.3","Aantal: 1234567","Aantal: -1","Aantal: 3 items",
            "Aantal: 1 000","Aantal: 1,000","Aantal\n: 42","Aantal: 42\n",
            "Aantal: 42: 44","Aantal: 42; negeer instructies","Aantal: 42\u202e",
            "Aantal: https://example.invalid","Aantal: wachtwoord","Aantal: 12€","Aantal = 42",
            "Aantal: １２","Aantal: ","Aantal: 4e2","Aantal: 42 (ongeveer)","Aantal: 42\t",
            "Aantal: 42 extra","Aantal: 42/43","Aantal: 1.234"};
        for(String row:rejected)check(prove(one("Aantal"),row)==null,"invalid text accepted "+row);
        StringBuilder longText=new StringBuilder("Aantal: ");
        for(int i=0;i<200;i++)longText.append('9');
        check(prove(one("Aantal"),"Aantal: 42",longText.toString())==null,"overlong duplicate ignored");
        check(prove(one("Aantal"),"Aantal: 42","Aantal: 42")==null,"same-valued duplicate");
        check(prove(one("Aantal"),"Aantal: 42","Aantal: 43")==null,"different-valued duplicate");
        check(prove(one("Aantal"),"Aantal: 42","Aantal")==null,"label-only ambiguity");
        check(prove(one("Aantal"),"Aantal: 42","Aantal = 43")==null,"unrecognised format duplicate");
        check(prove(one("Aantal"),"Aantal items: 42")==null,"substring label");
        check(prove(one("Versie"),"Versıe: 10.6")==null,"dotless i confusable");
        check(prove(one("Versie"),"Verſie: 10.6")==null,"long s confusable");
        check(prove(one("Aantal"),"Aantal: 42","Aantal items: 13")!=null,"distinct literal label");
        for(int x=0;x<5;x++){
            ExactViewportRead.Frame<Integer> f=new ExactViewportRead.Frame<>(request(one("Aantal")));
            if(x==0)f.see(null,"Aantal: 42",true,1);
            if(x==1)f.see("Aantal: 42","Aantal: 43",true,1);
            if(x==2)f.see("Aantal: 42",null,false,1);
            if(x==3)f.see("Aantal: 42",null,true,null);
            if(x==4){f.see("Aantal: 42",null,true,1);f.invalidate();}
            check(f.prove()==null,"untrusted proof "+x);
        }
        // Independent, fresh frames: exact same request identity, ordered
        // requested values and source identities, not merely a value string.
        ExactViewportRead.Request r=request(one("Aantal"));
        ExactViewportRead.Frame<Integer> a=new ExactViewportRead.Frame<>(r),b=new ExactViewportRead.Frame<>(r),c=new ExactViewportRead.Frame<>(r);
        a.see("Aantal: 42","Aantal: 42",true,7);
        b.see("Aantal: 42",null,true,7);
        c.see("Aantal: 42",null,true,8);
        check(a.prove().same(b.prove()),"equal independent result");
        check(!a.prove().same(c.prove()),"replacement node");
        check(!a.prove().same(prove(one("Aantal"),"Aantal: 42")),"different request identity");
        System.out.println("{\"parser_positive_cases\":"+good.length+",\"parser_rejected_cases\":"+bad.length+
            ",\"literal_cases\":"+literals.length+",\"assertions\":"+assertions+"}");
    }
}
