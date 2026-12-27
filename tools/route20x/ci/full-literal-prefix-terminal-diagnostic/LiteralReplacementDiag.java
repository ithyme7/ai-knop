package nl.lokaal.aiknop;
import android.os.Build;
import android.os.SystemClock;
import android.util.Log;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;

/** Diagnostic test APK only. Fixed categories, no user or app content. */
final class LiteralReplacementDiag {
    private static final Set<String> CODES=new HashSet<>(Arrays.asList(
        "replacement_initial",
        "replacement_second",
        "replacement_guard_refused",
        "replacement_second_refused",
        "replacement_event_refused",
        "replacement_scheduled",
        "replacement_stale",
        "replacement_root_refused",
        "replacement_ticket_refused",
        "replacement_resumed",
        "initial_dirty",
        "initial_fresh",
        "terminal_verified_after_replacement",
        "terminal_verified_without_replacement",
        "terminal_fallback",
        "replacement_refresh_cancelled",
        "replacement_cancelled",
        "terminal_no_proof",
        "terminal_initial_guard",
        "second_missing",
        "second_no_proof",
        "second_window_epoch",
        "second_content_epoch",
        "second_other_refusal",
        "ticket_queue_expired",
        "ticket_window_epoch",
        "ticket_content_epoch",
        "ticket_unsafe_epoch",
        "ticket_scope_refused",
        "ticket_motion_refused"
    ));
    private static final AtomicInteger count=new AtomicInteger();
    static void mark(String code){
        if(Build.VERSION.SDK_INT!=35||!("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")||!CODES.contains(code)||count.incrementAndGet()>1024)return;
        Log.i("LiteralRecoveryDiag","LR "+SystemClock.elapsedRealtimeNanos()+" "+code);
    }
}
