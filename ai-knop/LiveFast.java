package nl.lokaal.aiknop;
import java.util.*;
import java.util.regex.*;

/** A narrow local path for the two unambiguous tasks with a known destination.
 * It cannot invent a query or a new package. No language model is involved. */
final class LiveFast {
    private static final Pattern MULTI=Pattern.compile("(?iu)\\b(en|dan|daarna|vervolgens|maar|zodra|tot(dat)?|daar|ook|als|anders|open|kies|selecteer|ga|toon|klik|tik|veeg|scroll|geef|leg uit|vertel|controleer|speel|zet|zoek|vind|bekijk|kopieer|lees|wat|waarom|hoe|wie|welke|hoeveel|waar|help|schrijf|druk|stop|vergelijk|wijs)\\b|[,.!?\\n;:()\\[\\]{}]");
    final String query;final Phone.Entry app;
    private LiveFast(Phone.Entry e,String q){app=e;query=q;}
    static boolean sameApp(Phone.Entry e,String name){
        if(name.isEmpty())return false;
        String key=Phone.key(name),alias=Aliases.packages.get(key);
        if(alias!=null)return alias.equals(e.pkg);
        return (e.labelKey.equals(key)||e.appKey.equals(key))&&key.length()>=2;
    }
    static LiveFast parse(String goal,Phone.Entry app){
        if(Live.restricted(goal)||Live.blocked(app.pkg,app.label))return null;
        if(goal.matches("(?iu).*[\\n;!?.,].+"))return null;
        String name=Phone.requested(goal);
        if(sameApp(app,name))return new LiveFast(app,"");
        Goal g=Goal.local(goal);
        if(g==null||!g.action.equals("search")||!sameApp(app,g.app)||
                !Live.maySearch(goal,g.value)||MULTI.matcher(g.value).find())return null;
        String clean=goal.replaceFirst("[.!?]+$","");
        Matcher launch=Pattern.compile("(?iu)^(?:open|start) (?:de app )?(.+?) en (?:dan |daarna )?(?:zoek|vind) (.+)$").matcher(clean);
        if(launch.matches()&&(!sameApp(app,launch.group(1))||!launch.group(2).replaceFirst("(?iu)^naar ","").equalsIgnoreCase(g.value)))return null;
        if(clean.matches("(?iu).*[;:!?].*")||g.value.length()>72)return null;
        return new LiveFast(app,g.value);
    }
    // A literal first search may be dispatched before consulting the model.
    // Do not turn the rest of the goal into search text, or complete the task.
    private static String head(String goal){
        if(Live.restricted(goal)||Live.guideOnly(goal)||
            goal.matches("(?iu).*\\b(?:niet|geen|nooit|zonder|tenzij|als|indien|of|behalve)\\b.*"))return "";
        Matcher m=Pattern.compile("(?iu)^((?:(?:open|start) [^,;!?]+? en (?:dan |daarna )?)?(?:zoek|vind) [^,;!?]+?)"+
            "(?:,? en (?:dan |daarna )?|,? daarna |,? vervolgens )"+
            "(?:open|tik|kies|lees|ga|toon|bekijk|kijk|bepaal|onderzoek|vergelijk|controleer|geef|zoek|vertel|vat|scroll)\\b.+$").matcher(goal);
        return m.matches()?m.group(1):"";
    }
    // Skip the separate chat router only for a literal first query in a
    // known app. LivePanel still resolves the installed app and full scope.
    static boolean searchTask(String goal){
        if(!Live.multiStep(goal))return false;
        String first=head(goal);
        if(first.isEmpty())return false;
        Goal g=Goal.local(first);
        return g!=null&&"search".equals(g.action)&&!g.app.isEmpty()&&
            Aliases.packages.containsKey(Phone.key(g.app))&&!MULTI.matcher(g.value).find()&&
            g.value.length()<=72&&Live.maySearch(goal,g.value);
    }
    static String firstSearch(String goal,Phone.Entry app){
        String start=head(goal);
        if(start.isEmpty())return "";
        LiveFast first=parse(start,app);
        return first!=null&&!first.query.isEmpty()&&Live.maySearch(goal,first.query)?first.query:"";
    }
    String preview(){
        return query.isEmpty()?"Open "+app.label+" en controleer of die vooraan staat.":
            "Zoek ‘"+query+"’ in "+app.label+" en controleer of de zoekterm verschijnt.";
    }
    /** Only compare a user-supplied query to on-device content. Don't send
     * unrelated words or private search history, even on a partial match. */
    static final class Evidence {
        static final int NONE=0,FIELD=1,LABEL=2,CONTENT=3;
        private final Pattern pattern;
        private final String query;
        private int found;
        Evidence(String query){
            this.query=query;
            pattern=query.isEmpty()?null:Pattern.compile("(?iu)(?<![\\p{L}\\p{N}])"+Pattern.quote(query)+"(?![\\p{L}\\p{N}])");
        }
        void see(CharSequence text,boolean field){
            if(pattern==null||text==null||text.length()==0||text.length()>600||found==CONTENT)return;
            if(!pattern.matcher(text).find())return;
            int value=field?FIELD:query.equalsIgnoreCase(text.toString().trim())?LABEL:CONTENT;
            found=Math.max(found,value);
        }
        int state(){return found;}
        String describe(){
            if(pattern==null)return "";
            switch(found){
                case CONTENT:return "De zoekterm komt voor in de tekst op de pagina.";
                case LABEL:return "De zoekterm staat op de pagina.";
                case FIELD:return "Ik zie de zoekterm alleen in een invoerveld.";
                default:return "Ik kan de zoekterm op dit scherm niet bevestigen.";
            }
        }
    }
}
