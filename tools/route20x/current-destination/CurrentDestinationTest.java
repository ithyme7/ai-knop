package nl.lokaal.aiknop;

/** Pure lexical, duplicate, independent-frame and stale-event controls.
 * Android node identity and native timing are outside this JVM test. */
final class CurrentDestinationTest {
    private static int checks;
    private static void check(boolean ok,String label){checks++;if(!ok)throw new AssertionError(label);}
    private static CurrentDestination.Proof<String> proof(CurrentDestination.Request r,String text,String desc,boolean eligible,String source){
        CurrentDestination.Frame<String> f=new CurrentDestination.Frame<>(r);
        f.see(text,desc,eligible,source);return f.prove();
    }
    public static void main(String[] args){
        for(String name:new String[]{"Bibliotheek","Collecties","Overzicht"}){
            for(String verb:new String[]{"Ga naar ","Navigeer naar "})
                for(String end:new String[]{"",".","!"}){
                    CurrentDestination.Request r=CurrentDestination.parse(verb+name+end);
                    check(r!=null&&name.equals(r.title),"closed destination "+verb+name+end);
                }
        }
        for(String goal:new String[]{null,""," Ga naar Collecties","Ga naar Collecties ","Open Collecties","Tik op Collecties",
            "Ga naar Collecties en daarna Bibliotheek","Open Atlas, daarna navigeer naar Collecties","Ga niet naar Collecties",
            "Ga naar Collecties?","Ga naar Instellingen","Ga naar Menu","Ga naar Proefknop","Ga naar Afspelen",
            "Ga naar Collecties en betaal","Ga naar Bibliotheek; stop","Ga naar privé","Ga naar 123","Ga naar Collecties\n",
            "Ga naar ‘Collecties’","Ga naar Collecties/Overzicht"}){
            check(CurrentDestination.parse(goal)==null,"reject "+goal);
        }
        CurrentDestination.Request r=CurrentDestination.parse("Ga naar Collecties.");
        CurrentDestination.Proof<String> a=proof(r,"Collecties",null,true,"row/1");
        check(a!=null&&a.same(proof(r,"Collecties","Collecties",true,"row/1")),"independent source");
        check(!a.same(a)&&!a.same(null),"not same proof");
        check(!a.same(proof(r,"Collecties",null,true,"row/2")),"changed source");
        check(!a.same(proof(CurrentDestination.parse("Ga naar Collecties."),"Collecties",null,true,"row/1")),"new request");
        check(proof(r,null,"Collecties",true,"row/1")==null,"description only");
        check(proof(r,"Collecties","Help",true,"row/1")==null,"conflicting description");
        check(proof(r," Collecties",null,true,"row/1")==null,"changed text");
        for(int mask=0;mask<64;mask++){
            CurrentDestination.Frame<String> f=new CurrentDestination.Frame<>(r);
            boolean valid=(mask&1)!=0,source=(mask&2)!=0,dup=(mask&4)!=0,desc=(mask&8)!=0,match=(mask&16)!=0,extra=(mask&32)!=0;
            f.see(match?"Collecties":"Help",desc?"Details":null,valid,source?"row/1":null);
            if(dup)f.see("Collecties",null,true,"row/2");
            if(extra)f.see("Overzicht",null,true,"row/3");
            boolean expected=match&&valid&&source&&!desc&&!dup||!match&&dup;
            check((f.prove()!=null)==expected,"candidate "+mask);
        }
        for(int first=-1;first<11;first++)for(int current=-1;current<11;current++)for(int second=-1;second<11;second++){
            check(CurrentDestination.sameEvents(first,current,second)==(first>=0&&first==current&&first==second),"event generation");
        }
        System.out.println("{\"current_destination_controls\":"+checks+"}");
    }
}
