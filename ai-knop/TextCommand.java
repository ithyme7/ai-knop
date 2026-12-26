package nl.lokaal.aiknop;
import java.util.regex.*;
/** Direct commands are parsed exclusively from the user's current input. */
final class TextCommand {
    static final int MENU=0,ALL=1,COPY=2,PASTE=3,TYPE=4,ALL_COPY=5,START=6,END=7,POINTER=8;
    final int kind;final String value;
    TextCommand(int k,String s){kind=k;value=s;}
    boolean insertNow(int start,int end){
        return kind==TYPE&&start>=0&&start==end&&safe(value)&&!Live.restricted(value);
    }
    static TextCommand parse(String input){
        if(input==null||input.length()>4096)return null;
        String s=input.trim().replaceFirst("(?iu)^(?:live|taak)[, ]+","")
            .replaceFirst("(?iu)^(?:(?:kun|kan|wil) (?:je|jij) )?(?:(?:ff|even|graag) )?","");
        Matcher pointer=Pattern.compile("(?iu)^(?:typ|type|tik) met (?:de |een )?(?:muis|aanwijzer|cursor)\\s*:?\\s+(.+)$").matcher(s);
        if(pointer.matches())return new TextCommand(POINTER,pointer.group(1).trim());
        String op=Phone.key(s);
        if(op.matches("allesselecteren|selecteeralles|selectall|selecteerdeheletekst"))return new TextCommand(ALL,"");
        if(op.matches("kopieeralles|alleskopieren|selecteerallesenkopieer|selecteerallesenkopieerhet|copyall"))return new TextCommand(ALL_COPY,"");
        if(op.matches("kopieer|kopieren|kopieerselectie|kopieerdeselectie|copy"))return new TextCommand(COPY,"");
        if(op.matches("plak|plakken|plakhier|plakhetklembord|plakvanhetklembord|paste"))return new TextCommand(PASTE,"");
        if(op.matches("tekstbewerken|bewerktekst|teksttools"))return new TextCommand(MENU,"");
        if(op.matches("cursornaarbegin|cursornaarhetbegin"))return new TextCommand(START,"");
        if(op.matches("cursornaareinde|cursornaarheteinde"))return new TextCommand(END,"");
        Matcher m=Pattern.compile("(?isu)^(?:typ|type|tik in|voer in|schrijf letterlijk)(?: (?:hier|letterlijk))?(?:(?: dit| de tekst)?\\s*(:)\\s*|\\s+)(.+)$").matcher(s);
        if(!m.matches())return null;
        String t=m.group(2).trim();
        if(m.group(1)!=null)return safe(t)?new TextCommand(TYPE,t):null;
        boolean quoted=t.matches("(?s)(?:\".+\"|‘.+’|“.+”|'.+')");
        if(quoted)t=t.substring(1,t.length()-1);
        else if(t.matches("(?isu)^(?:in |op |naar |bij |een |niet |geen |nooit |(?:niets|niks|zonder)\\b|iets |dit in |dat in |het in ).*")||
              t.matches("(?isu).*\\b(?:daarna|vervolgens|en (?:open|selecteer|ga|tik|druk|stuur|plak|kopieer|verzend|verstuur))\\b.*"))return null;
        return safe(t)?new TextCommand(TYPE,t):null;
    }
    static boolean safe(String t){
        if(t==null||t.trim().isEmpty()||t.length()>4096||Live.privateText(t))return false;
        for(int i=0;i<t.length();i++){
            char ch=t.charAt(i);
            if((Character.isISOControl(ch)&&ch!='\n'&&ch!='\t')||Character.getType(ch)==Character.FORMAT)return false;
        }
        return true;
    }
    // A negative side-effect clause cannot authorize a draft. Require an
    // independent imperative naming Notes, and refuse ambiguous withdrawals,
    // a conditional request or a restriction on editing the text itself.
    private static final Pattern LIMIT=Pattern.compile("(?iu)\\b(?:geen|niet|nooit|zonder|niets|niks|vermijd)\\b");
    private static final Pattern PART=Pattern.compile("(?iu)[.,;!?]|\\b(?:en|maar|daarna|vervolgens)\\b| (?=zonder\\b)");
    private static final Pattern NOTE=Pattern.compile("(?iu)^(?:(?:kun|kan|wil) je )?(?:schrijf|noteer|type?|maak|zet|voer in|vul in)\\b.{0,110}?\\bin (?:de app )?(?:samsung )?(?:notes|notities)\\b|^maak een (?:nieuwe )?notitie\\b");
    private static final Pattern OTHER=Pattern.compile("(?iu)^(?:(?:ver)?stuur|verzend|deel|publiceer|upload|koop|bestel|betaal|verwijder|wis|installeer|(?:wijzig|verander) geen (?:permanente )?instellingen|zonder (?:iets |het |dit |deze )?te (?:verzenden|versturen|delen|publiceren|uploaden|kopen|betalen))\\b");
    private static final Pattern CONFLICT=Pattern.compile("(?iu)\\b(?:typ\\w*|schrijf\\w*|noteren|noteer|bewerk\\w*|plak\\w*|invoer\\w*|wijzig\\w*|verander\\w*|opslaan|vul|maak|zet|sla|voer)\\b");
    static boolean constrained(String goal){return goal!=null&&LIMIT.matcher(goal).find();}
    static boolean scopedNote(String goal){
        if(!constrained(goal)||goal.matches("(?iu).*\\b(?:als|tenzij|indien|mits|stop|annuleer|behalve)\\b.*"))return false;
        boolean request=false;
        for(String fragment:PART.split(goal)){
            String part=fragment.trim();
            if(constrained(part)){
                Matcher action=OTHER.matcher(part);
                if(!action.find()||CONFLICT.matcher(part.substring(action.end())).find())return false;
            }else if(NOTE.matcher(part).find())request=true;
        }
        return request;
    }
    static boolean draftHere(String goal,String pkg){
        return wantsDraft(goal)&&(!constrained(goal)||NoteRequest.NOTES.equals(pkg));
    }
    static boolean wantsDraft(String goal){
        return GoalInput.allowed(goal)&&!Live.privateText(goal)&&!GoalInput.consequence(goal)&&goal.matches("(?iu).*\\b(?:typ|type|schrijf|noteer|vul in|voer in|maak (?:in (?:de app )?(?:samsung )?(?:notes|notities) )?een (?:nieuwe? )?(?:concept|notitie)|zet\\b.{0,110}?\\bin (?:de app )?(?:samsung )?(?:notes|notities))\\b.*")&&
            (!constrained(goal)||scopedNote(goal));
    }
    static String compose(String label){
        if(label==null)return null;
        for(String name:new String[]{"Nieuwe notitie","Notitie maken","Notitie toevoegen","Een notitie maken","Nieuwe notitie maken","New note","Create note","Add note","Take a note"})
            if(name.equalsIgnoreCase(label))return name;
        return null;
    }
    static boolean proposal(String goal,String value){
        if(value==null||value.length()>350||!wantsDraft(goal))return false;
        String checked=value.replace('\n',' ');
        return Assistant.clean(checked,350)&&GoalInput.allowed(checked)&&
            !Live.privateText(checked)&&!GoalInput.consequence(checked);
    }
    static boolean plain(String hint){
        return !Live.privateText(hint)&&!Pattern.compile("(?iu)\\b(?:otp|pin|token|password|passcode|code|codewoord|secret|iban|kaartnummer|card number|api key|cvv|cvc|gebruikersnaam|username|inloggen|login|aanmelden|e-?mailadres|terminal|shell|command line|opdrachtprompt|adresbalk|url|address bar)\\b").matcher(hint).find();
    }
}
