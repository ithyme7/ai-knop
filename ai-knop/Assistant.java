package nl.lokaal.aiknop;

import java.util.*;
import java.util.regex.*;

/** The only text derived from the UI that can be offered for a question is a
 * small fixed vocabulary. No field contents or arbitrary view text are sent. */
final class Assistant {
    enum Kind { STOP, GUIDE, POINT, ACTION, MOVE, QUESTION }
    static final class Request {
        final Kind kind;
        final String text;
        Request(Kind kind, String text){ this.kind=kind;this.text=text; }
    }

    private static final String[] PUBLIC={
        "Proefknop","Zoeken","Zoek","Menu","Meer opties","Meer","Terug","Volgende",
        "Vorige","Sluiten","Startpagina","Home","Start","Overzicht","Bekijk alles",
        "Bibliotheek","Collecties","Ontdekken","Verkennen","Alle","Alles","Help",
        "Informatie","Info","Details","Filters","Filteren","Sorteren","Filter","Sortering",
        "Instellingen","Weergave","Thema","Donkere modus","Lichte modus","Taal",
        "Opnieuw","Afspelen","Pauzeren","Pauze","Hervatten","Vooruit","Terugspoelen",
        "Inzoomen","Uitzoomen","Volledig scherm","Zoekopdracht","Zoekbalk","Navigatie",
        "Vandaag","Morgen","Week","Maand","Jaar","Kaart","Lijst","Raster","Tabbladen",
        "Vernieuwen","Opnieuw laden","Pagina omhoog","Pagina omlaag","Naar boven","Naar beneden",
        "Search","Back","Close","Next","Previous","Settings","Overview","Explore",
        "More","More options","Library","Display","Appearance","Help center","Refresh","Play","Pause"
    };
    static final int LIMIT=10;
    private static final Map<String,String> labels=new HashMap<>();
    static {for(String s:PUBLIC)labels.put(s.toLowerCase(Locale.ROOT),s);}
    static String label(CharSequence text){
        if(text==null||text.length()>36)return null;
        return labels.get(text.toString().trim().toLowerCase(Locale.ROOT));
    }
    static boolean clean(String text,int max){
        if(text==null || text.isEmpty() || text.length()>max || text.trim().isEmpty())return false;
        // Walk full Unicode scalar values. A lone UTF-16 surrogate must
        // never be silently replaced when the user's exact text is encoded.
        for(int i=0;i<text.length();){
            char ascii=text.charAt(i);
            if(ascii>=32&&ascii<=126){i++;continue;}
            int ch=text.codePointAt(i);i+=Character.charCount(ch);
            int type=Character.getType(ch);
            if(Character.isISOControl(ch)||type==Character.FORMAT||type==Character.SURROGATE||
               ch==0xfffd||ch==0x2028||ch==0x2029)return false;
        }
        return true;
    }
    static boolean canPoint(String name){
        if(!clean(name,50)||name.matches(".*[@:/;<>\\d].*"))return false;
        return !Pattern.compile("(?iu)\\b(betaa?l\\w*|koop|bestel\\w*|bevestig\\w*|akkoord|toestaan|inloggen|wachtwoord|pincode|overmaken|verzend\\w*|verstuur\\w*|verwijder\\w*|send|pay|confirm|delete|allow|buy|purchase|login|password)\\b").matcher(name).find();
    }
    private static final Pattern LOCATION=Pattern.compile("(?iu)^(?:waar (?:staat|is|zit|vind ik|kan ik) |wijs (?:me |mij )?|toon (?:me |mij )?|laat (?:me |mij )?)(?:(?:de|het) )?(?:(?:knop|icoon|pictogram) )?(.+?)(?: (?:aan|zien|vinden))?$");
    private static final Pattern QUESTION=Pattern.compile("(?iu)^(?:vraag (?:aan )?(?:ai|codex)|vraagje|leg uit|help me)\\s+(.+)$");
    static Request parse(String raw){
        String original=raw==null?"":raw.trim().replaceAll("\\s+"," ");
        if(!clean(original,400))throw Moves.bad("Typ of zeg één korte opdracht.");
        String text=original.replaceAll("[!?.]+$","").trim();
        if(text.matches("(?iu)^(stop|stoppen|annuleer|afbreken|klaar|laat maar)$"))return new Request(Kind.STOP,"");
        Matcher question=QUESTION.matcher(text);
        if(question.matches())return new Request(Kind.QUESTION,original.replaceFirst("(?iu)^vraag (?:aan )?(?:ai|codex)\\s+",""));
        text=text.replaceFirst("(?iu)^(?:(?:zou|kun|kan|wil) je |kan jij |kun jij )?(?:even |alsjeblieft |aub )?","")
            .replaceFirst("(?iu) (?:alsjeblieft|aub)$","").trim();
        text=text.replaceFirst("(?iu)^(?:een (?:stukje|beetje) )?((?:naar )?(?:beneden|boven|links|rechts|omlaag|omhoog)) scrollen$","scroll $1")
            .replaceFirst("(?iu)^((?:naar )?(?:beneden|boven|links|rechts|omlaag|omhoog)) (?:vegen|swipen)$","veeg $1")
            .replaceFirst("(?iu)^op (.+?) (?:tikken|klikken|drukken)$","tik op $1")
            .replaceFirst("(?iu)^(?:de |het )?(.+?) openen$","open $1");
        if(text.matches("(?iu)^(?:stop|stoppen|annuleer|afbreken|laat maar)$"))return new Request(Kind.STOP,"");
        if(text.matches("(?iu)^(?:scherm|help|knoppen|wat zie je(?: hier)?|wat (?:kan|kun) (?:ik|je) hier(?: doen)?|(?:welke|toon)(?: de)? knoppen(?: zie je| zijn er| staan hier)?|lees (?:dit|het) scherm(?: voor)?)$"))
            return new Request(Kind.GUIDE,"");
        Matcher location=LOCATION.matcher(text);
        if(location.matches()){
            String target=location.group(1).trim();
            if(canPoint(target) && (label(target)!=null || text.matches("(?iu)^(?:wijs |toon |laat ).*|.*(?:knop|pictogram|icoon) .*")))
                return new Request(Kind.POINT,target);
            return new Request(Kind.QUESTION,original);
        }
        String launch=Commands.parse(text);
        if(!launch.isEmpty())return new Request(Kind.ACTION,launch);
        String move=text.replaceFirst("(?iu)^(tik|druk|klik|tap) (?:eens )?op (?:de |het )?(?:knop|icoon|pictogram) ","$1 op ")
            .replaceFirst("(?iu)^(veeg|scroll|swipe) (?:een (?:stukje|beetje)|even) ","$1 ")
            .replaceAll("(?iu)\\s+(?:en daarna|en dan|vervolgens)\\s+",", ");
        if(move.matches("(?iu)^(?:tik|klik|druk|tap|swipe|veeg|scroll)\\s+.*")){
            Moves.parse(move);
            return new Request(Kind.MOVE,move);
        }
        return new Request(Kind.QUESTION,original);
    }
    static final class Choices {
        final LinkedHashMap<String,String> unique=new LinkedHashMap<>();
        final Set<String> duplicate=new HashSet<>();
        void add(CharSequence text,int x,int y){
            String name=label(text);
            if(name==null || duplicate.contains(name))return;
            String key=x+","+y;
            if(unique.containsKey(name)&&!unique.get(name).equals(key)){
                unique.remove(name);duplicate.add(name);
            }else unique.put(name,key);
        }
        List<String> list(){
            List<String> result=new ArrayList<>(unique.keySet());
            return new ArrayList<>(result.subList(0,Math.min(LIMIT,result.size())));
        }
    }
}
