package nl.lokaal.aiknop;
import java.util.*;

/** Scoped browser actions. No address bar writes, page-provided URLs,
 * model-chosen hosts, or switch of provider without an explicit choice. */
final class BrowserSearch {
    static final String DIRECT="Google resultaten openen in deze browser";
    static final String ENDPOINT="https://www.google.com/search?q=";
    // Prefer a single, explicitly selected browser. Never choose between
    // browsers using app labels, model-proposed package names or page text.
    static int destination(List<Phone.Entry> apps){
        int found=-1;
        HashSet<String> names=new HashSet<>();
        for(int i=0;i<apps.size();i++){
            Phone.Entry app=apps.get(i);
            if(!names.add(app.label.toLowerCase(Locale.ROOT)))return -1;
            if(!action(app.pkg,"").isEmpty()){
                if(found>=0)return -1;
                found=i;
            }
        }
        return found;
    }
    // A public query is data, never a URL, package name or executable.
    // Validate its shape and privacy here. Command and button classifiers
    // are for executable controls, never for interpreting this payload.
    static boolean safe(String term){
        return Assistant.clean(term,72)&&term.length()>=3&&!GoalInput.containsPrivateData(term)
            &&term.matches("[\\p{L}\\p{N}]+(?: [\\p{L}\\p{N}]+){0,11}")
            &&!term.matches("(?iu).*(?:\\d{5}|\\p{L}{26}|\\b(?:otp|pin|token|secret|iban|api key)\\b).*");
    }
    static final class Plan {
        final String goal,browser;
        final int index;
        final List<String> terms;
        final boolean google;
        private Plan(String source,List<Phone.Entry> apps,int at,List<String> queries,boolean google){
            this.google=google;
            goal=source;browser=apps.get(at).pkg;index=at;
            terms=Collections.unmodifiableList(new ArrayList<>(queries));
        }
        static Plan from(String goal,List<Phone.Entry> apps,List<String> queries){
            return from(goal,apps,queries,false);
        }
        static Plan from(String goal,List<Phone.Entry> apps,List<String> queries,boolean google){
            int at=destination(apps);
            if(at<0||queries==null||queries.isEmpty()||queries.size()>3||!GoalInput.allowed(goal))return null;
            HashSet<String> seen=new HashSet<>();
            List<String> accepted=new ArrayList<>();
            for(String term:queries){
                if(!safe(term))continue;
                if(!seen.add(term.toLowerCase(Locale.ROOT)))return null;
                accepted.add(term);
            }
            return accepted.isEmpty()?null:new Plan(goal,apps,at,accepted,google);
        }
        boolean permits(String source,String pkg,int at,String term){
            return index==at&&browser.equals(pkg)&&goal.equals(source)&&terms.contains(term)&&safe(term);
        }
    }
    static String action(String pkg,String normal){
        switch(pkg){
            case "com.android.chrome":
            case "com.sec.android.app.sbrowser":
            case "org.mozilla.firefox":
            case "com.microsoft.emmx":
                return "android.intent.action.WEB_SEARCH";
            default:return normal;
        }
    }
}
