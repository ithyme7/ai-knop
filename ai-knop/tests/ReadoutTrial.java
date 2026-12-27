package nl.lokaal.aiknop;

import android.graphics.Rect;
import android.os.Build;
import android.os.Looper;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.lang.reflect.Constructor;
import java.util.Arrays;
import org.json.JSONArray;
import org.json.JSONObject;

/** ART, Android framework classes and the installed APK, on generated data
 * only. This test has no Activity, service, Accessibility connection or taps. */
public final class ReadoutTrial {
    private static boolean cards;
    private static LiveScreen reader()throws Exception{
        Live.Run run=new Live.Run("Vergelijk de tijden in Gids",false,true,SystemClock.elapsedRealtime(),true);
        // Access our own construction path without exposing a production
        // factory for creating a screen outside an authorised window.
        Constructor<LiveScreen> ctor=LiveScreen.class.getDeclaredConstructor(int.class,String.class,
            int.class,Rect.class,Live.Run.class,boolean.class,String.class,boolean.class);
        ctor.setAccessible(true);
        LiveScreen s=ctor.newInstance(0,"test.gids",3,new Rect(0,0,1000,1000),run,false,"",true);
        s.masks.add(new Rect(0,0,1000,44));
        return s;
    }
    private static void add(ScreenReadout r,LiveScreen s,ScanText scan,Rect area,String text,
                            boolean heading,boolean offscreen){
        AccessibilityNodeInfo n=AccessibilityNodeInfo.obtain();
        try{
            n.setText(text);n.setBoundsInScreen(area);n.setHeading(heading);
            boolean link=cards&&!heading&&area.left==69&&area.right==780;
            n.setClassName("android.widget.TextView");
            n.setClickable(link);
            n.setEnabled(true);n.setVisibleToUser(true);
            n.getExtras().putBoolean("AccessibilityNodeInfo.offscreen",offscreen);
            Rect actual=new Rect();n.getBoundsInScreen(actual);
            r.offer(n,n.getText(),actual,s.bounds,scan,cards);
        }finally{n.recycle();}
    }
    private static ScreenReadout read(LiveScreen s,JSONArray page,boolean second)throws Exception{
        ScreenReadout r=new ScreenReadout();
        ScanText scan=new ScanText();
        for(int i=0;i<page.length();i++){
            JSONArray row=page.getJSONArray(second?page.length()-1-i:i);
            add(r,s,scan,new Rect(row.getInt(0),row.getInt(1),row.getInt(2),row.getInt(3)),
                    row.getString(5),row.getInt(4)==1,false);
        }
        add(r,s,scan,new Rect(10,10,250,42),"Masked",false,false);
        add(r,s,scan,new Rect(40,55,390,63),"Redaction margin",false,false);
        add(r,s,scan,new Rect(10,825,300,860),second?"New":"Old",false,false);
        add(r,s,scan,new Rect(10,930,300,960),"Outside",false,true);
        r.seal(s);
        return r;
    }
    private static JSONObject run(int repeats,JSONArray pages)throws Exception{
        if(repeats<1||repeats>5000||pages.length()!=3)throw new IllegalArgumentException();
        LiveScreen s=reader();
        long[] times=new long[repeats*3];
        JSONArray output=new JSONArray();
        for(int i=0;i<times.length;i++){
            JSONArray page=pages.getJSONArray(i%3);
            long start=System.nanoTime();
            ScreenReadout a=read(s,page,false),b=read(s,page,true);
            b.pair(a);
            JSONArray observed=b.payload(s.bounds);
            times[i]=System.nanoTime()-start;
            if(observed==null||!observed.toString().equals(page.toString()))
                throw new AssertionError("Unexpected paired labels at index "+i);
            if(i<3)output.put(observed);
        }
        Arrays.sort(times);
        return new JSONObject().put("sdk",Build.VERSION.SDK_INT).put("pairs",times.length)
            .put("p50_us",times[times.length/2]/1000).put("p95_us",times[(times.length-1)*95/100]/1000)
            .put("max_us",times[times.length-1]/1000).put("pages",output);
    }
    public static void main(String[] args){
        try{
            if(Looper.getMainLooper()==null)Looper.prepareMainLooper();
            cards=args.length>1&&"cards".equals(args[1]);
            String data=new BufferedReader(new InputStreamReader(System.in,"UTF-8")).readLine();
            if(data==null||data.length()>16384)throw new IllegalArgumentException();
            System.out.println(run(Integer.parseInt(args[0]),new JSONArray(data)));
        }catch(Throwable failure){
            failure.printStackTrace(System.err);System.exit(1);
        }
    }
}
