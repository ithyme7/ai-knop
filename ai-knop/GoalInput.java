package nl.lokaal.aiknop;
import java.util.regex.Pattern;
import java.util.regex.Matcher;

/** A user's sentence is not a button label. Keep private input local and
 * check the actual operation again on the current Android node. */
final class GoalInput {
    private static final Pattern IDENTIFIER=Pattern.compile("(?iu)\\b(?:[a-z]{2}\\d{2}[a-z]{4}\\d{8,})\\b|\\b[\\p{L}\\p{N}_.+-]+@[\\p{L}\\p{N}_.-]+\\.[a-z]{2,}\\b|https?://\\S*[?&#]\\S*");
    // Length alone does not make an explicitly typed number a secret.
    // Keep an identifier block for contextual personal-number disclosures;
    // ordinary quantities, reference numbers and calculations stay exact.
    private static final Pattern PERSONAL_NUMBER=Pattern.compile("(?iu)\\b(?:bsn|burgerservicenummer|telefoonnummer|mobiel nummer|klantnummer|kaartnummer|accountnummer|phone number|social security number|bank account number)\\b(?:\\s*[:=]|\\s+(?:is|was|nummer))?\\s*\\+?\\d(?:[ -]?\\d){5,}");
    private static final Pattern SECRET=Pattern.compile("(?iu)\\b(?:pincode\\w*|wachtwoor\\w*|pass(?:word|wd)\\w*|passcode|verificatiecode|beveiligingscode|herstelzin|herstelwoord\\w*|herstelsleutel|recovery phrase|seed phrase|priv[eé]sleutel|private key|cvv|creditcard|bankpas|rekeningnummer|iban|api[ _-]?key|sms.code|secret key|access token|one.time code)\\b");
    // Only classify the current clause. Never erase constraints from the
    // request, options, search payloads or the actual text being inserted.
    private static final Pattern BREAK=Pattern.compile("(?iu)[,;:.!?]|\\b(?:maar|daarna|vervolgens|dan|en|but|then|and)\\b");
    private static final Pattern NEGATIVE=Pattern.compile("(?iu)\\b(?:geen|nooit|niet|niets|niks|zonder|vermijd|no|never|not|nothing|without|avoid|don['’]t)\\b");
    private static final Pattern GENERAL=Pattern.compile("(?iu)\\b(?:een|over|van|wat is|wat betekent|a|an|about|what is)\\b(?: [\\p{L}-]+){0,2} $");
    private static final Pattern OWNER=Pattern.compile("(?iu)\\b(?:mijn|m'n|m’n|onze?|jouw|uw|my|your|our|hun|zijn|haar)\\b");
    private static final Pattern VALUE=Pattern.compile("(?iu)\\b(?:sk-[a-zA-Z0-9_-]{16,}|(?:bearer|token|password|passcode|wachtwoord|pincode|otp|api[ _-]?key)\\s*[:=]\\s*\\S+)|\\b(?:code|pin|otp)\\s+\\d{3,}\\b");
    private static final Pattern NEXT=Pattern.compile("(?iu)^ *(?:$|[.,?!;]|\\b(?:en|of|maar|and|or|but|te|worden|gebruiken|bekijken|openen|lezen)\\b)");
    private static boolean containsPrivateData(String text){
        if(IDENTIFIER.matcher(text).find()||PERSONAL_NUMBER.matcher(text).find()||VALUE.matcher(text).find())return true;
        Matcher words=SECRET.matcher(text),breaks=BREAK.matcher(text);
        int start=0;
        boolean previousNegative=false;
        while(words.find()){
            while(breaks.find(start)&&breaks.end()<=words.start()){
                previousNegative=previousNegative&&breaks.group().matches("(?iu)en|and");
                start=breaks.end();
            }
            String before=text.substring(Math.max(start,words.start()-160),words.start());
            boolean excluded=NEGATIVE.matcher(before).find()||
                previousNegative&&before.trim().isEmpty();
            if(!NEXT.matcher(text).region(words.end(),text.length()).find()||
                words.group().matches(".*\\d.*")||OWNER.matcher(before).find()||
                !excluded&&!GENERAL.matcher(before).find())return true;
            previousNegative=excluded;
        }
        return false;
    }
    private static final Pattern PAY_ONLY=Pattern.compile("(?iu)^(?:(?:kun|kan|wil) je )?(?:doe een betaling|betaal(?: nu)?|maak geld over|bevestig de betaling)[.!? ]*$");
    private static final Pattern PUBLIC_LOOKUP=Pattern.compile("(?iu)\\b(?:zoek|zoeken|opzoeken|zoekterm|vind|vergelijk|lees|bekijk|toon)\\b");
    private static final Pattern COMMAND=Pattern.compile("(?iu)^(?:(?:kun|kan|wil) je )?(?:verzend|verstuur|stuur|betaal|koop|bestel|verwijder|wis|publiceer|upload|installeer|bevestig(?! (?:dat|of|waar|welke)\\b)|reserveer|log in|deel (?:dit|het|deze|de) (?:met|via)|boek (?:een |de )?(?:reis|vlucht|hotel|kamer|ticket))\\b");
    static String localReason(String text){
        if(text!=null&&text.length()>Live.MAX_GOAL)return Brief.LENGTH;
        if(!Assistant.clean(text,Live.MAX_GOAL))return "Geef een leesbare opdracht zonder verborgen tekens.";
        if(containsPrivateData(text))
            return "Laat codes, sleutels en persoonlijke nummers weg. Je tekst is op je telefoon gebleven.";
        if(PAY_ONLY.matcher(text).matches())return "Een betaling bevestig je zelf in je betaalapp.";
        return "";
    }
    static boolean allowed(String text){return localReason(text).isEmpty();}
    // A warning about a requested final action is advisory. Android still
    // decides which real controls can be used, independently of this hint.
    static boolean consequence(String text){
        if(text==null)return false;
        for(String clause:BREAK.split(text)){
            String action=clause.trim();
            if(COMMAND.matcher(action).find()&&!NEGATIVE.matcher(action).find())return true;
        }
        return false;
    }
    static boolean planFirst(String s){
        return s!=null&&s.length()>350&&!NoteRequest.accepts(s)&&(s.length()>1200||!NoteRequest.needsScreen(s))
            && !s.matches("(?iu)^(?:live|kijk mee|help live|taak live)\\b.*");
    }
    static boolean fromBar(String goal){
        // Keep a full sentence out of the older one-command parser. Do not
        // change how direct typing, questions or standalone essays work.
        return Live.restricted(goal)&&!NoteRequest.accepts(goal)&&
            goal.matches("(?iu)^(?:open|start|ga naar|zoek|vind|toon|vergelijk|bekijk|lees|controleer|kijk in|navigeer naar)\\b.+");
    }
    static boolean lookup(String goal,String query){
        return allowed(query)&&!Live.privateText(query)&&PUBLIC_LOOKUP.matcher(goal).find()&&
            !query.contains("@")&&!consequence(query);
    }
    private GoalInput(){}
}
