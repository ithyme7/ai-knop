package nl.lokaal.aiknop;
import java.util.Locale;
final class ExactCommandRunTest {
    private static int checks;
    private static void check(boolean yes){checks++;if(!yes)throw new AssertionError("command guard "+checks);}
    private static Live.Run create(String goal,boolean watch,boolean vision,boolean assisted,boolean only,boolean command){
        try{return new Live.Run(goal,watch,vision,1000,assisted,only,command);}catch(IllegalArgumentException refused){return null;}
    }
    public static void main(String[] args){
        String[] commands={"Lees op dit scherm de waarde bij ‘Versie’.","Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.",
            "Geef op dit scherm de waarde bij ‘Aantal’.","Geef op dit scherm de waarden bij ‘Duur’ en ‘Temperatuur’."};
        String[] types={"nav","named","mark","scroll","app","back","input","search","write","compose","review"};
        String[] labels={"Menu","Collecties","Versie","Omlaag","Routeproef Atlas","Terug","Aantal","Zoeken","Leeg tekstveld","Tekst","Bevestigen"};
        for(String literal:commands)for(String goal:new String[]{literal,literal.toUpperCase(Locale.ROOT),literal.substring(0,literal.length()-1)}){
            check(ExactViewportRead.explicitCommand(goal)&&!Live.readHere(goal));
            check(create(goal,false,false,true,true,false)==null); // old constructor stays unchanged
            Live.Run defaultRun=create(goal,false,false,true,false,false);
            check(defaultRun!=null&&!defaultRun.localExactOnly);
            for(int flags=0;flags<32;flags++){
                boolean watch=(flags&1)!=0,vision=(flags&2)!=0,assisted=(flags&4)!=0,only=(flags&8)!=0,command=(flags&16)!=0;
                Live.Run r=create(goal,watch,vision,assisted,only,command);
                boolean allowed=command?only&&!watch&&!vision&&assisted:!only;
                check((r!=null)==allowed);
                if(r==null||!r.localExactOnly)continue;
                check(r.task&&!r.reading&&!r.vision&&!r.readPage&&r.scroll==null);
                for(int time=1001;time<1018;time++)for(int tag=r.tag()-1;tag<=r.tag()+1;tag++){
                    check(!r.begin(tag,time));
                    for(int i=0;i<types.length;i++){
                        Live.Choice c=new Live.Choice(types[i],labels[i],"identity-"+i);
                        check(!r.reserve(tag,time,"screen",c,false)&&!r.reserve(tag,time,"screen",c,true));
                    }
                    check(r.turns()==0&&r.count()==0);
                }
                r.stop();check(!r.begin(r.tag(),1050));check(!r.reserve(r.tag(),1050,"screen",new Live.Choice("nav","Menu","x"),true));
            }
        }
        String[] rejected={"Wat staat er op dit scherm bij ‘Versie’?","Lees dit scherm.","Lees op dit scherm de waarde bij ‘Wachtwoord’.",
            "Lees op dit scherm de waarde bij Versie.","Lees op dit scherm de waarden bij ‘Versie’.",
            "Geef op dit scherm de waarde bij ‘Versie’. Tik daarna op Menu.","Geef op het vorige scherm de waarde bij ‘Versie’.",
            " Lees op dit scherm de waarde bij ‘Versie’.","Lees op dit scherm de waarde bij ‘Versie’. ",
            "Lees op dit scherm de waarden bij ‘Versie’ en ‘versie’.","Open Menu","Lees op dit scherm de waarde bij ‘Versie’ en ‘Aantal’."};
        for(String goal:rejected){
            check(!ExactViewportRead.explicitCommand(goal));check(create(goal,false,false,true,true,true)==null);
        }
        String q=rejected[0];check(create(q,false,false,true,true,false)!=null);
        check(!ExactViewportRead.explicitCommand(null));check(!ExactViewportRead.explicitCommand(new String(new char[351]).replace('\0','x')));
        System.out.println("{\"exact_command_run_controls\":"+checks+",\"model_turns\":0,\"native_actions\":0}");
    }
}
