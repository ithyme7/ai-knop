package nl.lokaal.aiknop;

/** The optional addressing word belongs to submitted user requests only.
 * A spoken Jarvis request may read back its answer; private memories stay
 * silent. Typing the same words does not opt a user into audio. */
final class VoiceReply {
    static String addressed(String text) {
        return text.replaceFirst("(?iu)^jarvis(?:[,!:] *| +)(?=\\S)", "");
    }
    static boolean requested(String speech) {
        if (speech == null) return false;
        String text = speech.trim().replaceAll("\\s+", " ");
        String request = addressed(text);
        if (request.equals(text)) return false;
        return !privateMemory(request);
    }
    static boolean privateMemory(String raw) {
        if(raw==null)return false;
        String text=addressed(raw.trim().replaceAll("\\s+", " "));
        return text.matches("(?iu)^(?:geheugen|onthoud)(?:\\s.*|$)|^wat heb je onthouden[?!. ]*$");
    }
    private VoiceReply() {}
}
