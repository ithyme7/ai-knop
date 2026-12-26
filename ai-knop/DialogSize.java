package nl.lokaal.aiknop;

/** The model can suggest typography only. Touch targets and IME take priority. */
final class DialogSize {
    // Explicit, single-goal command. Never retain a mode for the next turn.
    static String controlGoal(String raw){
        java.util.regex.Matcher m=java.util.regex.Pattern.compile(
            "(?iu)^(?:neem (?:het |(?:mijn |m[’']?n |het )?(?:scherm|telefoon) )?over|bedien)"+
            "(?:[,:]?\\s+(?:en )?|[,:]\\s*)(.+)$").matcher(raw);
        if(!m.matches())return null;
        String s=m.group(1).trim();
        return Assistant.clean(s,Live.MAX_GOAL)?s:null;
    }
    static int font(int value){return value>=14&&value<=22?value:17;}
    static int rows(int value){return value>=2&&value<=12?value:0;}
    static int clamp(int value,int min,int max){return Math.max(0,Math.min(max,Math.max(min,value)));}
    static int fit(int line,int natural,int requested,int handle,int margin,int user,int max){
        int n=rows(requested);
        int height=handle+margin+(n==0?natural:line*n);
        return clamp(user>0?user:height,handle+line+margin,max);
    }
    static boolean conversation(String raw,boolean prior){
        String s=raw.trim().toLowerCase(java.util.Locale.ROOT);
        if(s.isEmpty()||s.matches("^(stop|stoppen|annuleer|laat maar)[.!]?$"))return false;
        if(s.matches("^(?:live|kijk mee|help live|taak|tik|veeg|swipe|klik|druk|scroll|open|start|ga naar|zoek|vind|toon|plak|kopieer|selecteer|typ|type|wis|terug|zet|sluit|maak een notitie|wijs|waar zit|wat zie je|welke knoppen|schermhulp|startscherm)\\b.*"))return false;
        if(s.matches(".*\\b(?:op mijn scherm|op dit scherm|deze app|dit menu|op m[’']?n scherm|klik op|tik op|open de app)\\b.*"))return false;
        return prior||s.endsWith("?")||s.matches("^(?:hey|hoi|hallo|yo|dag|h[eé]|hi|hoe|wie|wat|waarom|wanneer|waardoor|waarvoor|waarom|waar|welk|welke|hoeveel|waarmee|is|ben|zijn|heb|kun je uitleggen|kan je uitleggen|ik|leg|vertel|vraag|vraagje|bedenk|vertaal|geef me een voorbeeld|help me begrijpen|reken uit|bedankt|dank|maak het korter|schrijf een verhaal)\\b.*");
    }
}
