package nl.lokaal.aiknop;

final class ExactPrivateNoticeTest {
    private static int checks;
    private static boolean bit(int m,int b){return (m&(1<<b))!=0;}
    private static void check(boolean yes,String name){checks++;if(!yes)throw new AssertionError(name);}
    public static void main(String[] args){
        for(int mask=0;mask<32;mask++)for(int actions=-1;actions<=2;actions++)for(int turns=-1;turns<=2;turns++){
            boolean expected=mask==31&&actions==0&&turns==0;
            check(ExactPrivateNotice.allowed(bit(mask,0),bit(mask,1),bit(mask,2),!bit(mask,3),!bit(mask,4),actions,turns)==expected,
                "only actual unshared local text refusal");
        }
        for(int mask=0;mask<128;mask++){
            check(ExactPrivateNotice.cancelled(bit(mask,0),!bit(mask,1),bit(mask,2),bit(mask,3),!bit(mask,4),!bit(mask,5),bit(mask,6))==(mask==127),
                "complete cancellation required");
        }
        check(ExactPrivateNotice.TEXT.contains("gestopt")&&ExactPrivateNotice.TEXT.contains("Geen vensterbeeld"),"fixed acknowledgement");
        StopGate gate=new StopGate();gate.pressed(1000);
        check(!ExactPrivateNotice.cancelled(true,false,true,gate.ready(1001),false,false,true),"STOP cooldown");
        System.out.println("{\"private_notice_controls\":"+checks+",\"physical_device_runs\":0}");
    }
}
