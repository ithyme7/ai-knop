package nl.lokaal.aiknop;
import android.os.Build;
import android.os.SystemClock;
import android.util.Log;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;
/** Owned synthetic emulator diagnostic only. Closed category + monotonic clock. */
final class RouteStateDiag {
    private static final Set<String> CODES=new HashSet<>(Arrays.asList(
        "initial_dirty",
        "initial_fresh",
        "memory_begin",
        "memory_claim_accepted",
        "memory_claim_refused",
        "memory_clock_reset",
        "memory_entry_erased",
        "memory_guard_expired",
        "memory_guard_owner",
        "memory_guard_run",
        "memory_guard_scope",
        "memory_initial_entry_miss",
        "memory_initial_replay",
        "memory_initial_scene_miss",
        "memory_named_accepted",
        "memory_named_refused",
        "memory_offer",
        "memory_publish_refused",
        "memory_published",
        "memory_receipt_accepted",
        "memory_receipt_refused",
        "memory_revoked",
        "memory_scene_invalid",
        "memory_scope_reset",
        "memory_transition_invalid",
        "memory_transition_mismatch",
        "memory_transition_seen",
        "memory_ttl_pruned",
        "memory_unexpected_scene",
        "prefix_agent_abort",
        "prefix_agent_reject",
        "prefix_context_link_reset",
        "prefix_context_policy_reset",
        "prefix_context_scope_reset",
        "prefix_context_settings_reset",
        "prefix_observe_context_missing",
        "prefix_observe_epoch_stale",
        "prefix_observe_late_start",
        "prefix_observe_shape_missing",
        "prefix_proposal_fresh_refused",
        "prefix_proposal_policy_refused",
        "prefix_proposal_selection_refused",
        "prefix_receipt_guard_refused",
        "prefix_reobserve_complete",
        "prefix_reobserve_complete_refused",
        "prefix_reobserve_scheduled",
        "prefix_reobserve_start_refused",
        "prefix_terminal_guard_refused",
        "prefix_terminal_no_session",
        "prefix_terminal_publish_call",
        "replacement_cancelled",
        "replacement_event_refused",
        "replacement_guard_refused",
        "replacement_initial",
        "replacement_refresh_cancelled",
        "replacement_resumed",
        "replacement_root_refused",
        "replacement_scheduled",
        "replacement_second",
        "replacement_second_refused",
        "replacement_stale",
        "replacement_ticket_refused",
        "second_content_epoch",
        "second_missing",
        "second_no_proof",
        "second_other_refusal",
        "second_window_epoch",
        "terminal_fallback",
        "terminal_initial_guard",
        "terminal_no_proof",
        "terminal_verified_after_replacement",
        "terminal_verified_without_replacement",
        "ticket_content_epoch",
        "ticket_motion_refused",
        "ticket_queue_expired",
        "ticket_scope_refused",
        "ticket_unsafe_epoch",
        "ticket_window_epoch"));
    private static final AtomicInteger count=new AtomicInteger();
    static void mark(String code){
        if(Build.VERSION.SDK_INT!=35||!("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")||!CODES.contains(code)||count.incrementAndGet()>4096)return;
        Log.i("RouteStateDiag","RS "+SystemClock.elapsedRealtimeNanos()+" "+code);
    }
}
