package nl.lokaal.aiknop;

final class LiteralReviewPresentationTest {
    private static int checks;
    private static void must(boolean ok){checks++;if(!ok)throw new AssertionError("check "+checks);}
    public static void main(String[] args){
        for(int mask=0;mask<256;mask++){
            boolean early=LiteralReviewPresentation.early((mask&1)!=0,(mask&2)!=0,(mask&4)!=0,(mask&8)!=0,
                (mask&16)!=0,(mask&32)!=0,(mask&64)!=0,(mask&128)!=0);
            must(early==(mask==255));
            must(LiteralReviewPresentation.initial(false,early)==(mask==255?35:350));
            must(LiteralReviewPresentation.initial(true,early)==720);
        }
        must(LiteralReviewPresentation.EARLY_MS+LiteralReviewPresentation.remainder()==LiteralReviewPresentation.NORMAL_MS);
        System.out.println("literal review presentation controls passed: "+checks);
    }
}
