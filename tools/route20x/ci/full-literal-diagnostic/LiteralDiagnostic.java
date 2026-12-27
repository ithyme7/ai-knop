package nl.lokaal.aiknop;
import android.os.Build;
import android.os.SystemClock;
import android.util.Log;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;

/** Diagnostic test APK only. Fixed categories and monotonic times;
 * no goal, app identity, raw text, coordinate, image or node is logged. */
final class LiteralDiagnostic {
    private static final Set<String> CODES=new HashSet<>(Arrays.asList(
        "attempt_used",
        "scope_refused",
        "initial_proof_missing",
        "initial_fresh_refused",
        "initial_proof_accepted",
        "fresh_missing_screen",
        "fresh_window_refused",
        "fresh_scope_refused",
        "second_request_changed",
        "second_scope_refused",
        "second_screen_missing",
        "second_source_changed",
        "second_scene_changed",
        "second_fresh_refused",
        "second_run_refused",
        "second_final_scope_refused",
        "local_terminal_confirmed",
        "local_terminal_fallback",
        "terminal_scan_requested",
        "terminal_scan_proof_present",
        "terminal_scan_proof_absent",
        "window_event_unknown",
        "window_event_own",
        "window_event_target",
        "window_event_foreign",
        "target_extra_event",
        "named_action_accepted",
        "named_action_rejected",
        "passive_native_refused",
        "passive_parent_refused",
        "related_passive_seen",
        "related_not_passive",
        "terminal_page_gate_refused",
        "terminal_frame_no_proof",
        "terminal_source_refresh_refused",
        "terminal_source_recheck_refused",
        "terminal_source_verified",
        "terminal_source_exception",
        "frame_invalidated",
        "related_duplicate",
        "related_passive_refused",
        "related_source_missing",
        "related_exact_refused",
        "epoch_window_changed",
        "epoch_content_changed",
        "epoch_stop_changed"
    ));
    private static final AtomicInteger count=new AtomicInteger();
    static void mark(String code){
        if(Build.VERSION.SDK_INT!=35||!("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")||!CODES.contains(code)||count.incrementAndGet()>1024)return;
        Log.i("LiteralDiag","LD "+SystemClock.elapsedRealtimeNanos()+" "+code);
    }
    static boolean check(String code,boolean ok){if(!ok)mark(code);return ok;}
    static boolean bad(String code,boolean failed){if(failed)mark(code);return failed;}
    static boolean same(long w1,long w2,long w3,int c1,int c2,int c3,long s1,long s2,long s3){
        boolean ok=LiteralDestination.same(w1,w2,w3,c1,c2,c3,s1,s2,s3);
        if(!ok){
            if(w1<0||w1!=w2||w1!=w3)mark("epoch_window_changed");
            if(c1<0||c1!=c2||c1!=c3)mark("epoch_content_changed");
            if(s1<0||s1!=s2||s1!=s3)mark("epoch_stop_changed");
        }
        return ok;
    }
}
