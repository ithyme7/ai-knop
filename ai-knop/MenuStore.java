package nl.lokaal.aiknop;

import android.content.Context;
import android.content.SharedPreferences;
import java.util.Map;

/** Private, small, versioned storage for structural menu transitions. */
final class MenuStore implements MenuMemory.Store {
    static final String SETTING="localMenus";
    private static final long WEEK=7L*24*3600*1000;
    private static final int CAP=64;
    private final Context app;
    MenuStore(Context c){app=c;}
    private SharedPreferences data(){return app.getSharedPreferences("navigation_hints",Context.MODE_PRIVATE);}
    private boolean enabled(){
        SharedPreferences p=app.getSharedPreferences("controls",Context.MODE_PRIVATE);
        return p.getBoolean(SETTING,true)&&p.getBoolean("direct",true)&&p.getBoolean("allApps",true);
    }
    static void clear(Context c){new MenuStore(c).data().edit().clear().apply();}
    static boolean command(Context c,String raw){
        if(raw.length()>35)return false;
        String s=raw.trim().toLowerCase(java.util.Locale.ROOT);
        if(!s.equals("routes uit")&&!s.equals("routes aan")&&!s.equals("routes wissen"))return false;
        if(!s.endsWith("wissen"))c.getSharedPreferences("controls",Context.MODE_PRIVATE).edit()
            .putBoolean(SETTING,s.endsWith("aan")).apply();
        if(!s.endsWith("aan"))clear(c);
        return true;
    }
    static int via(long encoded,long now){
        int id=(int)(encoded&7);
        long age=now-(encoded>>>3);
        return age>=0&&age<WEEK&&id>0&&id<=MenuMemory.MENUS.length?id:0;
    }
    public int read(String key){
        try{
            if(!enabled())return 0;
            long val=data().getLong(key,0);
            int i=via(val,System.currentTimeMillis());
            if(i==0&&val!=0)remove(key);
            return i;
        }catch(RuntimeException e){return 0;}
    }
    public void put(String key,int via){
        try{
            if(!enabled()||via<1||via>MenuMemory.MENUS.length||!key.matches("v1_[0-9a-f]{32}"))return;
            SharedPreferences p=data();SharedPreferences.Editor edit=p.edit();
            long now=System.currentTimeMillis(),oldest=Long.MAX_VALUE;
            String drop=null;int kept=0;
            for(Map.Entry<String,?> entry:p.getAll().entrySet()){
                if(key.equals(entry.getKey()))continue;
                Object raw=entry.getValue();
                if(!(raw instanceof Long)||via((Long)raw,now)==0){edit.remove(entry.getKey());continue;}
                kept++;
                if((Long)raw<oldest){oldest=(Long)raw;drop=entry.getKey();}
            }
            if(kept>=CAP&&drop!=null)edit.remove(drop);
            edit.putLong(key,(now<<3)|via).apply();
        }catch(RuntimeException ignored){}
    }
    public void remove(String key){
        try{data().edit().remove(key).apply();}catch(RuntimeException ignored){}
    }
}
