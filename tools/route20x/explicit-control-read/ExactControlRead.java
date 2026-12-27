package nl.lokaal.aiknop;

/** Only the existing explicit control prefix is stripped, once.
 * Admission still requires the inner exact read grammar and fresh original input. */
final class ExactControlRead {
    private static final String PREFIX="Bedien: ";
    private ExactControlRead(){}
    static String inner(String raw){
        if(raw==null||raw.length()<=PREFIX.length()||raw.length()>358||
            !raw.regionMatches(true,0,PREFIX,0,PREFIX.length())||!raw.equals(raw.trim()))return null;
        String inner=raw.substring(PREFIX.length());
        return inner.equals(inner.trim())?inner:null;
    }
}
