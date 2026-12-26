package nl.lokaal.aiknop;
import java.util.*;
import java.util.regex.*;

/** A goal is a destination, never a list of arbitrary instructions.
 * All app names and search strings must originate in the user's own sentence. */
final class Goal {
    final String original,app,action,value;
    static final int MAX_SCROLL=3;
    private static final Pattern RESTRICTED=Pattern.compile("(?iu)\\b(?:betaa?l\\w*|bank\\w*|wallet\\w*|pincode|wachtwoord\\w*|passwo\\w*|herstel\\w*|seed|priv[eé]sleutel|overmak\\w*|transactie\\w*|stort\\w*|koop\\w*|bestel\\w*|bevestig\\w*|verwijder\\w*|verstuur\\w*|verzend\\w*|installeer\\w*|toestaan|inloggen|aanmelden|pay|buy|delete|send|confirm|allow|login|niet|nooit)\\b|\\d{7,}|[;<>\\x60\\\\/$:=@]");
    private static final Pattern SENSITIVE=Pattern.compile("(?iu)wallet|bank|banking|crypto|payment|pay([. ]|$)|authenticator|password|keychain|bitwarden|passkey|keyguard|permissioncontroller|packageinstaller|(^|\\.)termux(\\.|$)|^com\\.android\\.(settings|systemui)$|^android$");
    private static final Set<String> NAV=new HashSet<>(Arrays.asList(
        "Zoeken","Zoek","Search","Menu","Meer opties","Bibliotheek","Collecties","Ontdekken","Verkennen",
        "Startpagina","Home","Overzicht","Weergave","Help","Informatie","Filters","Details","Tabbladen",
        "Kaart","Vandaag","Week","Maand","Instellingen","Thema","Taal","Settings","Overview","Explore","Library","Info"));
    private Goal(String raw,String app,String action,String value){
        this.original=raw;this.app=app;this.action=action;this.value=value;
    }
    static boolean sensitive(String name){
        return name==null||name.isEmpty()||SENSITIVE.matcher(name).find();
    }
    static boolean permitted(String raw){
        return Assistant.clean(raw,350)&&!RESTRICTED.matcher(raw).find();
    }
    static boolean mentions(String raw,String part){
        if(part.isEmpty())return true;
        return Pattern.compile("(?iu)(?<![\\p{L}\\p{N}])"+Pattern.quote(part)+"(?![\\p{L}\\p{N}])").matcher(raw).find();
    }
    static Goal checked(String raw,String app,String action,String value){
        if(!permitted(raw)||app==null||value==null||!Assistant.clean(value,120)||!value.equals(value.trim()))return null;
        if(!app.isEmpty()&&(!Assistant.clean(app,70)||!app.equals(app.trim())||!mentions(raw,app)||sensitive(app)))return null;
        if("search".equals(action)){
            if(!mentions(raw,value)||!permitted(value)||Phone.key(value).isEmpty())return null;
        }else if("find".equals(action)||"navigate".equals(action)){
            String label=Assistant.label(value);
            if(label==null||!Assistant.canPoint(label)||("navigate".equals(action)&&!NAV.contains(label)))return null;
            value=label;
        }else return null;
        return new Goal(raw,app,action,value);
    }
    static boolean draft(String value){
        return value!=null&&value.startsWith("taak ")&&(value.startsWith("taak live ")?Live.draft(value):permitted(value.substring(5)));
    }
    private static Matcher match(String expression,String s){return Pattern.compile("(?iu)^"+expression+"$").matcher(s);}
    static Goal local(String raw){
        if(!permitted(raw))return null;
        String s=raw.trim().replaceAll("\\s+"," ").replaceFirst("[.!?]+$","")
                .replaceFirst("(?iu)^(?:taak |opdracht )?","")
                .replaceFirst("(?iu)^(?:(?:kun|kan|wil|zou) (?:je|jij) )?(?:even |alsjeblieft |aub )?","")
                .replaceFirst("(?iu) (?:alsjeblieft|aub|voor mij|voor me)$","")
                .replaceFirst("(?iu)^(?:de |het )?(?:knop|icoon|pictogram) (.+?) (?:vinden|zoeken|aanwijzen)$","vind de knop $1")
                .replaceFirst("(?iu)^(.+?) (?:op|in) (.+?) (?:opzoeken|zoeken)$","zoek $1 in $2")
                .replaceFirst("(?iu)^(?:op|in) (.+?) (?:naar )?(.+?) (?:opzoeken|zoeken)$","zoek in $1 naar $2")
                .replaceFirst("(?iu)^in (.+?) naar (.+?) gaan$","ga in $1 naar $2");
        String app="";
        Matcher m=match("(?:open|start) (?:de app )?(.+?) (?:en (?:dan |daarna )?|, ?)(.+)",s);
        if(m.matches()){app=m.group(1).trim();s=m.group(2).trim();}
        m=match("(?:vind|zoek|wijs)(?: de| het)? (?:knop|icoon|pictogram) (.+?)(?: (?:in|op) (.+))?",s);
        if(m.matches())return checked(raw,m.group(2)==null?app:m.group(2),"find",m.group(1));
        m=match("(?:scroll|veeg)(?: omlaag| naar beneden)? tot(?:dat)? (?:je )?(?:de knop |de )?(.+?)(?: ziet| vindt| zichtbaar is| in beeld is)?",s);
        if(m.matches())return checked(raw,app,"find",m.group(1));
        m=match("(?:ga|navigeer) (?:in (.+?) )?naar (?:de |het )?(.+?)(?: in (.+))?",s);
        if(m.matches())return checked(raw,m.group(1)!=null?m.group(1):m.group(3)!=null?m.group(3):app,"navigate",m.group(2));
        if(!app.isEmpty()){
            m=match("(?:open|tik op|klik op|toon) (?:de knop |de |het )?(.+)",s);
            if(m.matches())return checked(raw,app,"navigate",m.group(1));
        }
        m=match("(?:zoek|vind) (?:in|op|via) (?:de app )?(.+?) (?:naar )?(.+)",s);
        if(m.matches()){
            String tail=s.replaceFirst("(?iu)^(?:zoek|vind) (?:in|op|via) (?:de app )?","");
            Matcher split=match("(.+?) naar (.+)",tail);
            if(split.matches())return checked(raw,split.group(1),"search",split.group(2));
            return checked(raw,m.group(1),"search",m.group(2));
        }
        m=match("(?:zoek|vind) (?:naar )?(.+?) (?:op|in|via) (?:de app )?(.+)",s);
        if(m.matches()&&app.isEmpty())return checked(raw,m.group(2),"search",m.group(1));
        m=match("(?:zoek|vind) (?:naar )?(.+)",s);
        if(m.matches())return checked(raw,app,"search",m.group(1));
        return null;
    }
    String description(){
        if(action.equals("search"))return "Zoek ‘"+value+"’ in de gekozen app en controleer of de zoekterm verschijnt.";
        return "Zoek ‘"+value+"’ en scroll zo nodig maximaal "+MAX_SCROLL+" keer. "+
                (action.equals("navigate")?"Open de knop zodra die eenduidig in beeld is.":"Wijs de knop aan zonder te tikken.");
    }
    /** Each action requires a fresh observation. STOP and a different app are
     * terminal. Pausing invalidates all callbacks scheduled by the earlier step. */
    static final class Run {
        final Goal goal;
        final String pkg;
        private long revision=1;
        private int scrolls,other;
        private boolean stopped,paused;
        private final long deadline;
        Run(Goal goal,String pkg,long now){this.goal=goal;this.pkg=pkg;deadline=now+45000;}
        long id(){return revision;}
        boolean active(long id,long now){return id==revision&&!stopped&&!paused&&now<deadline;}
        boolean valid(long id,long now,String current,boolean visible){
            if(!active(id,now))return false;
            if(visible&&pkg.equals(current)&&!sensitive(current))return true;
            stop();return false;
        }
        boolean scroll(long id,long now){
            if(!active(id,now)||scrolls>=MAX_SCROLL)return false;
            scrolls++;return true;
        }
        int page(){return scrolls;}
        int index(int count){return count<=0?-1:other%count;}
        void other(){if(!stopped)other++;}
        void stop(){revision++;stopped=true;}
        void pause(){revision++;paused=true;}
        boolean paused(){return paused&&!stopped;}
        boolean resume(long now){
            if(!paused()||now>=deadline)return false;
            revision++;paused=false;return true;
        }
    }
}
