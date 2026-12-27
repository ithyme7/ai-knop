package nl.lokaal.aiknop;
import java.util.*;

final class ExactPlainQuestionTest{
    private static int checks,accepted,localRuns;
    private static void check(boolean yes,String name){checks++;if(!yes)throw new AssertionError(name);}
    private static ExactViewportRead.Proof<String> evidence(ExactViewportRead.Request r,String v,boolean pair,boolean duplicate,String source){
        ExactViewportRead.Frame<String> frame=new ExactViewportRead.Frame<>(r);
        String label=r.labels.get(0);
        if(pair)frame.seePair(label,null,v,null,true,source);
        else frame.see(label+": "+v,null,true,source);
        if(duplicate)frame.see(label+": "+v,null,true,"duplicate");
        return frame.prove();
    }
    private static void label(String raw,String value){
        for(String label:new String[]{raw,raw.toUpperCase(Locale.ROOT),raw.toLowerCase(Locale.ROOT)}){
            for(String suffix:new String[]{"","?"})for(boolean after:new boolean[]{false,true}){
                String start=after?"Wat staat er bij ":"Wat staat er op dit scherm bij ";
                String end=(after?" op dit scherm":"")+suffix;
                String bare=start+label+end,quoted=start+"‘"+label+"’"+end;
                for(boolean pair:new boolean[]{false,true}){
                    ExactViewportRead.Request original=ExactViewportRead.parse(quoted,pair);
                    ExactViewportRead.Request r=ExactViewportRead.parse(bare,pair);
                    check((original==null)==(r==null),"same finite label vocabulary "+bare);
                    if(r==null)continue;
                    accepted++;
                    check(r.labels.equals(Collections.singletonList(label))&&r.nativePairs==pair,"one literal label");
                    ExactViewportRead.Proof<String> proof=evidence(r,value,pair,false,"native");
                    check(proof!=null&&proof.answer().equals("Android geeft op dit scherm door: "+label+": "+value+"."),"exact preserved value");
                    check(proof.same(evidence(r,value,pair,false,"native")),"new proof at same native source");
                    check(!proof.same(evidence(r,value,pair,false,"other")),"changed source veto");
                    check(evidence(r,value,pair,true,"native")==null,"duplicate veto");
                    check(evidence(r,"Wachtwoord: 1234",pair,false,"native")==null,"private value veto");
                    check(evidence(r,"https://example.org",pair,false,"native")==null,"nonnumeric veto");
                    check(Live.readHere(bare)==Live.readHere(quoted),"same page-question policy");
                    if(!Live.readHere(bare))continue;
                    Live.Run run=new Live.Run(bare,false,false,1000,true,true);
                    localRuns++;
                    check(run.localExactOnly&&run.task&&!run.reading&&run.scroll==null,"local-only capability");
                    check(!run.begin(run.tag(),1001),"model denied");
                    for(boolean advanced:new boolean[]{false,true})
                        check(!run.reserve(run.tag(),1001,"scene",new Live.Choice("nav","Menu","x"),advanced),"actions denied");
                    run.stop();
                    check(!run.begin(run.tag(),1002)&&run.count()==0&&run.turns()==0,"STOP and zero counters");
                }
            }
        }
    }
    public static void main(String[] args){
        for(String label:new String[]{"Versie","App-versie","Buildversie","Version","App version","Build version"})label(label,"10.6.1");
        for(String label:new String[]{"Aantal","Aantal items","Aantal resultaten","Aantal pagina's","Aantal stappen","Count","Item count","Result count","Page count","Step count"})label(label,"42");
        for(String label:new String[]{"Duur","Lengte","Breedte","Hoogte","Afstand","Temperatuur","Snelheid","Voortgang",
            "Bestandsgrootte","Frequentie","Framerate","FPS","Geheugen","Opslag","Duration","Length","Width","Height","Distance",
            "Temperature","Speed","Progress","File size","Frequency","Frame rate","Memory","Storage"})label(label,"42");
        String[] denied={
            "Wat staat er op dit scherm bij Naam?", "Wat staat er op dit scherm bij Wachtwoord?",
            "Wat staat er op dit scherm bij Versie en Aantal?","Wat staat er op dit scherm bij Versie, Aantal?",
            "Wat staat er op dit scherm bij ‘Versie’ en Aantal?","Wat staat er op dit scherm bij Versie en ‘Aantal’?",
            "Wat staat er op dit scherm bij Versie??","Wat staat er bij Versie op dit scherm??",
            "Wat staat er bij Versie?","Wat staat er op een ander scherm bij Versie?",
            "Wat staat er op dit scherm bij Versie en stuur het door?","Wat staat er op dit scherm bij Versie of Aantal?",
            "Wat staat er op dit scherm bij Versie: 10.6?","Wat staat er op dit scherm bij Versie.?",
            "Wat staat er op dit scherm bij  Versie?","Wat staat er op dit scherm bij Versie ?",
            "Wat staat er op dit scherm bij Versie\u200b?","Wat staat er op dit scherm bij Versie\n?",
            "Wat staat er op dit scherm bij Versie (schat)?","Wat staat er op dit scherm bij Versie en klik Menu?",
            "Wat staat er bij Versie op dit scherm, daarna open Menu?","Wat staat er op dit scherm bij Versie op dit scherm?",
            "Wat staat er op dit scherm bij ‘Versie?","Wat staat er op dit scherm bij Versie’?",
            "Lees op dit scherm de waarde bij Versie.","Geef op dit scherm de waarde bij Versie.",
            "Wat staat er op dit scherm bij App  version?","Wat staat er op dit scherm bij Versie? ",
            " Wat staat er op dit scherm bij Versie?"
        };
        for(String goal:denied){
            for(boolean pair:new boolean[]{false,true})check(ExactViewportRead.parse(goal,pair)==null,"not broadened "+goal);
            boolean deniedRun=false;
            try{new Live.Run(goal,false,false,1000,true,true);}catch(IllegalArgumentException expected){deniedRun=true;}
            check(deniedRun,"no local-only run for rejected form");
        }
        check(accepted>0&&localRuns>0,"positive coverage");
        System.out.println("{\"plain_question_controls\":"+checks+",\"accepted_forms\":"+accepted+",\"local_only_runs\":"+localRuns+"}");
    }
}
