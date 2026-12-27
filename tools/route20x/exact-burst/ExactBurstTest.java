package nl.lokaal.aiknop;

import java.math.BigInteger;

/** Deterministic guard, expiry and fresh-generation checks, not Android timing. */
final class ExactBurstTest {
    private static int checks;
    private static void check(boolean yes,String label){checks++;if(!yes)throw new AssertionError(label);}
    private static boolean bit(int bits,int i){return (bits&(1<<i))!=0;}
    public static void main(String[] args){
        for(int bits=0;bits<256;bits++){
            boolean accepted=ExactBurstGate.merge(bit(bits,0),bit(bits,1),bit(bits,2),bit(bits,3),
                bit(bits,4),bit(bits,5),bit(bits,6),bit(bits,7));
            check(accepted==(bits==255),"closed event admission");
            // A second notification changes generation only on admission.
            int current=7+(accepted?1:0);
            for(int frame=5;frame<=9;frame++)for(int events=11;events<=13;events++)
                check(ExactRetryGate.frame(frame,current,events,12)==(frame==current&&events==12),"fresh proof only");
            if(accepted){
                check(!ExactRetryGate.frame(7,current,12,12),"prior generation cannot confirm");
                check(!ExactBurstGate.merge(true,true,false,true,true,true,true,true),"third event refused");
                check(!ExactBurstGate.merge(true,false,true,true,true,true,true,true),"consumed ticket cannot be recreated");
            }
        }
        long[] times={Long.MIN_VALUE,-1,0,1,199,200,201,400,Long.MAX_VALUE-201,Long.MAX_VALUE-200,Long.MAX_VALUE-1,Long.MAX_VALUE};
        for(long start:times)for(long end:times){
            boolean expected=start>=0&&BigInteger.valueOf(end).subtract(BigInteger.valueOf(start)).signum()>=0&&
                BigInteger.valueOf(end).subtract(BigInteger.valueOf(start)).compareTo(BigInteger.valueOf(200))<=0;
            check(ExactBurstGate.age(start,end)==expected,"bounded monotonic timestamp");
        }
        System.out.println("{\"exact_burst_controls\":"+checks+",\"physical_device_runs\":0}");
    }
}
