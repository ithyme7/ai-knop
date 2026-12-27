package nl.lokaal.aiknop;

/** A bounded retry policy, independent of Android events. Rechecks do not
 * imply a successful observation; callers must discard partial snapshots. */
final class PartialRecovery {
    private static final int[] BACKOFF={85,185,390,680,1060,1550};
    static int limit(int cause){
        return cause==RunSignals.PART_SIZE||cause==RunSignals.PART_TIME?2:BACKOFF.length;
    }
    static int delay(int priorFailures){return BACKOFF[priorFailures];}
    static boolean retain(int cause,int priorFailures,boolean sameScope,boolean unissued){
        return sameScope&&unissued&&priorFailures<2&&
            (cause==RunSignals.PART_NULL||cause==RunSignals.PART_CHANGED);
    }
}
