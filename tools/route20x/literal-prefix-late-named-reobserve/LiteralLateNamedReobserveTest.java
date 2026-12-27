package nl.lokaal.aiknop;

/** Exhaustive boolean budget policy: no action on a direct target, missing
 * session, no original recovery use, already spent late budget, or non-exact
 * target. All actual epoch, time and fingerprint ticket checks are unchanged
 * and remain tested by LiteralPrefixReobserveTest.
 */
final class LiteralLateNamedReobserveTest {
    public static void main(String[] args){
        int checked=0;
        for(int mask=0;mask<16;mask++){
            boolean used=(mask&1)!=0,late=(mask&2)!=0,session=(mask&4)!=0,exact=(mask&8)!=0;
            for(int actions:new int[]{-1,0,1,2,Integer.MAX_VALUE}){
                boolean expected=mask==13&&actions>0;
                if(LiteralPrefixReobserve.lateNamedBudget(used,late,session,actions,exact)!=expected)
                    throw new AssertionError("late budget "+mask+" "+actions);
                checked++;
            }
        }
        // The extra budget is consumed on issuance, not on successful proof.
        if(!LiteralPrefixReobserve.lateNamedBudget(true,false,true,1,true)||
            LiteralPrefixReobserve.lateNamedBudget(true,true,true,1,true))
            throw new AssertionError("one-use budget");
        checked+=2;
        System.out.println("late named reobserve controls "+checked);
    }
}
