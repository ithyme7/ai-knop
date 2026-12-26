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
        return Assistant.clean(raw,maximum)?raw:normalized;
    }
    private ModelText(){}
}
