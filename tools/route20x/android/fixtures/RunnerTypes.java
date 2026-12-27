package nl.lokaal.aiknop;

import android.graphics.Rect;
import java.util.*;

// Deliberately minimal, host-only types. These verify the actual bridge's
// orchestration and failures, not Android or the production grammar.
final class Phone {
    static final class Entry { final String pkg; Entry(String p){pkg=p;} }
}
final class DirectAccess {
    static boolean ordinary(Phone.Entry e){return e!=null&&"fixture".equals(e.pkg);}
    static boolean task(String g,List<Phone.Entry> e){return e.size()==1&&ordinary(e.get(0));}
}
final class GoalInput { static boolean consequence(String g){return false;} }
final class ReflexPath {
    static ReflexPath compile(String g,Phone.Entry e){return "open Bibliotheek".equals(g)?new ReflexPath():null;}
    String destination(){return "Bibliotheek";}
}
final class Live {
    static boolean restricted(String goal){return false;}
    static boolean guideOnly(String goal){return false;}
    static final class Choice {
        final String type,label;
        Choice(String t,String l){type=t;label=l;}
        boolean same(Choice o){return type.equals(o.type)&&label.equals(o.label);}
    }
    static final class Decision {
        final String action,text;
        final boolean local;
        final int index;
        boolean verified;
        int markerIndex;
        Decision(String a,int i,int x,int y,String v,String t,boolean local){action=a;index=i;text=t;this.local=local;}
        boolean allowed(String goal,List<Choice> options,boolean watch,boolean vision) {
            return !watch&&verified&&local&&index>0&&index<=options.size()&&markerIndex>0&&markerIndex<=options.size()&&
                index!=markerIndex&&"nav".equals(options.get(index-1).type)&&"nav".equals(options.get(markerIndex-1).type);
        }
    }
}
final class LiveScreen {
    static final class Hit {
        final Live.Choice option;
        final Object control,origin;
        final Rect box;
        final int action,app;
        Hit(String type,String label,boolean actual) {
            option=new Live.Choice(type,label);control=actual?new Object():null;origin=control;
            box=actual?new Rect(0,0,20,20):null;action=actual?16:0;app=0;
        }
    }
    final String pkg="fixture",scene;
    final int index=0,window=12;
    final Rect bounds=new Rect(0,0,100,100);
    final ArrayList<Hit> hits=new ArrayList<>();
    final ArrayList<Live.Choice> options=new ArrayList<>();
    final Set<Integer> masks=new HashSet<>();
    boolean demo,watch,reading,drafting,vision=true,loading,nonMenu;
    String title="";
    LiveScreen(String scene,String...labels){
        this.scene=scene;
        for(String l:labels)add(new Hit("nav",l,true));
        add(new Hit("back","Eén scherm terug",false));
    }
    void add(Hit h){hits.add(h);options.add(h.option);}
    boolean plainPage(){return !demo&&!watch&&!loading;}
    boolean heading(String name){return title.equals(name);}
    boolean lookaheadMenu(){return plainPage()&&!nonMenu&&masks.isEmpty();}
    boolean loadingCaption(){return loading;}
    int duplicates(Hit h){
        int count=0;for(Hit a:hits)if(a.option.same(h.option))count++;return count;
    }
    int navigation(String label){
        int i=0;
        for(int p=0;p<hits.size();p++)if(label.equals(hits.get(p).option.label)){
            if(i!=0||!"nav".equals(hits.get(p).option.type))return -1;
            i=p+1;
        }
        return i;
    }
    String key(){return scene;}
    boolean sameLookaheadMenu(LiveScreen other,Live.Decision d){
        if(other==null||!lookaheadMenu()||!other.lookaheadMenu()||!key().equals(other.key())||
                hits.size()!=other.hits.size())return false;
        for(int i=0;i<hits.size();i++)if(!hits.get(i).option.same(other.hits.get(i).option))return false;
        return d.markerIndex!=d.index;
    }
}
