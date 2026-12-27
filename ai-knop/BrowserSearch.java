package nl.lokaal.aiknop;
import java.util.*;

/** Ask the selected browser to run a web search with the user's search
 * engine. Do not write to an address bar or construct a navigation URL. */
final class BrowserSearch {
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
    // A public query is data for the already resolved WEB_SEARCH activity.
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
        private Plan(String source,List<Phone.Entry> apps,int at,List<String> queries){
            goal=source;browser=apps.get(at).pkg;index=at;
            terms=Collections.unmodifiableList(new ArrayList<>(queries));
        }
        static Plan from(String goal,List<Phone.Entry> apps,List<String> queries){
            int at=destination(apps);
            if(at<0||queries==null||queries.isEmpty()||queries.size()>3||!GoalInput.allowed(goal))return null;
            HashSet<String> seen=new HashSet<>();
            List<String> accepted=new ArrayList<>();
            for(String term:queries){
                if(!safe(term))continue;
                if(!seen.add(term.toLowerCase(Locale.ROOT)))return null;
                accepted.add(term);
            }
            return accepted.isEmpty()?null:new Plan(goal,apps,at,accepted);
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
