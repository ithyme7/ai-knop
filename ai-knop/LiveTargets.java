package nl.lokaal.aiknop;

import java.util.*;
import java.util.regex.*;

/** Match only names explicitly supplied in the current goal. A match always
 * returns the user's own spelling. Raw labels, substrings, surrounding text
 * and names from a previous exchange never leave the device this way. */
final class LiveTargets {
    private static final Pattern NAME=Pattern.compile("[\\p{L}][\\p{L}\\p{M}\\p{N} '-]{1,54}[\\p{L}\\p{M}\\p{N}]");
    private static final Pattern QUOTED=Pattern.compile("(?<![\\p{L}\\p{N}])[\"'‘“«]([^\"'‘’“”«»]{3,56})[\"'’”»](?![\\p{L}\\p{N}])");
    private static final Pattern NAMED=Pattern.compile("(?iu)\\b(?:knop|tabblad|menuoptie|kop|titel|tik op|klik op|ga naar|kies|open) "+
        "(?:(?:de|het) )?(?:(?:knop|tabblad|menuoptie) )?([^.!?,;]{3,56}?)(?=\\s+(?:en|of|daarna|zodra|als|ziet|zichtbaar|in beeld|stop|dan|om|in|op|aan|staat|is)\\b|[.!?,;]|$)");
    private static final Pattern VISIBLE=Pattern.compile("(?iu)\\b(?:als|zodra|wanneer|tot|totdat) (?:je )?([^.,?!;]{3,116}?) (?:ziet|zichtbaar (?:is|zijn|wordt)|in beeld (?:is|zijn|komt))\\b");
    private final Map<String,String> names=new LinkedHashMap<>();
    LiveTargets(String goal){
        Live.ScrollGoal marker=Live.ScrollGoal.parse(goal);
        if(marker!=null)put(marker.label);
        Matcher m=QUOTED.matcher(goal);
        while(m.find())put(m.group(1));
        m=VISIBLE.matcher(goal);
        while(m.find())for(String label:m.group(1).split("(?iu) en "))
            put(label.replaceFirst("(?iu)^(?:de |het )?(?:knop |tabblad |titel |kop )?",""));
        m=NAMED.matcher(goal);
        while(m.find())put(m.group(1));
    }
    private void put(String label){
        String s=label.trim();
        if(names.size()>=6||!NAME.matcher(s).matches()||!Live.canShare(s)||
             s.matches("(?iu)(?:een|die|deze|daar|dat|het|iets|alles doen|daarna|dan|iets anders|andere|die andere|volgende)"))return;
        names.put(s.toLowerCase(Locale.ROOT),s);
    }
    String match(CharSequence observed){
        if(names.isEmpty()||observed==null||observed.length()>60)return null;
        return names.get(observed.toString().trim().toLowerCase(Locale.ROOT));
    }
    boolean includes(String label){return label!=null&&label.equals(match(label));}
}
