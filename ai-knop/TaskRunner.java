package nl.lokaal.aiknop;

import android.app.SearchManager;
import android.content.*;
import android.content.pm.ResolveInfo;
import android.graphics.Rect;
import android.net.Uri;
import android.os.*;
import android.text.InputType;
import android.view.accessibility.*;
import java.util.*;
import static nl.lokaal.aiknop.Controls.*;

/** Only activated from the reviewed Start button. All callbacks, observations
 * and input run in one order on the main looper. No model or network here. */
final class TaskRunner {
    private final Controls c;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private Goal.Run run;
    private TaskCursor cursor;
    private Phone.Entry app;
    private String source;
    private int phase,waits,previousWindow;
    private boolean pinned,choosing,chosen;
    private Rect locked;
    private static final int BEGIN=0,ARRIVE=1,LOCATE=2,INPUT=3,RESULT=4,CHECK=5,SHOW=6;
    private static final int CHANGE=550;
    TaskRunner(Controls c){this.c=c;}
    private long now(){return SystemClock.elapsedRealtime();}
    boolean active(){return run!=null;}
    void stop(){
        if(run!=null)run.stop();
        run=null;timer.removeCallbacksAndMessages(null);locked=null;
        if(cursor!=null)cursor.close();
        cursor=null;app=null;source=null;choosing=chosen=false;
    }
    private void end(String text){c.cancel(text);}
    void start(Goal g,Phone.Entry destination){
        if(!c.stopReady()||c.window(false)==null){end("Controleer het oorspronkelijke scherm.");return;}
        String pkg=destination==null?c.targetPackage:destination.pkg;
        if(Goal.sensitive(pkg)||!Controls.allowed(pkg)||(pkg.equals(c.getPackageName())&&!Practice.ready)
             ||(destination!=null&&Goal.sensitive(destination.label))){
            end("Kies een gewone app voor deze taak.");return;
        }
        stop();source=c.targetPackage;app=destination;
        run=new Goal.Run(g,pkg,now());phase=BEGIN;waits=0;pinned=pkg.equals(source);
        c.layout(TASK);if(run==null||c.closing)return;
        cursor=new TaskCursor(c);
        if(!cursor.attach()){end("Aanwijzer niet beschikbaar.");return;}
        later(375,this::begin);
        Goal.Run current=run;
        timer.postDelayed(()->{if(run==current)end("Tijd verstreken. De taak is gestopt.");},45050);
    }
    private void later(long delay,Runnable action){
        if(run==null)return;
        Goal.Run r=run;long tag=r.id();
        timer.postDelayed(()->{
            if(run!=r||!r.active(tag,now())||c.mode!=TASK)return;
            if(!c.stopReady()){end("STOP is niet bereikbaar.");return;}
            try{action.run();}catch(RuntimeException e){end("Het scherm is veranderd. Taak gestopt.");}
        },delay);
    }
    void event(AccessibilityEvent e){
        if(run==null||e.getEventType()!=AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED)return;
        CharSequence value=e.getPackageName();
        if(value==null)return;
        String pkg=value.toString();
        if(pkg.equals(c.getPackageName())||pkg.equals(run.pkg)||(!pinned&&pkg.equals(source)))return;
        // IMEs and accessibility overlays are not app switches. Decide from
        // the next observation of the foreground application window.
        if(c.mode==TASK&&pinned)later(140,()->{
            if(pinned&&c.window(false,run.pkg,phase==INPUT||phase==RESULT)==null&&phase!=CHECK)
                end("Ander venster. Taak gestopt.");
        });
    }
    private void status(String label){c.second.setText(label);}
    void pause(){
        if(run==null||c.mode!=TASK)return;
        run.pause();cursor.pause(true);c.layout(PAUSED);
    }
    void edit(){
        if(run==null)return;
        if(choosing){resume(true);return;}
        String old=run.goal.original;stop();
        if(c.window(true)==null){end("Open eerst een gewone app.");return;}
        c.draft=old;c.typed=true;c.helper.editGoal();
    }
    void resume(boolean other){
        if(run==null||!run.paused())return;
        if(other)run.other();
        chosen=choosing&&!other;choosing=false;
        if(!run.resume(now())||!c.stopReady()){end("Taak verlopen.");return;}
        c.layout(TASK);if(run==null)return;
        cursor.pause(false);
        if(phase==SHOW){phase=LOCATE;waits=0;}
        later(230,phase==BEGIN?this::begin:this::observe);
    }
    boolean spoken(String text){
        if(run==null||!run.paused())return false;
        String key=Phone.key(Live.addressed(text.trim()));
        if(key.matches("(?:nee)?(?:de|die|een)?(?:andere|volgende)")){resume(true);return true;}
        if(key.matches("ja|doorgaan|gaverder|verder|die|deze|kiesdeze")){resume(false);return true;}
        if(key.matches("pauze|wacht|nee")){c.layout(PAUSED);return true;}
        stop();return false;
    }
    private boolean searchIntent(){
        String pkg=run.pkg;
        Intent intent=new Intent(BrowserSearch.action(pkg,Intent.ACTION_SEARCH)).setPackage(pkg).putExtra(SearchManager.QUERY,run.goal.value);
        if(pkg.equals("com.google.android.apps.maps"))
            intent=new Intent(Intent.ACTION_VIEW,Uri.parse("geo:0,0?q="+Uri.encode(run.goal.value))).setPackage(pkg);
        try{
            ResolveInfo r=c.getPackageManager().resolveActivity(intent,android.content.pm.PackageManager.MATCH_DEFAULT_ONLY);
            if(r==null||r.activityInfo==null||!r.activityInfo.exported||!pkg.equals(r.activityInfo.packageName))return false;
            c.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_NO_ANIMATION));
            return true;
        }catch(RuntimeException denied){return false;}
    }
    private void begin(){
        if(c.window(false)==null){end("Oorspronkelijk scherm niet meer zichtbaar.");return;}
        boolean search=run.goal.action.equals("search");
        if(search&&searchIntent()){
            phase=RESULT;pinned=false;status("Zoeken…");later(650,this::observe);return;
        }
        if(!pinned){
            if(app==null||!PhoneApps.start(c,app)){end("De app kan niet worden geopend.");return;}
            phase=ARRIVE;status("Openen…");later(450,this::observe);
        }else{phase=LOCATE;observe();}
    }
    private void observe(){
        boolean keyboard=phase==INPUT||phase==RESULT;
        AccessibilityNodeInfo root=c.window(!pinned||phase==CHECK,run.pkg,keyboard);
        if(root==null){
            if((!pinned||phase==CHECK||phase==INPUT)&&++waits<20){later(240,this::observe);return;}
            end("Ik kan het juiste scherm niet controleren. Taak gestopt.");return;
        }
        if(!run.valid(run.id(),now(),c.targetPackage,c.stopReady())){end("Taak gestopt.");return;}
        pinned=true;
        if(phase==ARRIVE){
            phase=LOCATE;waits=0;later(330,this::observe);return;
        }
        if(phase==INPUT){fill(root);return;}
        if(phase==RESULT){
            if(queryVisible(root)){
                status("Gevonden");later(1100,()->end("Zoekterm zichtbaar. Controleer de resultaten."));return;
            }
            if(++waits<=13){later(285,this::observe);return;}
            end("Zoekopdracht doorgegeven. Ik kon de resultaten niet controleren.");return;
        }
        if(phase==CHECK){
            boolean changed=previousWindow!=c.targetId||hits(root,run.goal.value).isEmpty();
            if(changed){end("De knop is geopend. Het scherm is veranderd.");return;}
            if(++waits<5){later(250,this::observe);return;}
            end("Er is getikt. Ik zie geen duidelijke verandering.");return;
        }
        locate(root);
    }
    private boolean queryVisible(AccessibilityNodeInfo root){
        for(AccessibilityNodeInfo n:root.findAccessibilityNodeInfosByText(run.goal.value)){
            if(!validNode(n))continue;
            if(c.matches(n.getText(),run.goal.value)||c.matches(n.getContentDescription(),run.goal.value)){
                Rect rect=bound(n);if(rect!=null)cursor.aim(rect);
                return true;
            }
        }
        return false;
    }
    private boolean validNode(AccessibilityNodeInfo n){
        return n!=null&&n.isVisibleToUser()&&!n.isPassword()&&n.getWindowId()==c.targetId
                &&n.getPackageName()!=null&&run.pkg.contentEquals(n.getPackageName());
    }
    private Rect bound(AccessibilityNodeInfo n){
        Rect r=new Rect();n.getBoundsInScreen(r);
        return !r.isEmpty()&&c.field.contains(r.centerX(),r.centerY())?r:null;
    }
    private static final class Hit{
        final AccessibilityNodeInfo node;
        final Rect rect;
        Hit(AccessibilityNodeInfo node,Rect rect){this.node=node;this.rect=rect;}
    }
    private ArrayList<Hit> hits(AccessibilityNodeInfo root,String value){
        String[] words=value.matches("(?iu)zoeken?|zoek|search")?new String[]{"Zoeken","Zoek","Search"}:new String[]{value};
        ArrayList<Hit> list=new ArrayList<>();HashSet<Rect> used=new HashSet<>();
        for(String word:words)for(AccessibilityNodeInfo hit:root.findAccessibilityNodeInfosByText(word)){
            if(list.size()>=8)break;
            if(!validNode(hit)||hit.isEditable()||!hit.isEnabled()||
               (!c.matches(hit.getText(),word)&&!c.matches(hit.getContentDescription(),word)))continue;
            AccessibilityNodeInfo button=hit;
            for(int i=0;i<3&&button!=null&&!button.isClickable();i++)button=button.getParent();
            if(!validNode(button)||!button.isClickable()||button.isCheckable()||button.isEditable()||!button.isEnabled())continue;
            Rect r=bound(hit);if(r!=null&&used.add(r))list.add(new Hit(button,r));
        }
        list.sort(Comparator.comparingInt((Hit h)->h.rect.top).thenComparingInt(h->h.rect.left));
        return list;
    }
    private interface Accept{boolean keep(AccessibilityNodeInfo node);}
    private AccessibilityNodeInfo unique(AccessibilityNodeInfo root,Accept match){
        ArrayDeque<AccessibilityNodeInfo> q=new ArrayDeque<>();q.add(root);
        AccessibilityNodeInfo found=null;int visits=0;
        long until=SystemClock.uptimeMillis()+145;
        while(!q.isEmpty()){
            if(++visits>125||SystemClock.uptimeMillis()>until)return null;
            AccessibilityNodeInfo n=q.removeFirst();
            if(!validNode(n))continue;
            if(match.keep(n)){
                if(found!=null)return null;
                found=n;
            }
            if(n.getChildCount()>90||q.size()+n.getChildCount()>130)return null;
            for(int i=0;i<n.getChildCount();i++){AccessibilityNodeInfo child=n.getChild(i);if(child!=null)q.add(child);}
        }
        return found;
    }
    private AccessibilityNodeInfo editBox(AccessibilityNodeInfo root){
        return unique(root,n->{
            if(!n.isEditable()||!n.isEnabled()||n.isPassword()||!n.getActionList().contains(AccessibilityNodeInfo.AccessibilityAction.ACTION_SET_TEXT))return false;
            if((n.getInputType()&InputType.TYPE_TEXT_FLAG_MULTI_LINE)!=0)return false;
            String hint=String.valueOf(n.getHintText()),desc=String.valueOf(n.getContentDescription());
            String pattern="(?iu)^(?:zoek|zoeken|search)(?: (?:in|op|naar|for) .{1,40})?[. …]*$";
            return (hint.matches(pattern)||desc.matches(pattern))&&(n.isShowingHintText()||n.getText()==null||n.getText().length()==0);
        });
    }
    private void fill(AccessibilityNodeInfo root){
        AccessibilityNodeInfo field=editBox(root);
        if(field==null){
            if(++waits<=6){later(235,this::observe);return;}
            end("Geen leeg zoekveld met een herkenbare naam. Ik stop hier.");return;
        }
        Bundle text=new Bundle();text.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,run.goal.value);
        if(!c.stopReady()||!field.refresh()||!validNode(field)||field.isPassword()||
            (!field.isShowingHintText()&&field.getText()!=null&&field.getText().length()>0)||
            !field.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT,text)){
            end("Het zoekveld is niet meer beschikbaar.");return;
        }
        phase=RESULT;waits=0;status("Controleren");later(570,this::observe);
    }
    private void locate(AccessibilityNodeInfo root){
        boolean search=run.goal.action.equals("search");
        if(search&&editBox(root)!=null){phase=INPUT;waits=0;fill(root);return;}
        String name=search?"Zoeken":run.goal.value;
        ArrayList<Hit> list=hits(root,name);
        status("Kijken…");
        if(list.isEmpty()){
            if(++waits<=2){later(260,this::observe);return;}
            if(search||!run.scroll(run.id(),now())){end("Ik vond ‘"+name+"’ niet. Er is niets aangetikt.");return;}
            AccessibilityNodeInfo container=unique(root,n->n.isScrollable()&&n.isEnabled()&&
                 n.getActionList().contains(AccessibilityNodeInfo.AccessibilityAction.ACTION_SCROLL_FORWARD)
                 &&bound(n)!=null);
            if(container==null||!c.stopReady()||!container.performAction(AccessibilityNodeInfo.ACTION_SCROLL_FORWARD)){
                end("Geen eenduidig gebied om verder te scrollen.");return;
            }
            status("Scroll "+run.page());waits=0;later(640,this::observe);return;
        }
        Hit hit=list.get(run.index(list.size()));
        if(chosen&&locked!=null&&!locked.equals(hit.rect)){end("De knop is verplaatst. Kies opnieuw.");return;}
        cursor.aim(hit.rect);status("Gevonden");
        if(list.size()>1&&!chosen){
            locked=new Rect(hit.rect);choosing=true;pause();
            if(run!=null){c.first.setText("Kies "+(run.index(list.size())+1));c.second.setText("Andere");}
            return;
        }
        if("find".equals(run.goal.action)){
            phase=SHOW;status("Hier");later(3600,()->end("‘"+name+"’ aangewezen."));return;
        }
        status("Tikken…");
        later(770,()->{
            AccessibilityNodeInfo fresh=c.window(false,run.pkg,false);
            if(fresh==null){end("Het scherm is veranderd.");return;}
            ArrayList<Hit> check=hits(fresh,name);
            if(check.size()!=list.size()){end("Het aantal knoppen veranderde.");return;}
            Hit current=check.get(run.index(check.size()));
            if(!current.rect.equals(hit.rect)||!current.node.equals(hit.node)||!c.stopReady()||
                !current.node.performAction(AccessibilityNodeInfo.ACTION_CLICK)){
                end("Ik kan deze knop niet meer veilig kiezen.");return;
            }
            cursor.hide();previousWindow=c.targetId;phase=search?INPUT:CHECK;
            pinned=false;waits=0;status("Controleren");later(CHANGE,this::observe);
        });
    }
}
