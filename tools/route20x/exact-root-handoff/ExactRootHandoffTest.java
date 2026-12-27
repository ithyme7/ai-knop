package nl.lokaal.aiknop;

/** Exhaustive provisional handoff controls. No Android performance claim. */
final class ExactRootHandoffTest {
    private static int checks;
    private static void check(boolean yes,String label){checks++;if(!yes)throw new AssertionError(label);}
    public static void main(String[] args){
        for(int round=0;round<32;round++)for(int bits=0;bits<16;bits++){
            boolean defer=(bits&1)!=0,identityBefore=(bits&2)!=0,root=(bits&4)!=0,identityAfter=(bits&8)!=0;
            int[] ids={0},roots={0};
            boolean result=ExactRootHandoff.check(defer,()->ids[0]++==0?identityBefore:identityAfter,()->{roots[0]++;return root;});
            check(result==(identityBefore&&(defer||root&&identityAfter)),"provisional guard");
            check(roots[0]==(identityBefore&&!defer?1:0),"root call count");
            check(ids[0]==(identityBefore&&!defer&&root?2:1),"fresh identity before/after");
            // Provisional success must not substitute for the original
            // pre-run root validation. Modelled boundary is a separate call.
            int[] finalRoots={0};
            boolean enter=result&&ExactRootHandoff.check(false,()->identityBefore,()->{finalRoots[0]++;return root;});
            check(!enter||root,"no run if the required focused root fails");
            check(finalRoots[0]==(result&&identityBefore?1:0),"mandatory separate final root");
        }
        System.out.println("{\"root_handoff_controls\":"+checks+",\"physical_device_runs\":0}");
    }
}
