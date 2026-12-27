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
        "native_null",
        "native_security",
        "native_illegal_state",
        "native_illegal_argument",
        "native_unsupported",
        "native_other_exception",
        "native_read_text",
        "native_role",
        "native_node_flags",
        "native_metadata",
        "native_state",
        "native_sharing",
        "native_actions",
        "native_canonicalize",
        "native_guard_geometry",
        "native_guard_flags",
        "native_guard_metadata",
        "native_guard_state",
        "native_guard_sharing",
        "shape_leaf_flags",
        "shape_leaf_children",
        "shape_leaf_text",
        "shape_leaf_description",
        "shape_finish_invalid",
        "shape_finish_unsafe",
        "shape_finish_incomplete",
        "shape_finish_headings",
        "shape_finish_buttons"
    ));
    private static final AtomicInteger count=new AtomicInteger();
    static void mark(String code){
        if(Build.VERSION.SDK_INT!=35||!("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")||!CODES.contains(code)||count.incrementAndGet()>2048)return;
        Log.i("LiteralPrefixDiag","LP "+SystemClock.elapsedRealtimeNanos()+" "+code);
    }
}
