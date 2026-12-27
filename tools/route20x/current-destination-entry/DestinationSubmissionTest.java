package nl.lokaal.aiknop;

/** Pure current-window grammar and lease checks, not Android proof. */
final class DestinationSubmissionTest {
    private static int checks;
    private static void check(boolean ok,String label){checks++;if(!ok)throw new AssertionError(label);}
    public static void main(String[] args){
        for(String name:new String[]{"Bibliotheek","Collecties","Overzicht"}){
            for(String verb:new String[]{"Ga naar ","Navigeer naar "})
                for(String article:new String[]{"","de ","het "})
                    for(String end:new String[]{"",".","!"}){
                        String goal=verb+article+name+" op dit scherm"+end;
                        CurrentDestination.Request explicit=CurrentDestination.explicit(goal);
                        check(explicit!=null&&name.equals(explicit.title),"explicit "+goal);
                        CurrentDestination.Request parse=CurrentDestination.parse(goal);
                        check(parse!=null&&name.equals(parse.title),"proof "+goal);
                        check(CurrentDestination.explicit(verb+article+name+end)==null,"bare destination not entry");
                    }
        }
        for(String goal:new String[]{null,""," Ga naar Collecties op dit scherm","Ga naar Collecties op dit scherm ",
            "Ga naar Collecties op dit scherm?","Ga naar Collecties op dit scherm en betaal",
            "Ga naar Collecties op dit scherm; stop","Ga naar Collecties in deze app","Ga naar Collecties",
            "Open Collecties op dit scherm","Tik op Collecties op dit scherm","Ga niet naar Collecties op dit scherm",
            "Ga naar Instellingen op dit scherm","Ga naar Menu op dit scherm","Ga naar Collecties op dit scherm\n",
            "Ga naar Collecties op dit scherm op dit scherm","Ga naar Collecties op dat scherm",
            "Ga naar Collecties op dit scherm. Daarna Bibliotheek","Ga naar Collecties op dit scherm zonder te klikken",
            "Ga naar Collecties\nop dit scherm","Ga naar Collecties en Bibliotheek op dit scherm"}){
            check(CurrentDestination.explicit(goal)==null,"reject "+goal);
        }
        for(int mask=0;mask<256;mask++){
            boolean command=(mask&1)!=0,raw=(mask&2)!=0,direct=(mask&4)!=0,link=(mask&8)!=0,
                ready=(mask&16)!=0,write=(mask&32)!=0,active=(mask&64)!=0,closing=(mask&128)!=0;
            check(DestinationSubmissionGate.fresh(command,raw,direct,link,ready,write,active,closing)==(mask==63),"fresh mask "+mask);
        }
        for(int expected=-1;expected<10;expected++)
            for(int actual=-1;actual<10;actual++)
                for(int mask=0;mask<8;mask++){
                    boolean ready=(mask&1)!=0,direct=(mask&2)!=0,same=(mask&4)!=0;
                    check(DestinationSubmissionGate.same(ready,direct,expected,actual,same)==(mask==7&&expected>=0&&expected==actual),"window guard");
                }
        System.out.println("{\"destination_submission_controls\":"+checks+"}");
    }
}
