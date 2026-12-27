package nl.lokaal.aiknop;
final class LiteralDirectReviewRevealTest {
    public static void main(String[] args){
        int n=0;
        for(int actions:new int[]{Integer.MIN_VALUE,-1,0,1,2,3,4,5,100,Integer.MAX_VALUE}){
            for(int mask=0;mask<8;mask++){
                boolean calm=(mask&1)!=0,exact=(mask&2)!=0,fresh=(mask&4)!=0;
                boolean expected=!calm&&actions==0&&exact&&fresh;
                if(LiteralNamedReview.earlyPresentation(calm,actions,exact,fresh)!=expected)
                    throw new AssertionError("incorrect direct review presentation "+actions+" "+mask);
                n++;
            }
        }
        if(LiteralNamedReview.DIRECT_REVEAL_MS!=60||LiteralNamedReview.NORMAL_REVEAL_MS!=350)throw new AssertionError("review timing changed");
        System.out.println("Literal direct review reveal controls: "+(n+1));
    }
}
