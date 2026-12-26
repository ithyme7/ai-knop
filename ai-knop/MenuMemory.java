package nl.lokaal.aiknop;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

/**
 * Learn a single extra menu hop, never an action on content. This class
 * receives only the current run's approved package and scanned controls.
 * The persistent key is a digest of a fixed vocabulary, not a screen.
 */
final class MenuMemory {
    interface Store {
        int read(String key);
        void put(String key,int via);
        void remove(String key);
    }
    static final String[] MENUS={"Menu","Meer opties","More options"};
    static final String[] PAGES={"Overzicht","Bibliotheek","Collecties","Ontdekken","Verkennen",
        "Informatie","Help","Details","Kaart","Afbeeldingen","Zoekresultaten","Home","Startpagina",
        "Overview","Library","Explore","Images","Search results","Geschiedenis","Bekijk alles"};
    private final Store store;
    private final String app;
    private String previous,source,target,expected,used;
    private int via,chosen;
    private boolean offered;
    private String provisional;
    private int candidate;
    private final LinkedHashMap<String,Integer> verified=new LinkedHashMap<>();
    MenuMemory(Store store,String pkg){this.store=store;app=pkg;}
    private static int id(String[] names,String text){
        for(int i=0;i<names.length;i++)if(names[i].equals(text))return i+1;
        return 0;
    }
    private static boolean navigationOnly(LiveScreen s){
        if(!s.plainPage())return false;
        for(Live.Choice item:s.options)
            if(!item.type.equals("nav")&&!item.type.equals("search")&&
               !item.type.equals("back")&&!item.type.equals("scroll"))return false;
        return true;
    }
    private String shape(LiveScreen s){
        if(!app.equals(s.pkg)||!navigationOnly(s))return null;
        long mask=0;
        for(LiveScreen.Hit h:s.hits){
            if(!h.option.type.equals("nav"))continue;
            String name=h.option.label;
            int bit=id(MENUS,name);
            if(bit==0){
                int page=id(PAGES,name);
                if(page==0)return null;
                bit=MENUS.length+page;
            }
            if(s.navigation(name)<=0||s.duplicates(h)!=1)return null;
            mask|=1L<<bit;
        }
        return mask==0?null:Long.toString(mask,36);
    }
    private String key(String signature,String name){
        if(signature==null||id(PAGES,name)==0)return null;
        try{
            byte[] data=MessageDigest.getInstance("SHA-256").digest(
                ("menu1/"+app+"/"+signature+"/"+name).getBytes(StandardCharsets.UTF_8));
            StringBuilder k=new StringBuilder("v1_");
            for(int i=0;i<16;i++){
                k.append(Character.forDigit((data[i]>>>4)&15,16));
                k.append(Character.forDigit(data[i]&15,16));
            }
            return k.toString();
        }catch(Exception e){return null;}
    }
    /** At most one learned hop, and only before the user's requested
     * destination has appeared. Any deviation expires it immediately. */
    int suggest(LiveScreen s,String destination){
        if(offered||destination==null||s.navigation(destination)!=0)return 0;
        offered=true;
        String k=key(shape(s),destination);
        if(k==null)return 0;
        int n=store.read(k);
        if(n<1||n>MENUS.length)return 0;
        int index=s.navigation(MENUS[n-1]);
        if(index<=0)return 0;
        used=k;expected=destination;chosen=n;
        return index;
    }
    boolean validHint(LiveScreen s,int index){
        return chosen>0&&used!=null&&used.equals(key(shape(s),expected))&&
            store.read(used)==chosen&&s.navigation(expected)==0&&s.navigation(MENUS[chosen-1])==index;
    }
    void discard(){
        if(used!=null)store.remove(used);
        used=expected=null;chosen=0;forgetPending();
    }
    void forgetPending(){
        previous=source=target=provisional=null;via=candidate=0;
    }
    // Called after Android accepted the step on the validated second scan.
    // The following observation must still confirm a changed destination.
    void accepted(LiveScreen s,LiveScreen.Hit h){
        String name=h.option.label;
        if(!"nav".equals(h.option.type)||!app.equals(s.pkg)||!navigationOnly(s)||s.navigation(name)<=0){
            forgetPending();return;
        }
        if(source!=null&&previous!=null&&!s.key().equals(previous)&&via>0&&id(PAGES,name)>0&&
           (Long.parseLong(source,36)&(1L<<(MENUS.length+id(PAGES,name))))==0){
            provisional=key(source,name);candidate=via;target=name;
        }else{provisional=null;candidate=0;target=null;}
        via=id(MENUS,name);
        source=via==0?null:shape(s);previous=s.key();
        if(name.equals(expected)){used=expected=null;chosen=0;}
    }
    void observed(LiveScreen s){
        if(!app.equals(s.pkg)){forgetPending();return;}
        if(provisional==null||s.loading()||s.key().equals(previous))return;
        // A newly visible title, or disappearance of the invoked button on
        // a genuinely different page. Evidence is released only on success.
        if(s.plainPage()&&(s.heading(target)||s.navigation(target)==0)&&!s.hits.isEmpty()&&verified.size()<8)
            verified.put(provisional,candidate);
        provisional=null;candidate=0;
    }
    void save(){
        for(Map.Entry<String,Integer> item:verified.entrySet())
            store.put(item.getKey(),item.getValue());
        verified.clear();
    }
}
