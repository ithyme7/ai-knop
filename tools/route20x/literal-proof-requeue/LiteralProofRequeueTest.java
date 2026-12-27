package nl.lokaal.aiknop;

/** Exhaustive invalidation and original deadline checks for one non-action requeue. */
public final class LiteralProofRequeueTest {
    private static final Object RUN=new Object(),REQUEST=new Object(),OTHER=new Object();
    private static int checks;
    private static void check(boolean b){if(!b)throw new AssertionError("case "+checks);checks++;}
    private static boolean bit(int n,int i){return (n&(1<<i))!=0;}
    private static LiteralProofRecovery.Ticket ticket(){
        return new LiteralProofRecovery.Ticket(RUN,REQUEST,100,2,7,5,3,1,1,10,20,30,40);
    }
    private static LiteralProofRecovery.Ticket replace(LiteralProofRecovery.Ticket t,long now,long windows){
        return t.requeue(RUN,REQUEST,now,2,7,5,3,1,1,windows,20,30,40,true,true);
    }
    private static boolean take(LiteralProofRecovery.Ticket t,long now,long windows){
        return t.take(RUN,REQUEST,now,2,7,5,3,1,1,windows,20,30,40,true,true);
    }
    public static void main(String[] args){
        for(int n=0;n<32768;n++){
            LiteralProofRecovery.Ticket t=ticket();
            LiteralProofRecovery.Ticket r=t.requeue(bit(n,0)?RUN:OTHER,bit(n,1)?REQUEST:OTHER,
                bit(n,2)?135:306,bit(n,3)?2:3,bit(n,4)?7:8,bit(n,5)?5:6,bit(n,6)?3:4,
                bit(n,7)?1:2,bit(n,8)?1:2,bit(n,9)?11:12,bit(n,10)?20:21,
                bit(n,11)?30:31,bit(n,12)?40:41,bit(n,13),bit(n,14));
            check((r!=null)==(n==32767));
            if(r!=null){check(!take(t,136,10));check(replace(r,170,12)==null);check(take(r,170,11));check(!take(r,170,11));}
        }
        // No-progress, changed content, multiple notifications, and an
        // earlier-than-queued time remain invalid.
        for(long w:new long[]{-1,9,10,12,Long.MAX_VALUE})check(replace(ticket(),135,w)==null);
        for(long now:new long[]{99,306,340,Long.MAX_VALUE})check(replace(ticket(),now,11)==null);
        // No deadline extension: last permitted requeue is at 305, last
        // original consumption is at 340, not 545.
        LiteralProofRecovery.Ticket last=replace(ticket(),305,11);
        check(last!=null);check(take(last,340,11));
        LiteralProofRecovery.Ticket late=replace(ticket(),305,11);
        check(late!=null);check(!take(late,341,11));
        LiteralProofRecovery.Ticket wrongEpoch=replace(ticket(),135,11);
        check(wrongEpoch!=null);check(!take(wrongEpoch,170,12));
        LiteralProofRecovery.Ticket wrongStop=replace(ticket(),135,11);
        check(wrongStop!=null);check(!wrongStop.take(RUN,REQUEST,170,3,7,5,3,1,1,11,20,30,40,true,true));
        LiteralProofRecovery.Ticket unchanged=ticket();
        check(replace(unchanged,135,10)==null);check(take(unchanged,135,10));
        check(!take(ticket(),135,11)); // unchanged strict original permit consumption
        check(replace(new LiteralProofRecovery.Ticket(null,REQUEST,100,2,7,5,3,1,1,10,20,30,40),135,11)==null);
        System.out.println("Literal proof one-requeue controls: "+checks);
    }
}
