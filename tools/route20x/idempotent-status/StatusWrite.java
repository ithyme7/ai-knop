package nl.lokaal.aiknop;

/** Only identical plain String state may omit a redundant status write.
 * Never caches state across layout changes; styled or unknown text is rewritten. */
final class StatusWrite {
    private StatusWrite(){}
    static boolean needed(boolean exactLiteral,CharSequence current,String wanted){
        return !exactLiteral||!(current instanceof String)||wanted==null||!wanted.equals(current);
    }
}
