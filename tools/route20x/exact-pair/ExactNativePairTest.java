package nl.lokaal.aiknop;

/** Pure lexical/duplicate/source checks. Android relationship and full-tree
 * membership must be tested separately on native fixtures. */
final class ExactNativePairTest {
    private static int checks;
    private static void check(boolean ok,String name){checks++;if(!ok)throw new AssertionError(name);}
    private static final String GOAL="Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.";
    private static ExactViewportRead.Frame<String> frame(ExactViewportRead.Request r){
        return new ExactViewportRead.Frame<>(r);
    }
    private static ExactViewportRead.Proof<String> proof(ExactViewportRead.Request r,String version,String first,String count,String second){
        ExactViewportRead.Frame<String> f=frame(r);
        f.seePair("Versie",null,version,null,true,first);
        f.seePair("Aantal","Aantal",count,count,true,second);
        return f.prove();
    }
    public static void main(String[] args){
        ExactViewportRead.Request r=ExactViewportRead.parse(GOAL,true),off=ExactViewportRead.parse(GOAL);
        check(r!=null&&r.nativePairs&&off!=null&&!off.nativePairs,"constructor default off");
        check(off.bareLabel("Versie",null)==-1,"off label");
        check(off.pairValue(0,"Versie",null,"10.6.1",null)==null,"off value");
        check(proof(off,"10.6.1","v/a","3341","c/b")==null,"off proof");
        ExactViewportRead.Proof<String> ok=proof(r,"10.6.1","v/a","3341","c/b");
        check(ok!=null&&"Android geeft op dit scherm door: Versie: 10.6.1; Aantal: 3341.".equals(ok.answer()),"literal pair result");
        check(ok.same(proof(r,"10.6.1","v/a","3341","c/b")),"independent equivalent");
        check(!ok.same(proof(r,"10.6.2","v/a","3341","c/b")),"changed value");
        check(!ok.same(proof(r,"10.6.1","v/a-new","3341","c/b")),"changed source");
        check(!ok.same(proof(ExactViewportRead.parse(GOAL,true),"10.6.1","v/a","3341","c/b")),"changed request");
        ExactViewportRead.Frame<String> f=frame(r);
        f.seePair("Versie",null,"10.6.1",null,true,"v/a");
        f.see("Aantal: 3341",null,true,"c");
        check(f.prove()!=null,"mixed native and literal");
        for(boolean first:new boolean[]{false,true}){
            f=frame(r);
            if(first)f.see("Versie: 10.6.1",null,true,"v");
            f.seePair("Versie",null,"10.6.1",null,true,"v/a");
            if(!first)f.see("Versie: 10.6.1",null,true,"v");
            f.seePair("Aantal",null,"3341",null,true,"c/b");
            check(f.prove()==null,"mixed duplicate");
        }
        f=frame(r);
        f.seePair("Versie",null,"10.6.1",null,true,"v/a");
        f.seePair("Versie",null,"10.6.1",null,true,"v2/a2");
        f.seePair("Aantal",null,"3341",null,true,"c/b");
        check(f.prove()==null,"pair duplicate");
        for(String bad:new String[]{"", "  Versie","Versie ","Versie:","App-versie","versie 1","Wachtwoord","Versie\n","Versie\u200b"}){
            check(r.bareLabel(bad,null)==-1,"not bare label");
        }
        for(String bad:new String[]{""," 10.6.1","10.6.1 ","10.6.1.2.3","10.6.1-beta","1:2","123456789","https://example.org","Wachtwoord: 1234","1\n2"}){
            check(r.pairValue(0,"Versie",null,bad,null)==null,"invalid version");
        }
        for(String bad:new String[]{"","-1","1.2","1.234","10 items","1234567"," 1","1 2","€ 1","12:00"}){
            check(r.pairValue(1,"Aantal",null,bad,null)==null,"invalid count");
        }
        for(String bad:new String[]{"Ander label","Versie: 10.6.1","Versie ","Wachtwoord","10.6.1"}){
            check(r.pairValue(0,"Versie",bad,"10.6.1",null)==null,"label description differs");
        }
        for(String bad:new String[]{"Ander label","10.6.2","10.6.1 ","Wachtwoord","Versie: 10.6.1"}){
            check(r.pairValue(0,"Versie",null,"10.6.1",bad)==null,"value description differs");
        }
        for(boolean eligible:new boolean[]{false,true})for(String source:new String[]{null,"v/a"}){
            f=frame(r);f.seePair("Versie",null,"10.6.1",null,eligible,source);
            f.seePair("Aantal",null,"3341",null,true,"c/b");
            check((f.prove()!=null)==(eligible&&source!=null),"source gate");
        }
        for(int i=1;i<=200;i++){
            String version="10.6."+i,count=""+(i*7);
            ExactViewportRead.Proof<String> p=proof(r,version,"v/a",count,"c/b");
            check(p!=null,"positive pair");
            check(p.same(proof(r,version,"v/a",count,"c/b")),"repeat proof");
            check(!p.same(proof(r,version,"v/a",count+"1","c/b")),"changed count");
            check(!p.same(proof(r,version,"v/a",count,"c/other")),"changed identity");
            f=frame(r);f.seePair("Versie",null,version,null,true,"v/a");f.invalidate();
            f.seePair("Aantal",null,count,null,true,"c/b");
            check(f.prove()==null,"privacy/frame invalidation");
        }
        System.out.println("{\"native_pair_lexical_and_proof_controls\":"+checks+"}");
    }
}
