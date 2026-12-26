package nl.lokaal.aiknop;
import java.util.regex.*;
/** Only an explicit request for a public image. Never reinterpret a local gallery request. */
final class PhotoRequest {
    private static final Pattern ASK=Pattern.compile("(?iu)^(?:(?:kun|kan|wil|zou) (?:je|jij) )?(?:(?:even|ff|graag) )?(?:(?:vind|zoek|toon|laat|geef)(?: (?:voor mij|me|mij|even|ff|online|op internet|naar|eens|graag)){0,4} |ik wil (?:graag )?)(?:(?:een|de) )?(?:(?:mooi|mooie|goed|goede|duidelijke|echte|leuke|bekend|beroemd) )?(foto(?:otje)?|afbeelding|plaatje|schilderij|kunstwerk|tekening)(?: op)? (?:van|door) (?:(?:een|de|het) )?(.+?)$");
    private static final Pattern PRIVATE=Pattern.compile("(?iu)\\b(?:mijn|onze|mij|mezelf|eigen|galerij|gallery|camera|telefoon|album|albums|priv[eé]|klembord|contacten|adres|pincode|account|bank|naakt|seks|porno|nude|naked|sex|porn|nsfw|password|instagram|insta|whatsapp|facebook|snapchat|drive|icloud|google foto['’]?s|daarna|vervolgens|kopieer|plak|open|typ|zoek|klik|tik|bewaar|download|niet|geen|hem|haar|die|deze|dit|dat|hier|daar)\\b|\\d{6}");
    static String topic(String raw){
        if(!Assistant.clean(raw,350)||Live.restricted(raw))return null;
        String s=raw.trim().replaceAll("\\s+"," ").replaceFirst("(?iu)^(?:live|taak)[, ]+","").replaceFirst("[.!?]+$","").trim();
        s=s.replaceFirst("(?iu)^(?:kun|kan|wil|zou) (?:je|jij) (?:voor (?:me|mij) )?(.+) (?:vinden|zoeken|opzoeken|laten zien)$","vind $1");
        boolean show=s.matches("(?iu).*(?:^| )laat .*");
        if(show&&!s.matches("(?iu).* zien$"))return null;
        s=s.replaceFirst("(?iu) (?:zien|vinden|zoeken|opzoeken|op|online|op internet|alsjeblieft|aub|voor mij|voor me)$","");
        Matcher m=ASK.matcher(s);
        if(!m.matches())return null;
        String kind=m.group(1).toLowerCase(java.util.Locale.ROOT);
        String topic=m.group(2).trim();
        if(kind.matches("schilderij|kunstwerk|tekening")){
            if(topic.matches("(?iu).*\\b(?:en dan|en stuur|en deel|verzend|verstuur|stuur|deel|in chrome|in google|in de app|in mijn)\\b.*"))return null;
            topic=kind+" van "+topic;
        }
        return topic.matches("[\\p{L}\\p{N}][\\p{L}\\p{N} '’_-]{0,88}")&&!PRIVATE.matcher(topic).find()?topic:null;
    }
    static boolean another(String s){return s.matches("(?iu)^(?:nog een|nog eentje|ander|andere|een ander|een andere|volgende)(?: schilderij| foto| werk)?[.!?]?$");}
    static boolean art(String topic){
        return topic!=null&&topic.matches("^(?:schilderij|tekening|kunstwerk) van .+");
    }
    static String link(String source,String ref){
        if("cleveland".equals(source)&&ref.matches("[12][0-9]{3}[.][a-zA-Z0-9]{1,14}(?:[.-][a-zA-Z0-9]{1,8}){0,2}"))return "https://www.clevelandart.org/art/"+ref;
        if("commons".equals(source)&&ref.matches("[1-9][0-9]{0,11}"))return "https://commons.wikimedia.org/?curid="+ref;
        if("openverse".equals(source)&&ref.matches("[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"))return "https://openverse.org/image/"+ref;
        throw new IllegalArgumentException();
    }
}
