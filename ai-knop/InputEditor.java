package nl.lokaal.aiknop;

import android.graphics.Rect;
import android.os.*;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.ArrayDeque;
import java.util.function.BooleanSupplier;
import static android.view.accessibility.AccessibilityNodeInfo.*;

/** A one-use convenience in the official Actions v2 editor. Only the empty,
 * explicitly titled action field may receive the single generated test click.
 * No global gestures, other preferences, access dialogs or consent controls.
 * The plugin's own final save remains available to the user. */
final class InputEditor {
    private final Controls c;
    private final DeviceCheck host;
    private final String command;
    private final BooleanSupplier active;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private boolean closed,opened,typed;
    private int attempts,priorFlags=-1,lastWindow=-1;
    InputEditor(Controls c,DeviceCheck h,String cmd,BooleanSupplier ready){
        this.c=c;host=h;command=cmd;active=ready;
    }
    void start(){ui.postDelayed(this::probe,460);}
    void close(){closed=true;ui.removeCallbacksAndMessages(null);}
    private static String text(CharSequence s){
        return s==null||s.length()>100?"":s.toString().trim();
    }
    private static boolean title(String s){
        return s.equalsIgnoreCase("Actions To Perform")||s.equalsIgnoreCase("Uit te voeren acties");
    }
    private boolean belongs(AccessibilityNodeInfo n){
        return n!=null&&n.getWindowId()==c.targetId&&n.getPackageName()!=null&&
            InputTrial.PKG.contentEquals(n.getPackageName())&&!LiveScreen.secret(n);
    }
    private boolean current(AccessibilityNodeInfo n){
        if(!active.getAsBoolean()||!belongs(n)||!n.refresh()||!belongs(n)||!n.isVisibleToUser()||
           !n.isEnabled()||n.isCheckable()||c.window(false,InputTrial.PKG,true)==null)return false;
        Rect box=new Rect();n.getBoundsInScreen(box);
        return !box.isEmpty()&&c.targetBounds.contains(box.centerX(),box.centerY())&&c.clearTarget(box,false);
    }
    private boolean empty(AccessibilityNodeInfo n){
        return n.isEditable()&&(n.isShowingHintText()||n.getText()==null||n.getText().length()==0);
    }
    private void probe(){
        if(closed||!active.getAsBoolean())return;
        if(++attempts>55){host.measure("manual",1);close();return;}
        try{
            AccessibilityNodeInfo root=c.window(true,InputTrial.PKG,true);
            if(root==null){
                if(lastWindow>=0&&attempts>8){close();return;}
                ui.postDelayed(this::probe,360);return;
            }
            if(!belongs(root)){close();return;}
            lastWindow=c.targetId;
            ArrayDeque<AccessibilityNodeInfo> q=new ArrayDeque<>();q.add(root);
            int items=0,titles=0,editors=0;boolean ready=false,has=false,features=false;
            AccessibilityNodeInfo field=null,entry=null,ok=null;
            while(!q.isEmpty()){
                AccessibilityNodeInfo n=q.removeFirst();
                if(++items>230||!belongs(n)){close();return;}
                if(!n.isVisibleToUser())continue;
                if(n.isEditable()){
                    editors++;field=n;
                    has=command.contentEquals(n.getText()==null?"":n.getText());
                }else{
                    String a=text(n.getText()),d=text(n.getContentDescription());
                    if(title(a)||title(d)){titles++;entry=n;}
                    if("AutoInput Actions v2".equalsIgnoreCase(a)||"AutoInput Actions v2".equalsIgnoreCase(d)||
                       "Actions v2".equalsIgnoreCase(a))ready=true;
                    if(a.equalsIgnoreCase("Check Millis")||a.equalsIgnoreCase("Not In AutoInput")||
                       a.equalsIgnoreCase("Separator")||a.equalsIgnoreCase("Helper"))features=true;
                    if(a.equalsIgnoreCase("OK")&&"android.widget.Button".contentEquals(n.getClassName()))ok=n;
                }
                if(n.getChildCount()>90){close();return;}
                for(int j=0;j<n.getChildCount();j++){
                    AccessibilityNodeInfo child=n.getChild(j);
                    if(child!=null)q.add(child);
                }
            }
            int flags=(titles==1?1:0)+(ready?2:0)+(editors==1?4:0)+(features?8:0)+
                (has?16:0)+(ok!=null?32:0)+(opened?64:0)+(typed?128:0);
            if(flags!=priorFlags){host.measure("helper",flags);priorFlags=flags;}
            if(titles==1&&editors==0&&!opened&&!typed&&(ready||features)){
                AccessibilityNodeInfo hit=entry;
                for(int j=0;j<3&&belongs(hit)&&!hit.isClickable();j++)hit=hit.getParent();
                if(belongs(hit)&&hit.isClickable()&&!hit.isEditable()&&current(hit)&&current(entry)&&
                   (title(text(entry.getText()))||title(text(entry.getContentDescription())))){
                    opened=true;
                    hit.performAction(ACTION_CLICK);
                }
            }else if(titles==1&&editors==1&&field!=null&&current(field)){
                if(!typed&&empty(field)&&field.getActionList().contains(AccessibilityAction.ACTION_SET_TEXT)){
                    Bundle args=new Bundle();args.putCharSequence(ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,command);
                    typed=field.performAction(ACTION_SET_TEXT,args);
                    if(!typed){close();return;}
                }else if(typed&&has&&ok!=null&&current(ok)&&"OK".equalsIgnoreCase(text(ok.getText()))&&
                         ok.isClickable()&&command.equals(text(field.getText()))){
                    // OK here only completes the verified text input within the editor.
                    ok.performAction(ACTION_CLICK);host.measure("filled",1);close();return;
                }
            }
            ui.postDelayed(this::probe,420);
        }catch(RuntimeException ex){close();}
    }
}
