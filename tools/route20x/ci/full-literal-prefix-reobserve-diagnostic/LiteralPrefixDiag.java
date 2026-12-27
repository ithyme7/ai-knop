package nl.lokaal.aiknop;
import android.os.Build;
import android.os.SystemClock;
import android.util.Log;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;
/** Isolated diagnostic only. Fixed categories, no raw goal, labels, position or digest. */
final class LiteralPrefixDiag {
    private static final Set<String> CODES=new HashSet<>(Arrays.asList(
        "session_rejected",
        "session_aborted",
        "observe_context_refused",
        "observe_shape_refused",
        "observe_epoch_refused",
        "begin_refused",
        "begin_ok",
        "memory_observe_refused",
        "memory_observe_ok",
        "no_cached_offer",
        "cached_offer",
        "offer_sent_to_original_dispatch",
        "preflight_refused",
        "claim_refused",
        "claim_ok",
        "preflight_ready",
        "receipt_refused",
        "named_receipt_ok",
        "named_receipt_refused",
        "training_receipt_ok",
        "replay_receipt_ok",
        "structural_receipt_refused",
        "publish_ok",
        "publish_refused",
        "native_node_guard",
        "native_click_refused",
        "native_exception",
        "shape_refused",
        "shape_ok",
        "native_foreign",
        "native_invisible",
        "shape_tree_guard",
        "shape_container_guard",
        "shape_leaf_guard",
        "shape_heading_guard",
        "shape_button_guard",
        "shape_finish_guard",
        "scene_missing",
        "scene_unsafe_window",
        "scene_unsafe_content",
        "scene_window_epoch",
        "scene_content_epoch",
        "scene_stop_epoch",
        "scene_root_or_scope",
        "context_policy_or_link",
        "context_task_scope",
        "context_identity",
        "offer_resolution_refused",
        "offer_button_or_scope_refused",
        "offer_permission_refused",
        "preflight_offer_refused",
        "preflight_action_class_refused",
        "preflight_recheck_refused",
        "publish_no_session_or_named",
        "publish_scope_refused",
        "refresh_aborted_session",
        "preflight_context",
        "preflight_scene",
        "preflight_before_missing",
        "preflight_changed_shape",
        "preflight_changed_key",
        "preflight_changed_window",
        "preflight_choice_or_grant",
        "preflight_changed_hit",
        "preflight_duplicate",
        "shape_leaf_flags",
        "shape_leaf_children",
        "shape_leaf_text",
        "shape_leaf_description",
        "shape_finish_invalid",
        "shape_finish_unsafe",
        "shape_finish_incomplete",
        "shape_finish_headings",
        "shape_finish_buttons",
        "reobserve_ticket_refused",
        "reobserve_scheduled",
        "reobserve_start_refused",
        "reobserve_scan_started",
        "reobserve_accepted",
        "reobserve_scan_refused"
    ));
    private static final AtomicInteger count=new AtomicInteger();
    static void mark(String code){
        if(Build.VERSION.SDK_INT!=35||!("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")||!CODES.contains(code)||count.incrementAndGet()>2048)return;
        Log.i("LiteralPrefixDiag","LP "+SystemClock.elapsedRealtimeNanos()+" "+code);
    }
}
