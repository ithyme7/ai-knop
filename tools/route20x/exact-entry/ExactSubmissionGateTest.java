package nl.lokaal.aiknop;

/** Exhaustive boolean table and representative numeric window checks. */
final class ExactSubmissionGateTest {
    public static void main(String[] args) {
        int fresh=0,accepted=0,window=0,matched=0;
        for(int bits=0;bits<256;bits++){
            boolean v=ExactSubmissionGate.fresh((bits&1)!=0,(bits&2)!=0,(bits&4)!=0,(bits&8)!=0,
                    (bits&16)!=0,(bits&32)!=0,(bits&64)!=0,(bits&128)!=0);
            if(v!=(bits==63))throw new AssertionError("fresh guard "+bits);
            fresh++;if(v)accepted++;
        }
        int[] windows={-1,0,1,7};
        for(boolean ready:new boolean[]{false,true})for(boolean direct:new boolean[]{false,true})
            for(int expected:windows)for(int actual:windows)for(boolean samePkg:new boolean[]{false,true}){
                boolean value=ExactSubmissionGate.same(ready,direct,expected,actual,samePkg);
                boolean desired=ready&&direct&&samePkg&&expected>=0&&expected==actual;
                if(value!=desired)throw new AssertionError("window guard");
                window++;if(value)matched++;
            }
        System.out.println("{\"fresh_guard_combinations\":"+fresh+",\"fresh_guard_allowed\":"+accepted
            +",\"window_guard_combinations\":"+window+",\"window_guard_allowed\":"+matched+"}");
    }
}
