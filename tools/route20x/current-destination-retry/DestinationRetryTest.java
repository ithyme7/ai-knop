package nl.lokaal.aiknop;

/** Guard truth tables only. Native scanner/STOP behaviour needs emulator and device. */
final class DestinationRetryTest {
    private static int checks;
    private static void check(boolean ok,String label){checks++;if(!ok)throw new AssertionError(label);}
    public static void main(String[] args){
        for(int mask=0;mask<32;mask++){
            check(DestinationRetryGate.event((mask&1)!=0,(mask&2)!=0,(mask&4)!=0,(mask&8)!=0,(mask&16)!=0)==(mask==31),"notification gate");
        }
        for(int mask=0;mask<64;mask++){
            check(DestinationRetryGate.resume((mask&1)!=0,(mask&2)!=0,(mask&4)!=0,
                    (mask&8)!=0,(mask&16)!=0,(mask&32)!=0)==(mask==63),"retry gate");
        }
        for(int a=-1;a<=5;a++)for(int b=-1;b<=5;b++)for(int c=-1;c<=5;c++)for(int d=-1;d<=5;d++){
            check(DestinationRetryGate.frame(a,b,c,d)==(a>=0&&c>=0&&a==b&&c==d),"fresh generation and content");
        }
        for(int mask=0;mask<8;mask++){
            boolean explicit=(mask&1)!=0,verified=(mask&2)!=0,checking=(mask&4)!=0;
            int expected=!explicit||verified?DestinationRetryGate.PASS:
                checking?DestinationRetryGate.REFUSE:DestinationRetryGate.VERIFY;
            check(DestinationRetryGate.completion(explicit,verified,checking)==expected,"completion guard");
        }
        System.out.println("{\"destination_retry_controls\":"+checks+"}");
    }
}
