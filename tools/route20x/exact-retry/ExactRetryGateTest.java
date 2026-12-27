package nl.lokaal.aiknop;

/** Exhaustive boolean guards and finite generation/counter cross-product.
 * Pure JVM only; actual device ownership is independently checked in CI. */
public final class ExactRetryGateTest {
    private static boolean bit(int n,int index){return (n&(1<<index))!=0;}
    private static void check(boolean value){if(!value)throw new AssertionError();}
    public static void main(String[] args){
        int event=0,resume=0,frame=0;
        for(int n=0;n<32;n++){
            check(ExactRetryGate.event(bit(n,0),bit(n,1),bit(n,2),bit(n,3),bit(n,4))==(n==31));event++;
        }
        for(int n=0;n<64;n++){
            check(ExactRetryGate.resume(bit(n,0),bit(n,1),bit(n,2),bit(n,3),bit(n,4),bit(n,5))==(n==63));resume++;
        }
        int[] values={-1,0,1,2,17,Integer.MAX_VALUE};
        for(int g:values)for(int now:values)for(int e:values)for(int current:values){
            check(ExactRetryGate.frame(g,now,e,current)==(g>=0&&e>=0&&g==now&&e==current));frame++;
        }
        check(!ExactRetryGate.frame(1,2,0,0));frame++;
        check(!ExactRetryGate.frame(2,2,1,2));frame++;
        check(!ExactRetryGate.event(true,false,true,true,true));event++;
        System.out.println("{\"event_checks\":"+event+",\"resume_checks\":"+resume+",\"frame_checks\":"+frame+"}");
    }
}
