package nl.lokaal.aiknop;

import android.os.Build;
import android.os.SystemClock;
import android.util.Log;
import java.util.concurrent.atomic.AtomicInteger;

/** Disposable emulator only. Closed category and monotonic clock, never task text. */
final class StudyDiagnostic {
    private static final AtomicInteger count=new AtomicInteger();
    private static final boolean OWNED=Build.VERSION.SDK_INT==35&&
        ("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))&&Build.PRODUCT.startsWith("sdk");
    static void mark(String category){
        if(!OWNED||count.incrementAndGet()>512)return;
        Log.i("RouteStudyDiag","D1|"+SystemClock.elapsedRealtimeNanos()+"|"+category);
    }
    static boolean guard(boolean value,String failure){
        if(!value)mark(failure);
        return value;
    }
    static void cancel(String reason){
        if(reason==null){mark("cancel_null");return;}
        switch(reason){
            case "Oorspronkelijk scherm gewijzigd. Gestopt.":mark("cancel_original");return;
            case "Scherm gewijzigd. Gestopt.":mark("cancel_grace_root");return;
            case "Ander startscherm. Live gestopt.":mark("cancel_preview_root");return;
            case "Controleer het scherm en de koppeling.":mark("cancel_entry");return;
            case "Open eerst een gewone app.":mark("cancel_ordinary_app");return;
            case "Oorspronkelijk scherm of akkoord ontbreekt. Gestopt.":mark("cancel_question_entry");return;
            case "Geen expliciete lokale vraag. Gestopt.":mark("cancel_local_capability");return;
            case "Controleer de gekozen app opnieuw.":mark("cancel_app_approval");return;
            case "Voor deze pagina is vensterbeeld nodig. Ik heb geen beeld gedeeld.":mark("cancel_image_required");return;
            case "Zichtbare tekst wijst op privégegevens. Live is gestopt.":mark("cancel_privacy");return;
            case "Ik zie de gekozen app niet meer. Live gestopt.":mark("cancel_target_missing");return;
            case "Gestopt":mark("cancel_stopped");return;
            default:mark("cancel_other");
        }
    }
}
