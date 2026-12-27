package android.os;
/** Deterministic host-only time; no real phone timing. */
public final class SystemClock {
    public static long elapsedRealtime(){return 1000L;}
}
