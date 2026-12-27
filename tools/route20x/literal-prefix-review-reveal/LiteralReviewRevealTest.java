package nl.lokaal.aiknop;
final class LiteralReviewRevealTest {
    public static void main(String[] args){
        int n=0;
        for(int mask=0;mask<8;mask++){
            boolean calm=(mask&1)!=0,exact=(mask&2)!=0,fresh=(mask&4)!=0;
            int expected=calm?720:exact&&fresh?60:350;
            int actual=LiteralNamedReview.presentationDelay(calm,exact,fresh);
            if(actual!=expected)throw new AssertionError("incorrect review presentation "+mask);
            n++;
        }
        // Displaying a card cannot mint or consume any approval ticket:
        // the method has only three booleans and returns milliseconds.
        if(LiteralNamedReview.EXACT_REVEAL_MS!=60)throw new AssertionError("early preview delay");
        System.out.println("Literal review reveal controls: "+(n+1));
    }
}
