package nl.lokaal.aiknop;

/** Exhaustive categorical event ticket tests, no Android/device latency. */
final class HeadingRecoveryTest {
    private static int checks;
    private static void check(boolean yes,String label){checks++;if(!yes)throw new AssertionError(label);}
    public static void main(String[] args){
        for(int bits=0;bits<16;bits++){
            boolean initial=(bits&1)!=0,terminal=(bits&2)!=0,initialUsed=(bits&4)!=0,terminalUsed=(bits&8)!=0;
            for(int cd=-2;cd<=3;cd++)for(int wd=-2;wd<=3;wd++)
                for(int cr=-1;cr<=1;cr++)for(int wr=-1;wr<=1;wr++){
                    int content=17+cd;long window=19+wd;
                    int actual=RouteHeadingRecovery.select(initial,terminal,initialUsed,terminalUsed,17,content,
                        cr==0?content:cr<0?-1:content+1,19,window,wr==0?window:wr<0?-1:window+1);
                    int expected=initial&&!terminal&&!initialUsed&&cd==0&&wd==1&&wr==0?RouteHeadingRecovery.INITIAL:
                        terminal&&!initial&&!terminalUsed&&cd==1&&wd==0&&cr==0?RouteHeadingRecovery.TERMINAL:RouteHeadingRecovery.NONE;
                    check(actual==expected,"exactly one matching categorized notification");
                }
        }
        check(RouteHeadingRecovery.select(true,false,false,false,0,0,-1,Long.MAX_VALUE,Long.MIN_VALUE,Long.MIN_VALUE)==0,"window wrap");
        check(RouteHeadingRecovery.select(false,true,false,false,Integer.MAX_VALUE,Integer.MIN_VALUE,Integer.MIN_VALUE,0,0,-1)==0,"content wrap");
        check(RouteHeadingRecovery.select(true,false,false,false,-1,-1,-1,0,1,1)==0,"invalid content");
        check(RouteHeadingRecovery.select(false,true,false,false,0,1,1,-1,-1,-1)==0,"invalid window");
        for(int bits=0;bits<4;bits++)for(int before=-1;before<=32;before++)for(int after=-1;after<=32;after++){
            boolean bound=(bits&1)!=0,candidate=(bits&2)!=0;
            check(RouteHeadingRecovery.preflight(bound,candidate,before,after)==
                (!bound||!candidate||(before>0&&after==before)),"never reserve a heading replay from invalid evidence");
        }
        System.out.println("{\"heading_recovery_controls\":"+checks+"}");
    }
}
