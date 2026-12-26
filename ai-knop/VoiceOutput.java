package nl.lokaal.aiknop;

import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.function.BooleanSupplier;

/** One offline Dutch speaker per visible assistant. Initialization may finish
 * after STOP, an edited prompt, a replaced dialog or service destruction. */
final class VoiceOutput {
    private final Context context;
    private final Runnable unavailable;
    private final Handler main = new Handler(Looper.getMainLooper());
    private TextToSpeech engine;
    private boolean ready, closed;
    private long generation;
    private String pending = "";
    private BooleanSupplier visible;
    VoiceOutput(Context context, Runnable unavailable) {
        this.context = context.getApplicationContext();
        this.unavailable = unavailable;
    }
    private boolean allowed() {
        try {
            return !closed && !pending.isEmpty() && visible != null && visible.getAsBoolean();
        } catch (RuntimeException e) { return false; }
    }
    void speak(String text, BooleanSupplier guard) {
        stop();
        if (closed || text == null || text.isEmpty() || text.length() > TextToSpeech.getMaxSpeechInputLength()) return;
        pending = text; visible = guard;
        if (!allowed()) { stop(); return; }
        if (ready) { say(); return; }
        if (engine != null) return;
        final long id = ++generation;
        try {
            // Posting also handles engines that callback during construction.
            engine = new TextToSpeech(context, status -> main.post(() -> initialized(id, status)));
        } catch (RuntimeException e) { failed(); }
    }
    private void initialized(long id, int status) {
        if (closed || id != generation || engine == null) return;
        if (status == TextToSpeech.SUCCESS) {
            try {
                List<Voice> voices = new ArrayList<>();
                for (Voice v : engine.getVoices())
                    if ("nl".equals(v.getLocale().getLanguage()) && !v.isNetworkConnectionRequired()) voices.add(v);
                // Prefer the best available local voice. A failed selection can
                // fall through to another offline Dutch voice, never online.
                voices.sort(Comparator.comparingInt(Voice::getQuality).reversed()
                    .thenComparingInt(Voice::getLatency).thenComparing(Voice::getName));
                for (Voice v : voices) {
                    if (engine.setVoice(v) == TextToSpeech.SUCCESS) {
                        ready = true; say(); return;
                    }
                }
            } catch (RuntimeException ignored) {}
        }
        failed();
    }
    private void say() {
        if (!allowed()) { stop(); return; }
        try {
            if (engine.speak(pending, TextToSpeech.QUEUE_FLUSH, null, "AI-antwoord") == TextToSpeech.SUCCESS) {
                // A late init callback must never replay the same answer.
                pending = ""; visible = null;
                return;
            }
        } catch (RuntimeException ignored) {}
        failed();
    }
    private void failed() {
        boolean notify = allowed();
        shutdown();
        if (notify) unavailable.run();
    }
    void stop() {
        pending = ""; visible = null;
        if (engine != null) {
            try { engine.stop(); } catch (RuntimeException ignored) {}
        }
    }
    private void shutdown() {
        stop(); generation++; ready = false;
        TextToSpeech old = engine; engine = null;
        if (old != null) try { old.shutdown(); } catch (RuntimeException ignored) {}
    }
    void close() {
        closed = true; shutdown();
    }
}
