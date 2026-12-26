package nl.lokaal.aiknop;

import java.util.*;
import java.util.regex.*;

/**
 * Compile only a fully specified navigation request. No text from an app
 * or a model enters the grammar. Each next instruction names a structural
 * control or one literal content title on a user-approved result page.
 * Never a coordinate, an action outside navigation, or an app.
 * A fresh, unique match is needed before every step. An unsupported clause
 * rejects the WHOLE request so that the model sees every user constraint.
 */
final class ReflexPath {
    private static final Pattern BREAK=Pattern.compile("(?iu)(?:[.,;] *| +)(?:en +)?(?:(?:dan|daarna|vervolgens) +)?(?=(?:open|ga|tik|klik|druk|kies|navigeer|stop)\\b)");
    private static final String DET="(?:(?:de|het) )?(?:(?:knop|tabblad|menuoptie) )?";
    private static final Pattern MOVE=Pattern.compile("(?iu)(open|kies|(?:tik|klik|druk) (?:daarna )?op|(?:ga|navigeer) (?:(?:daar|dan|daarna) )?naar) (?:(?:daarna|vervolgens) )?"+DET+"(.{1,56})");
    private static final Pattern RESULT=Pattern.compile("(?iu)(?:open|ga naar) (?:(?:het |de )?(?:resultaat|artikel|titel|item|detailpagina van) )?(?:‘([^‘’]+)’|“([^“”]+)”|\"([^\"]+)\"|'([^']+)'|«([^«»]+)»)");
    private static final Pattern END=Pattern.compile("(?iu)stop (?:zodra|als|wanneer) (?:je "+DET+"(.{1,56}) ziet|"+DET+"(.{1,56}) (?:zichtbaar|in beeld) is)");
    private static final Pattern SPACES=Pattern.compile("\\s+");
    private static final Pattern BLOCK=Pattern.compile("(?iu)\\b(?:niet|geen|nooit|zonder|anders|alleen|tenzij|behalve|wacht|totdat|nadat|voordat|mits|stoppen|vervolgens niet)\\b");
    static final int COMPLETE=-1,WAIT=-2,FALLBACK=0;
    // Early receipt check only, never a timer-based instruction to click.
    static final int CHECK_AFTER=8;
    final ArrayList<String> steps=new ArrayList<>();
    String marker="";
    boolean tap,extra;
    private boolean openPage;
    private String title="";
    private static String result(String step,String goal,Phone.Entry app){
        Matcher m=RESULT.matcher(step);
        if(!m.matches())return "";
        for(int i=1;i<=m.groupCount();i++){
            String name=m.group(i);
            if(name==null)continue;
            if(name.length()>56||Live.standard(name)!=null||!PhoneUI.title(name)||app.label.equalsIgnoreCase(name)
               ||!new LiveTargets(goal).includes(name))return "";
            return name;
        }
        return "";
    }
    String destination(){
        return title.isEmpty()&&openPage&&at==0&&steps.size()==1&&marker.isEmpty()&&!extra?steps.get(0):null;
    }
    private boolean relocated;
    // A shuffled list invalidates the old proposal. At most once, allow a
    // fresh preview of the same requested title in the same complete list.
    // The new proposal must pass another independent preflight as usual.
    int relocate(LiveScreen before,LiveScreen after,int index){
        if(relocated||title.isEmpty()||at!=steps.size()-1||index<1||
           before.uniqueResult(title)!=index||!before.sameResultList(after))return 0;
        int target=after.uniqueResult(title);
        if(target<1)return 0;
        LiveScreen.Hit old=before.hits.get(index-1),now=after.hits.get(target-1);
        if(!old.sameTarget(now)||target==index&&old.box.equals(now.box))return 0;
        relocated=true;
        return target;
    }
    int at;
    private String previous="";
    private int retries;
    private ReflexPath(){}
    static String label(String word){
        if(word.length()>1&&((word.startsWith("‘")&&word.endsWith("’"))||
              (word.startsWith("\"")&&word.endsWith("\""))||(word.startsWith("'")&&word.endsWith("'"))))
            word=word.substring(1,word.length()-1);
        String label=Live.standard(word);
        // No fuzzy matches, system preferences, actions or media controls.
        if(label==null||!label.equalsIgnoreCase(word)||Live.player(label)||!Live.canShare(label)||
                label.matches("Instellingen|Settings|Thema|Taal|Proefknop|Volgende video|Vorige video"))return "";
        return label;
    }
    static ReflexPath compile(String goal,Phone.Entry app){
        if(goal==null||app==null||goal.length()>12000||BLOCK.matcher(goal).find()||goal.indexOf('?')>=0)return null;
        String s=SPACES.matcher(goal.trim()).replaceAll(" ").replaceFirst("[.!]$","");
        s=s.replaceFirst("(?iu)^(open|kies|ga|navigeer|tik|klik|druk) eerst ","$1 ");
        String[] parts=BREAK.split(s,-1);
        if(parts.length<1||parts.length>258)return null;
        ReflexPath path=new ReflexPath();
        for(int i=0;i<parts.length;i++){
            Matcher end=END.matcher(parts[i]);
            if(i==parts.length-1&&end.matches()){
                path.marker=label(end.group(1)!=null?end.group(1):end.group(2));
                if(path.marker.isEmpty()||path.steps.contains(path.marker))return null;
                break;
            }
            if(i==parts.length-1){
                path.title=result(parts[i],goal,app);
                if(!path.title.isEmpty()){
                    if(path.steps.size()>=256)return null;
                    path.tap=false;path.steps.add(path.title);break;
                }
            }
            Matcher m=MOVE.matcher(parts[i]);
            if(!m.matches())return null;
            String name=label(m.group(2));
            if(i==0&&m.group(1).equalsIgnoreCase("open")&&app.label.equalsIgnoreCase(m.group(2))){
                if(parts.length==1||!name.isEmpty())return null;
                continue;
            }
            if(name.isEmpty()||path.steps.size()==256||
                    !path.steps.isEmpty()&&path.steps.get(path.steps.size()-1).equals(name))return null;
            path.openPage=m.group(1).matches("(?iu)open|ga naar|navigeer naar");
            path.tap=m.group(1).matches("(?iu)(?:tik|klik|druk) (?:daarna )?op");
            path.steps.add(name);
        }
        return path.steps.isEmpty()?null:path;
    }
    /** Return a 1-based visible index. Never increment the program counter
     * until Android has actually accepted the matching action. */
    int next(LiveScreen s){
        if(!s.plainPage()||!title.isEmpty()&&!s.resultScope())return FALLBACK;
        if(!marker.isEmpty()){
            int m=s.navigation(marker);
            if(m<0)return FALLBACK;
            if(m>0){
                // The user explicitly said to stop as soon as this is visible.
                if(s.key().equals(previous))return FALLBACK;
                return s.fresh(s.hits.get(m-1))?COMPLETE:FALLBACK;
            }
        }
        if((at>0||extra)&&s.key().equals(previous))return waitOrFallback();
        if(at==steps.size()){
            if(!marker.isEmpty())return waitOrFallback();
            if(!title.isEmpty())return s.resultHeading(title)?COMPLETE:waitOrFallback();
            if(tap||s.heading(steps.get(at-1)))return COMPLETE;
            return waitOrFallback();
        }
        boolean content=at==steps.size()-1&&!title.isEmpty();
        int index=content?s.uniqueResult(title):s.navigation(steps.get(at));
        if(index<0)return FALLBACK;
        if(index==0)return at>0||extra?waitOrFallback():FALLBACK;
        return index;
    }
    private int waitOrFallback(){return retries++<3?WAIT:FALLBACK;}
    int backoff(){return retries==1?42:retries==2?94:192;}
    void visitedMenu(LiveScreen s){
        previous=s.key();extra=true;retries=0;
    }
    void committed(LiveScreen screen){
        previous=screen.key();at++;retries=0;
    }
    String proof(){
        return !marker.isEmpty()?"Knop ‘"+marker+"’ zichtbaar":tap?
            "Tik bevestigd en scherm veranderd":"Paginatitel ‘"+steps.get(at-1)+"’ zichtbaar";
    }
    String receipt(){
        return "Lokale navigatie, "+at+" van "+steps.size()+" tikken uitgevoerd. Laatste doel ‘"+
             steps.get(at-1)+"’. Controleer het scherm en vervolg zonder herhaling.";
    }
}
