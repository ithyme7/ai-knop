package nl.lokaal.aiknop;
import android.os.Build;
import android.os.SystemClock;
import android.util.Log;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicInteger;
/** Only fixed categories and elapsed-realtime clock on owned API35 synthetic AVD. */
final class PreviewClockDiag {
    private static final Set<String> CODES=new HashSet<>(Arrays.asList(
        "submit_enter","literal_selected","catalog_begin","catalog_ready","arm_begin",
        "arm_ready","literal_begin","run_start","run_stop","result_card_begin","result_card_ready","nonpreview",
        "preview_start","preview_prefix_preflight","preview_named_dispatch","preview_review_presentation",
        "preview_approved_dispatch","preview_action_dispatch","preview_point_display","preview_fresh_preflight",
        "preview_relocation","preview_result_preview"));
    private static final AtomicInteger count=new AtomicInteger();
    static void mark(String code){
        if(Build.VERSION.SDK_INT!=35||!("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")||!CODES.contains(code)||count.incrementAndGet()>8192)return;
        Log.i("PreviewClockDiag","PC "+SystemClock.elapsedRealtimeNanos()+" "+code);
    }
}
