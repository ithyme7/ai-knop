package nl.lokaal.aiknop;
import java.util.*;

/** The user's all-app preference covers ordinary navigation only.
 * The separate screen preference requires one explicitly named app.
 * Temporary per-app grants last only for this link. */
final class DirectAccess {
    private final Set<String> approved=new HashSet<>();
    private final Set<String> images=new HashSet<>();
    private static String key(Phone.Entry e){return e.pkg+"\n"+e.activity+"\n"+e.label;}
    static boolean ordinary(Phone.Entry e){
        return e!=null&&!Live.blocked(e.pkg,e.label)&&!Goal.sensitive(e.label)&&
            !e.pkg.equals("nl.lokaal.aiknop")&&!e.pkg.equals("com.termux");
    }
    // This scope is checked again by the runner. It is never stored in
    // 'approved' or 'images' and cannot be granted by a planner response.
    static boolean task(String goal,List<Phone.Entry> apps){
        if(apps.isEmpty()||apps.size()>3||!GoalInput.allowed(goal)||Live.guideOnly(goal))return false;
        HashSet<String> seen=new HashSet<>();
        for(Phone.Entry app:apps)if(!ordinary(app)||!seen.add(app.pkg))return false;
        return true;
    }
    // A task which reads several apps must not type in a source app just
    // because it also happens to expose a blank field.
    static int draftTarget(String goal,List<Phone.Entry> apps){
        if(!TextCommand.wantsDraft(goal))return -1;
        if(apps.size()==1)return TextCommand.draftHere(goal,apps.get(0).pkg)?0:-1;
        int target=-1;
        for(int i=0;i<apps.size();i++){
            Phone.Entry app=apps.get(i);
            String name=java.util.regex.Pattern.quote(app.label);
            if(NoteRequest.NOTES.equals(app.pkg))
                name="(?:"+name+"|(?:Samsung )?(?:Notes|Notities))";
            boolean newNote=NoteRequest.NOTES.equals(app.pkg)&&goal.matches("(?isu).*\\bmaak een (?:nieuwe )?notitie\\b.*");
            if(newNote||goal.matches("(?isu).*\\b(?:schrijf|noteer|type?|maak|zet|vul in|voer in)\\b[^.!?\\n]{0,110}?\\bin (?:de app )?"+name+"\\b.*")){
                if(target!=-1)return -1;
                target=i;
            }
        }
        return target>=0&&TextCommand.draftHere(goal,apps.get(target).pkg)?target:-1;
    }
    static boolean taskNavigation(String goal,Live.Choice choice){
        if(!"named".equals(choice.type)&&!"review".equals(choice.type))return false;
        if(!Live.canShare(choice.label)||goal.matches("(?isu).*\\b(?:niet|geen|nooit|zonder|tenzij|don.t|never|avoid|except)\\b.*"))return false;
        return choice.label.matches("(?iu)Favorieten|Mijn lijst|Afspeellijsten|Categorieën|Bibliotheken|Zoekresultaten|Resultaten|Over deze app|Volgende pagina|Vorige pagina|Favorites|Playlists|Categories|Results|Albums|Galerij|Overzicht|Samenvatting|Beschrijving|Specificaties|Eigenschappen|Routebeschrijving|Reisdetails|Openingstijden|Show details|Details|Description|Specifications|Gallery|Summary|Overview");
    }
    static boolean explicitStart(String goal,Phone.Entry first){
        String s=goal.replaceFirst("(?iu)^(?:open|start|ga naar|zoek in|zoek op|vergelijk|controleer in) (?:de app )?","");
        if(s.equals(goal))return false;
        String[] parts=s.split("[^\\p{L}\\p{M}\\p{N}]+",6);
        String name="";
        for(int i=0;i<Math.min(5,parts.length);i++){
            name+=parts[i];if(LiveFast.sameApp(first,name))return true;
        }
        return false;
    }
    // Explicit, freshly submitted text or voice only. Never invoked by an
    // incoming proposal, a drawing, a model reply or a delayed shortcut.
    static boolean quick(String command,List<Moves.Step> steps){
        if(!command.isEmpty())return steps.isEmpty()&&command.matches(
            "home|back|recent|quick|shade|chat|camera|calc|calendar|settings|wifi|bluetooth|volume|sound|display|appsettings|location|notifications|airplane|storage|battery|date");
        if(steps.isEmpty()||steps.size()>Moves.MAX)return false;
        for(Moves.Step s:steps){
            if(s.label!=null)return steps.size()==1&&Live.standard(s.label)!=null;
            if(s.tap()||s.x!=s.u||s.x!=.5f)return false;
        }
        return true;
    }
    static boolean here(String goal){
        if(Live.thisPage(goal)||Live.menuSequence(goal))return true;
        return goal.matches("(?iu)^(?:pauzeer|hervat|speel|bekijk|toon|lees|ga naar|open de knop|tik op|scroll|veeg|zoek hier|zoek naar|zet (?:de |dit |deze )?(?:video|film|filmpje|spraak|ondertiteling))\\b.*");
    }
    void remember(Phone.Entry[] entries){
        for(Phone.Entry e:entries)if(ordinary(e))approved.add(key(e));
    }
    void forgetImages(){images.clear();}
    void forget(){approved.clear();forgetImages();}
    void rememberImages(List<Phone.Entry> chosen){
        if(chosen.isEmpty()||chosen.size()>3)return;
        for(Phone.Entry e:chosen)if(!ordinary(e))return;
        for(Phone.Entry e:chosen)images.add(key(e));
    }
    boolean imagesAllowed(List<Phone.Entry> chosen){
        if(chosen.isEmpty()||chosen.size()>3)return false;
        for(Phone.Entry e:chosen)if(!ordinary(e)||!images.contains(key(e)))return false;
        return true;
    }
    boolean namedWindow(String goal,List<Phone.Entry> chosen,List<Phone.Entry> available){
        return chosen.size()==1&&Live.suggest(goal,available).equals(chosen)&&
            allows(goal,chosen,available,"",true,false);
    }
    static boolean navigation(String goal,Live.Choice choice){
        if(!"named".equals(choice.type)||Live.restricted(goal)||Live.guideOnly(goal)||
            goal.matches("(?iu).*\\b(?:niet|geen|nooit|zonder|tenzij)\\b.*"))return false;
        if(!choice.label.matches("(?iu)Favorieten|Mijn lijst|Afspeellijsten|Categorieën|Bibliotheken|Zoekresultaten|Resultaten|Over deze app|Volgende pagina|Vorige pagina|Favorites|Playlists|Categories|Results"))return false;
        return goal.matches("(?iu)^(?:open|ga naar|tik op|kies|toon) (?:de |het )?(?:knop |tabblad |menu )?"+
            java.util.regex.Pattern.quote(choice.label)+"(?:[.!?]|$| en daarna\\b).*");
    }
    boolean allows(String goal,List<Phone.Entry> chosen,List<Phone.Entry> available,String current){
        return allows(goal,chosen,available,current,false,false);
    }
    boolean allows(String goal,List<Phone.Entry> chosen,List<Phone.Entry> available,String current,
                   boolean allApps,boolean inferred){
        if(chosen.isEmpty()||chosen.size()>3||Live.restricted(goal)||Live.guideOnly(goal))return false;
        if(goal.matches("(?iu).*\\b(?:niet|geen|nooit|zonder|tenzij|don.t|never|avoid|except)\\b.*"))return false;
        List<Phone.Entry> named=Live.suggest(goal,available);
        if(Live.thisPage(goal)&&(chosen.size()!=1||!chosen.get(0).pkg.equals(current)))return false;
        if(named.isEmpty()&&!(allApps&&inferred&&chosen.size()==1)){
            // Contextual commands must actually refer to the current app.
            if(chosen.size()!=1||!chosen.get(0).pkg.equals(current)||
                !goal.matches("(?iu).*\\b(?:hier|dit scherm|deze app|dit menu|in de huidige app)\\b.*")&&
                !(allApps&&here(goal)))return false;
        }else if(!named.isEmpty()&&!named.equals(chosen))return false;
        HashSet<String> unique=new HashSet<>();
        for(Phone.Entry e:chosen){
            if(!ordinary(e)||!available.contains(e)||!unique.add(e.pkg)||!allApps&&!approved.contains(key(e)))return false;
            int n=0;
            for(Phone.Entry installed:available)
                if(installed.labelKey.equals(e.labelKey)||installed.pkg.equals(e.pkg))n++;
            if(n!=1)return false;
        }
        return true;
    }
}
