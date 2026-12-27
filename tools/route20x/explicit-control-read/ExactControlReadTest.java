package nl.lokaal.aiknop;

final class ExactControlReadTest {
    private static int checks;
    static void must(boolean v){checks++;if(!v)throw new AssertionError("explicit control read "+checks);}
    public static void main(String[] args){
        String goal="Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.";
        for(String p:new String[]{"Bedien: ","bedien: ","BEDIEN: ","BeDiEn: "})
            must(goal.equals(ExactControlRead.inner(p+goal)));
        for(String v:new String[]{null,"","Bedien:","Bedien: ","Bedien:  "+goal," "+goal," Bedien: "+goal,
            "Bedien: "+goal+" ",goal,"Bedien "+goal,"Bedien:"+goal,"Bedien:\t"+goal,"Neem over: "+goal,
            "Bedien: "+"x".repeat(351),"Bedien: "+goal+"\n"})
            must(ExactControlRead.inner(v)==null);
        // No recursive unwrap or semantic widening: the caller's existing
        // exact grammar rejects these inner values. No grant in this helper.
        must(("Bedien: "+goal).equals(ExactControlRead.inner("Bedien: Bedien: "+goal)));
        must("Open een app.".equals(ExactControlRead.inner("Bedien: Open een app.")));
        for(int mask=0;mask<256;mask++){
            boolean gate=ExactSubmissionGate.fresh((mask&1)!=0,(mask&2)!=0,(mask&4)!=0,(mask&8)!=0,
                (mask&16)!=0,(mask&32)!=0,(mask&64)==0,(mask&128)==0);
            must(gate==(mask==255));
        }
        System.out.println("explicit control read controls passed: "+checks);
    }
}
