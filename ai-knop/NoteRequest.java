package nl.lokaal.aiknop;
import java.util.regex.Pattern;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.charset.CharacterCodingException;

/** Only an actual user request can choose a destination. Generated prose
 * is never interpreted as an action, package, URL or new instruction. */
final class NoteRequest {
    static final int MAX_BYTES=320000,MAX_CHARS=180000;
    static final String NOTES="com.samsung.android.app.notes";
    static final String NEW=NOTES+".nativecomposer.NativeComposerActionNewActivity";
    private static final Pattern DEST=Pattern.compile("(?iu)\\b(?:samsung ?notes|samsung ?notities|notities|notitie|notes)\\b");
    private static final Pattern WRITE=Pattern.compile("(?iu)\\b(?:schrijf|schrijven|schrijfopdracht|maak|maken|stel|noteer|noteren|typ|type|typen|tik|zet|plaats|werk uit|genereer|bedenk|write|create|draft)\\b");
    private static final Pattern EXCLUDE=Pattern.compile("(?iu)\\b(?:niet|geen|nooit|zonder|niets|niks|vermijd|bestaande|huidige|vorige|laatste|verwijder\\w*|wis|deel|delen|stuur\\w*|verzend\\w*|verstuur\\w*|publiceer\\w*|upload\\w*|mail|sms|whatsapp|telegram|keep|onenote|wachtwoord\\w*|password\\w*|pincode\\w*|api.key|betaal\\w*|shell|termux)\\b|^(?:hoe (?:kan|moet|schrijf|maak) ik|leg uit|waarom)\\b");
    // A standalone writing request can use the document composer. If the
    // content first has to come from an app, a text-only model has no such
    // evidence. Route the entire request, including the destination, to Live.
    private static final Pattern SOURCE=Pattern.compile("(?iu)^(?:(?:kun|kan|wil) je (?:eerst )?|eerst )?"+
        "(?:lees|zoek|vind|bekijk|vergelijk|controleer|raadpleeg|open|ga naar|kijk in|haal|pak|vat)\\b"+
        "(?! (?:de app )?(?:samsung )?(?:notes|notities)\\b)");
    private static final Pattern FROM_SCREEN=Pattern.compile("(?iu)\\b(?:dit scherm|deze (?:pagina|app|lijst)|het huidige scherm|"+
        "op (?:mijn|m[’']?n) scherm|huidige (?:app|pagina)|wat er (?:hier|nu) staat)\\b");
    static boolean currentSource(String s){
        return FROM_SCREEN.matcher(s).find()||s.matches("(?iu)^(?:lees|kijk|bekijk|zoek|controleer|vergelijk) hier\\b.*");
    }
    static boolean needsScreen(String s){
        return Assistant.clean(s,Live.MAX_GOAL)&&DEST.matcher(s).find()&&WRITE.matcher(s).find()&&
            (!EXCLUDE.matcher(s).find()||TextCommand.constrained(s)&&TextCommand.wantsDraft(s))&&!Live.privateText(s)&&!s.matches("(?iu)^(?:typ|type|schrijf letterlijk)\\s*:.*")&&
            (SOURCE.matcher(s).find()||currentSource(s));
    }
    static boolean accepts(String s){
        return Assistant.clean(s,Live.MAX_GOAL)&&!needsScreen(s)&&DEST.matcher(s).find()&&WRITE.matcher(s).find()&&
            !EXCLUDE.matcher(s).find()&&!Live.privateText(s)&&!s.matches("(?iu)^(?:typ|type|schrijf letterlijk)\\s*:.*");
    }
    static String decode(byte[] b)throws CharacterCodingException{
        if(b.length==0||b.length>MAX_BYTES)throw new IllegalArgumentException();
        String s=StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(b)).toString();
        if(s.length()>MAX_CHARS||s.trim().isEmpty())throw new IllegalArgumentException();
        for(int i=0;i<s.length();i++){
            char ch=s.charAt(i);
            if((Character.isISOControl(ch)&&ch!='\n'&&ch!='\t')||Character.getType(ch)==Character.FORMAT||
                ch=='\u2028'||ch=='\u2029'||ch=='\ufffd')throw new IllegalArgumentException();
        }
        return s;
    }
}
