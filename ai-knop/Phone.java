package nl.lokaal.aiknop;

import java.text.Normalizer;
import java.util.*;
import java.util.regex.*;

/** Parse only a command given by the user. Models and screen contents never
 * supply the launch destination. Matching a substring only offers a choice. */
final class Phone {
    private static final Pattern DIRECT=Pattern.compile("(?iu)^(?:open|start|ga naar|schakel over naar|naar) (.+)$");
    private static final Pattern END=Pattern.compile("(?iu)^(.+?) (?:kunnen )?(?:openen|starten|opstarten)$");
    private static final Pattern NO=Pattern.compile("(?iu)[;|<>\\x60\\\\/$:=]|\\b(?:niet|geen|nooit|don.t|never|not|zonder)\\b|^(?:hoe|waar|wie|wat|waarom|wanneer|waarmee|leg|help|mag|kan ik|kunnen we|is het)\\b");
    private static final Pattern MORE=Pattern.compile("(?iu)\\b(?:daarna|vervolgens|dan|zodat|stuur|verstuur|betaal|verwijder|en tik|en klik|en ga)\\b");
    static String key(String value){
        if(value==null)return "";
        String plain=Normalizer.normalize(value.toLowerCase(Locale.ROOT),Normalizer.Form.NFKD);
        StringBuilder b=new StringBuilder();
        for(int i=0;i<plain.length();){
            int cp=plain.codePointAt(i);i+=Character.charCount(cp);
            if(Character.isLetterOrDigit(cp))b.appendCodePoint(cp);
        }
        return b.toString();
    }
    static String requested(String value){
        if(!Assistant.clean(value,160))return "";
        String s=value.trim().replaceAll("\\s+"," ").replaceFirst("[ .?!]+$","");
        if(NO.matcher(s).find())return "";
        s=s.replaceFirst("(?iu)^(?:(?:kun|kan|wil|zou) (?:je|jij) |ik wil (?:graag )?)","")
            .replaceFirst("(?iu)^(?:alsjeblieft|even|ff|graag) ","")
            .replaceFirst("(?iu) (?:alsjeblieft|a\\.?u\\.?b|voor mij|voor me|even|ff|graag|nu)$","");
        Matcher m=DIRECT.matcher(s);
        if(!m.matches()){m=END.matcher(s);if(!m.matches())return "";}
        String name=m.group(1).trim().replaceFirst("(?iu)^(?:(?:even|ff|graag|nu|voor me|voor mij) )?(?:(?:de|het|mijn) )?(?:app )?","")
                .replaceFirst("(?iu) (?:voor me|voor mij|app|even|ff|nu)$","").trim();
        if(!Assistant.clean(name,90)||key(name).isEmpty()||MORE.matcher(name).find())return "";
        return name;
    }
    static String navigation(String raw){
        if(!Assistant.clean(raw,90))return "";
        String s=raw.toLowerCase(Locale.ROOT).trim().replaceFirst("[.!?]+$","")
                .replaceFirst("^(?:(?:kun|wil|kan) (?:je|jij) )?(?:even )?","");
        switch(s){
            case "terug":case "ga terug":case "stap terug":case "vorige scherm":case "teruggaan":return "back";
            case "recente apps":case "open recente apps":case "toon recente apps":case "appwisselaar":case "open appwisselaar":return "recent";
            case "snelpaneel":case "open snelpaneel":case "open het snelpaneel":case "snelle instellingen":return "quick";
            case "meldingenpaneel":case "open meldingenpaneel":case "toon meldingen":case "toon mijn meldingen":return "shade";
            default:return "";
        }
    }
    static String navTitle(String command){
        switch(command){
            case "back":return "Eén scherm terug";
            case "recent":return "Recente apps bekijken";
            case "quick":return "Snelpaneel openen";
            case "shade":return "Meldingenpaneel openen";
            default:return "";
        }
    }
    static final class Entry {
        final String label,pkg,activity,appKey,labelKey;
        Entry(String label,String app,String pkg,String activity){
            this.pkg=pkg;this.activity=activity;
            this.label=display(label,display(app,pkg));
            this.appKey=key(display(app,""));this.labelKey=key(this.label);
        }
        private static String display(String value,String fallback){
            if(value==null)return fallback;
            String name=value.trim().replace("\u200b","");
            return Assistant.clean(name,96)&&!key(name).isEmpty()?name:fallback;
        }
    }
    static final class Matches{
        final List<Entry> all=new ArrayList<>();
        boolean exact=false;
        boolean one(){return exact&&all.size()==1;}
    }
    static Matches match(String name,List<Entry> installed){
        Matches result=new Matches();
        if(!Assistant.clean(name,90))return result;
        String k=key(name),pkg=Aliases.packages.get(k);
        if(k.isEmpty())return result;
        if(pkg!=null){
            for(Entry item:installed)if(item.pkg.equals(pkg))result.all.add(item);
            if(!result.all.isEmpty()||Aliases.pinned.contains(k)){
                result.exact=true;return result;
            }
        }
        for(Entry item:installed)if(item.labelKey.equals(k)||item.appKey.equals(k)||item.pkg.equals(name))result.all.add(item);
        if(!result.all.isEmpty()){result.exact=true;return result;}
        if(k.length()>1)for(Entry item:installed)
            if(item.labelKey.contains(k)||item.appKey.contains(k))result.all.add(item);
        return result;
    }
}
