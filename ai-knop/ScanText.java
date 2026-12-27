package nl.lokaal.aiknop;

import java.util.HashMap;
import java.util.Map;
import java.util.HashSet;
import java.util.Set;
import java.util.function.Function;
import java.util.regex.Pattern;

/** Exact text classification, scoped to one complete traversal. Never caches
 * a node, mask, observation, result, permission or editable field value.
 * Long inputs and overflow go through the original classifiers. */
final class ScanText {
    private static final int CAP=256, MAX=100;
    private static final Pattern SPACES=Pattern.compile("\\s+");
    private final Set<String> nonPrivate=new HashSet<>();
    private final Map<String,String> labels=new HashMap<>();
    private final Map<String,String> standard=new HashMap<>();
    private String lastNonPrivate;

    boolean privateText(CharSequence text){
        if(text==null||text.length()==0)return false;
        if(text.length()>MAX)return Live.privateText(text);
        String s=text.toString();
        if(s.equals(lastNonPrivate)||nonPrivate.contains(s)){lastNonPrivate=s;return false;}
        if(Live.privateText(s))return true; // do not retain a sensitive match
        lastNonPrivate=s;
        if(nonPrivate.size()<CAP)nonPrivate.add(s);
        return false;
    }
    private static String memo(Map<String,String> map,String key,Function<String,String> classify){
        String value=map.get(key);
        if(value!=null)return value;
        value=classify.apply(key);
        if(value!=null&&!value.isEmpty()&&map.size()<CAP)map.put(key,value);
        return value;
    }
    private String classifyLabel(String text){
        String s=SPACES.matcher(text.trim()).replaceAll(" ");
        return Live.canShare(s,this)?s:"";
    }
    String label(CharSequence text){
        if(text==null||text.length()==0||text.length()>MAX)return "";
        return memo(labels,text.toString(),this::classifyLabel);
    }
    String standard(String text){
        // Callers supply a label already accepted by the share classifier.
        // Cache misses too: ordinary result names are rarely navigation words.
        if(standard.containsKey(text))return standard.get(text);
        String value=Live.standard(text);
        if(standard.size()<CAP)standard.put(text,value);
        return value;
    }
}
