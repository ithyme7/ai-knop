package nl.lokaal.aiknop;

/** Exhaustive pure admission and bounded time checks; no device claim. */
final class ExactComposerHandoffTest {
    private static int checks;
    private static void check(boolean yes,String name){checks++;if(!yes)throw new AssertionError(name);}
    private static boolean bit(int mask,int shift){return (mask&(1<<shift))!=0;}
    public static void main(String[] args){
        for(int mask=0;mask<16;mask++){
            boolean valid=bit(mask,0),present=bit(mask,1),foreground=bit(mask,2),foreign=bit(mask,3);
            int expected=valid&&present&&!foreign?(foreground?1:0):-1;
            check(ExactComposerHandoff.foreground(valid,present,foreground,foreign)==expected,"closed foreground");
        }
        for(int mask=0;mask<256;mask++){
            int generation=bit(mask,0)?42:43;
            long epoch=bit(mask,1)?71:72;
            check(ExactComposerHandoff.current(42,generation,71,epoch,bit(mask,2),bit(mask,3),bit(mask,4),
                    bit(mask,5),!bit(mask,6),bit(mask,7))==(mask==255),"ticket STOP and original pin");
        }
        for(long started:new long[]{0,1,100,100000,Long.MAX_VALUE-300}){
            for(int offset=-5;offset<=250;offset++){
                long now=started+offset;
                check(ExactComposerHandoff.inTime(started,now)==(offset>=0&&offset<=240),"monotonic bound");
                for(int retries=-1;retries<5;retries++){
                    long expected=offset>=0&&offset<=220&&retries>=0&&retries<3?Math.min(40,240-offset):0;
                    check(ExactComposerHandoff.delay(retries,started,now)==expected,"bounded retries");
                }
            }
        }
        check(!ExactComposerHandoff.inTime(-1,Long.MAX_VALUE),"missing start");
        check(!ExactComposerHandoff.inTime(Long.MAX_VALUE,Long.MIN_VALUE),"clock regression");
        check(ExactComposerHandoff.delay(0,Long.MAX_VALUE,Long.MAX_VALUE)==40,"maximum timestamp");
        // The real STOP gate changes ownership before any queued callback.
        StopGate stop=new StopGate();long epoch=stop.epoch();
        check(ExactComposerHandoff.current(7,7,epoch,stop.epoch(),true,true,true,true,false,true),"owned");
        stop.pressed(1000);
        check(!ExactComposerHandoff.current(7,7,epoch,stop.epoch(),true,true,true,true,false,true),"real STOP invalidated");
        System.out.println("{\"composer_handoff_controls\":"+checks+",\"physical_device_runs\":0}");
    }
}
