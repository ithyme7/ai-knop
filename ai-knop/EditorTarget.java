package nl.lokaal.aiknop;
import android.os.Bundle;
import android.text.InputType;
import android.view.accessibility.AccessibilityNodeInfo;
import static android.view.accessibility.AccessibilityNodeInfo.*;
import static nl.lokaal.aiknop.TextCommand.*;

/** Local only. Never read the clipboard. All editor operations are native Android actions. */
final class EditorTarget {
    final String pkg;
    private final String before,hint;
    final int start,end,length;
    private final AccessibilityNodeInfo node;
    static String hints(AccessibilityNodeInfo n){
        return String.valueOf(n.getHintText())+" "+String.valueOf(n.getContentDescription())+" "+String.valueOf(n.getViewIdResourceName()).replace('_',' ');
    }
    static boolean accepts(AccessibilityNodeInfo n){
        if(n==null||!n.isVisibleToUser()||!n.isEditable()||!n.isEnabled()||n.isCheckable()||LiveScreen.secret(n))return false;
        int type=n.getInputType(),v=type&InputType.TYPE_MASK_VARIATION;
        return (type&InputType.TYPE_MASK_CLASS)==InputType.TYPE_CLASS_TEXT&&
            (v==InputType.TYPE_TEXT_VARIATION_NORMAL||v==InputType.TYPE_TEXT_VARIATION_SHORT_MESSAGE||
             v==InputType.TYPE_TEXT_VARIATION_LONG_MESSAGE||v==InputType.TYPE_TEXT_VARIATION_WEB_EDIT_TEXT)&&TextCommand.plain(hints(n));
    }
    static boolean multiline(AccessibilityNodeInfo n){
        return n!=null&&(n.getInputType()&InputType.TYPE_TEXT_FLAG_MULTI_LINE)!=0;
    }
    static boolean blank(AccessibilityNodeInfo n){
        return accepts(n)&&(n.isShowingHintText()||n.getText()==null||n.getText().length()==0)&&
            n.getActionList().contains(AccessibilityAction.ACTION_SET_TEXT);
    }
    private EditorTarget(AccessibilityNodeInfo n,String text){
        node=n;pkg=n.getPackageName().toString();before=text;length=text.length();hint=hints(n);
        int a=length==0?0:n.getTextSelectionStart(),b=length==0?0:n.getTextSelectionEnd();
        start=Math.min(a,b);end=Math.max(a,b);
    }
    static EditorTarget get(Controls c,boolean pin){
        AccessibilityNodeInfo root=c.window(pin,pin?null:c.targetPackage,true);
        if(root==null||c.getPackageName().equals(c.targetPackage)||Live.blocked(c.targetPackage,c.targetPackage)||
           c.targetPackage.matches("(?i).*(?:terminal|console|shell|termux|keyboard|authenticator).*"))return null;
        AccessibilityNodeInfo n=root.findFocus(FOCUS_INPUT);
        if(n==null||!n.refresh()||!n.isFocused()||!accepts(n)||n.getWindowId()!=c.targetId||
            n.getPackageName()==null||!c.targetPackage.contentEquals(n.getPackageName()))return null;
        CharSequence value=n.isShowingHintText()?null:n.getText();
        if(value!=null&&value.length()>65536)return null;
        return new EditorTarget(n,value==null?"":value.toString());
    }
    private boolean matches(EditorTarget other){
        return other!=null&&node.equals(other.node)&&pkg.equals(other.pkg)&&hint.equals(other.hint)&&before.equals(other.before);
    }
    private boolean range(){return start>=0&&end<=length;}
    boolean follows(EditorTarget now,String typed){
        if(now==null||!node.equals(now.node)||!hint.equals(now.hint)||!pkg.equals(now.pkg)||
           now.end!=now.start||now.start!=length+typed.length()||now.length!=now.start)return false;
        return now.before.startsWith(before)&&now.before.regionMatches(true,length,typed,0,typed.length());
    }
    boolean showKeys(){
        return length==0&&node.refresh()&&node.isFocused()&&accepts(node)&&node.performAction(ACTION_CLICK);
    }
    boolean available(int op){
        switch(op){
            case POINTER:return range()&&start==length&&end==length;
            case START:case END:case ALL:return length>0&&node.getActionList().contains(AccessibilityAction.ACTION_SET_SELECTION);
            case COPY:return range()&&end>start&&node.getActionList().contains(AccessibilityAction.ACTION_COPY);
            case ALL_COPY:return available(ALL);
            case PASTE:return range()&&node.getActionList().contains(AccessibilityAction.ACTION_PASTE);
            case TYPE:return range()&&node.getActionList().contains(AccessibilityAction.ACTION_SET_TEXT);
            default:return false;
        }
    }
    private boolean select(AccessibilityNodeInfo n,int a,int b){
        Bundle args=new Bundle();
        args.putInt(ACTION_ARGUMENT_SELECTION_START_INT,a);
        args.putInt(ACTION_ARGUMENT_SELECTION_END_INT,b);
        return n.performAction(ACTION_SET_SELECTION,args);
    }
    boolean apply(Controls c,int mode,int op,String text){
        if(!c.stopReady()||c.mode!=mode)return false;
        EditorTarget cur=get(c,false);
        if(!matches(cur)||cur.start!=start||cur.end!=end||!cur.available(op)||!c.stopReady()||c.mode!=mode)return false;
        AccessibilityNodeInfo n=cur.node;
        switch(op){
            case ALL:case ALL_COPY:
                if(!select(n,0,length))return false;
                if(op==ALL)return true;
                EditorTarget now=get(c,false);
                return matches(now)&&now.start==0&&now.end==length&&now.available(COPY)&&c.stopReady()&&c.mode==mode&&
                    now.node.performAction(ACTION_COPY);
            case COPY:return n.performAction(ACTION_COPY);
            case PASTE:return n.performAction(ACTION_PASTE);
            case START:return select(n,0,0);
            case END:return select(n,length,length);
            case TYPE:
                if(!TextCommand.safe(text))return false;
                String inserted=before.substring(0,start)+text+before.substring(end);
                if(inserted.length()>65536||inserted.equals(before)||n.getMaxTextLength()>=0&&inserted.length()>n.getMaxTextLength())return false;
                Bundle args=new Bundle();args.putCharSequence(ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,inserted);
                if(!n.performAction(ACTION_SET_TEXT,args))return false;
                EditorTarget updated=get(c,false);
                if(updated==null||!n.equals(updated.node)||!updated.before.equals(inserted))return false;
                if(c.mode==mode&&c.stopReady()&&updated.available(END))select(updated.node,start+text.length(),start+text.length());
                return true;
            default:return false;
        }
    }
}
