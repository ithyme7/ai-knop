package nl.lokaal.aiknop;

/** The actual run capability must reject every model turn and action. */
final class ExactQuestionRunTest {
    private static int checks;
    private static void check(boolean yes,String name){checks++;if(!yes)throw new AssertionError(name);}
    public static void main(String[] args){
        String[] questions={
            "Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’?",
            "Wat staat er bij ‘Versie’ en ‘Aantal’ op dit scherm?"
        };
        String[] names={"nav","named","mark","scroll","app","back","input","search","write","compose","review"};
        String[] labels={"Menu","Collecties","Versie","Omlaag","Routeproef Atlas","Terug","Aantal","Zoeken","Leeg tekstveld","Tekst","Bevestigen"};
        for(String goal:questions){
            Live.Run original=new Live.Run(goal,false,false,1000,true);
            check(original.reading&&!original.localExactOnly,"ordinary page question stays guarded");
            for(int flags=0;flags<8;flags++){
                boolean watch=(flags&1)!=0,vision=(flags&2)!=0,assisted=(flags&4)!=0;
                Live.Run r=null;
                try{r=new Live.Run(goal,watch,vision,1000,assisted,true);}catch(IllegalArgumentException expected){}
                check((r!=null)==(!watch&&!vision&&assisted),"no watch/vision/unassisted capability");
                if(r==null)continue;
                check(r.localExactOnly&&r.task&&!r.reading&&!r.vision&&!r.readPage&&r.scroll==null,"local capability");
                for(int time=1001;time<1020;time++)for(int tag=r.tag()-1;tag<=r.tag()+1;tag++){
                    check(!r.begin(tag,time),"model turn denied");
                    for(int i=0;i<names.length;i++){
                        Live.Choice choice=new Live.Choice(names[i],labels[i],"identity-"+i);
                        check(!r.reserve(tag,time,"scene",choice,false),"ordinary action denied");
                        check(!r.reserve(tag,time,"scene",choice,true),"advanced action denied");
                    }
                    check(r.turns()==0&&r.count()==0,"no hidden counters");
                }
                r.stop();
                check(!r.begin(r.tag(),1030),"STOP remains sticky");
                check(!r.reserve(r.tag(),1030,"scene",new Live.Choice("nav","Menu","x"),true),"no post-stop action");
            }
        }
        String[] rejected={
          "Wat staat er op dit scherm?",
          "Wat staat er bij Versie op dit scherm?",
          "Wat staat er bij ‘Wachtwoord’ op dit scherm?",
          "Wat staat er bij ‘Versie’?",
          "Wat staat er op dit scherm bij ‘Versie’? Tik daarna op Menu.",
          "Lees op dit scherm de waarde bij ‘Versie’.",
          "Geef op dit scherm de waarde bij ‘Versie’."
        };
        for(String goal:rejected){
            boolean denied=false;
            try{new Live.Run(goal,false,false,1000,true,true);}catch(IllegalArgumentException expected){denied=true;}
            check(denied,"reject non-question or non-closed scope");
        }
        System.out.println("{\"run_capability_checks\":"+checks+",\"model_turns\":0,\"native_actions\":0}");
    }
}
