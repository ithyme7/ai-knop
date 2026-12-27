package nl.lokaal.aiknop;
public final class CombinedLaneTest {
    private static int checked;
    private static void require(boolean value){checked++;if(!value)throw new AssertionError("case "+checked);}
    public static void main(String[] args){
        require(CombinedLane.entry(false,false)==CombinedLane.ORDINARY);
        require(CombinedLane.entry(true,false)==CombinedLane.EXACT);
        require(CombinedLane.entry(false,true)==CombinedLane.NAVIGATION);
        require(CombinedLane.entry(true,true)==CombinedLane.REFUSE);
        for(int mask=0;mask<8;mask++){
            boolean local=(mask&1)!=0,exact=(mask&2)!=0,nav=(mask&4)!=0;
            boolean expected=!(local&&nav)&&!(!local&&exact);
            require(CombinedLane.scan(local,exact,nav)==expected);
        }
        System.out.println("CombinedLane truth table: "+checked+" checks");
    }
}
