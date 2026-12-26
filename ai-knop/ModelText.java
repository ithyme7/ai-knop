package nl.lokaal.aiknop;

/** The local command parser may normalize a sentence, but ordinary model
 *  requests keep every printable character exactly as entered. Existing
 *  line-break/tab normalization remains for input outside the wire alphabet. */
final class ModelText {
    private static final java.util.regex.Pattern COMPACT=java.util.regex.Pattern.compile("\\s+");
    private static final java.util.regex.Pattern CHANGED=java.util.regex.Pattern.compile("[\\t\\n\\r\\f\\x0B]| {2}");
    static String command(String input){
        if(input==null)return "";
        String trimmed=input.trim();
        return CHANGED.matcher(trimmed).find()?COMPACT.matcher(trimmed).replaceAll(" "):trimmed;
    }
    static String exact(String raw,String normalized,int maximum){
        if(raw==null)return normalized;
        if(raw.length()>maximum)return raw; // caller rejects, never shortens
        if(Assistant.clean(raw,maximum))return raw;
        // Only the legacy whitespace alphabet may be normalized. trim()
        // must never turn a hidden control at either edge into valid input.
        String whitespace=raw.replaceAll("[\\t\\n\\r\\f\\x0B]"," ");
        return Assistant.clean(whitespace,maximum)?normalized:raw;
    }
    static String addressed(String raw,String normalized,String stripped,int maximum){
        String exact=exact(raw,normalized,maximum);
        if(stripped.equals(normalized)||!Assistant.clean(exact,maximum))return exact;
        // Only a prefix recognized by the normal command parser may be
        // stripped. Never collapse spaces in the remaining typed request.
        String body=exact.replaceFirst("(?iu)^ *jarvis(?:[,!:] *| +)(?=\\S)","");
        return command(body).equals(stripped)?body:stripped;
    }
    private ModelText(){}
}
