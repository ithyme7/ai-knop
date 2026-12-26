package nl.lokaal.aiknop;

/** The local command parser may normalize a sentence, but ordinary model
 *  requests keep every printable character exactly as entered. Existing
 *  line-break/tab normalization remains for input outside the wire alphabet. */
final class ModelText {
    static String command(String input){
        return input==null?"":input.trim().replaceAll("\\s+"," ");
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
    private ModelText(){}
}
