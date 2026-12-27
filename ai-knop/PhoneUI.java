package nl.lokaal.aiknop;

import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityNodeInfo.AccessibilityAction;
import android.text.InputType;
import java.util.regex.Pattern;

/** Local checks for model choices. A window image does not grant permission
 * to type anywhere, perform a raw coordinate tap, or press an editor's Send. */
final class PhoneUI {
    private static final Pattern SEARCH=Pattern.compile("(?iu)^(?:zoek|zoeken|search|search here|doorzoek)(?: (?:in|op|naar|for|within) .{1,40})?[. …]*$");
    private static final Pattern SEARCH_ID=Pattern.compile("(?i).*(?:^|/)(?:search_src_text|search_input|search_query|search_field|search_box|search_edit_text|searchtext|searchfield)$");
    private static final Pattern UNSAFE=Pattern.compile("(?iu)\\b(?:url|website|address|adres|bericht|message|mail|chat|password|pin|ontvanger|recipient|send|verzend\\w*|verstuur\\w*|post|comment|reactie|reply|code|naam|login|account)\\b");
    static String label(CharSequence t){return t==null?"":t.toString().trim();}
    private static final Pattern TIME=Pattern.compile("(?iu)^(?:[-−]?\\d{1,3}:\\d{2}(?::\\d{2})?)(?:\\s*(?:/|van|of)\\s*\\d{1,3}:\\d{2}(?::\\d{2})?)?$");
    static boolean playbackProgress(CharSequence cls,String name){
        return "android.widget.SeekBar".equals(cls)||"android.widget.ProgressBar".equals(cls)||TIME.matcher(name).matches();
    }
    static boolean searchField(AccessibilityNodeInfo n){
        if(!n.isEditable()||!n.isVisibleToUser()||!n.isEnabled()||LiveScreen.secret(n)||
           (n.getInputType()&InputType.TYPE_TEXT_FLAG_MULTI_LINE)!=0)return false;
        String hint=label(n.getHintText()),desc=label(n.getContentDescription()),id=label(n.getViewIdResourceName());
        if(UNSAFE.matcher(hint+" "+desc+" "+id.replace('_',' ')).find()||
            Live.privateText(hint)||Live.privateText(desc))return false;
        return SEARCH.matcher(hint).matches()||SEARCH.matcher(desc).matches()||SEARCH_ID.matcher(id).matches();
    }
    static boolean searchKey(AccessibilityNodeInfo n,String query){
        int key=searchAction(n,query);
        return key>0&&n.performAction(key);
    }
    // Only the original blank field may briefly lack the dispatched value.
    // A changed nonempty value, unsafe key or lost focus is a hard stop.
    static final int TEXT_PENDING=-2;
    static int searchAction(AccessibilityNodeInfo n,String query){
        if(n==null||!n.refresh()||!searchField(n)||!n.isFocused()||query.isEmpty())return -1;
        int key=0;
        for(AccessibilityAction a:n.getActionList()){
            if(a.getId()!=AccessibilityAction.ACTION_IME_ENTER.getId())continue;
            String name=label(a.getLabel());
            if(key!=0||!name.isEmpty()&&!SEARCH.matcher(name).matches())return -1;
            key=a.getId();
        }
        CharSequence value=n.isShowingHintText()?null:n.getText();
        if(value==null||value.length()==0)return TEXT_PENDING;
        return query.contentEquals(value)?key:-1;
    }
    // A title must name the content itself. A menu command, an icon with
    // unknown effect and a row with another interactive target are different.
    private static final Pattern COMMAND=Pattern.compile("(?iu)\\b(?:ok|yes|ja|volgende|next|continue|doorgaan|ga door|start|uitvoeren|run|activeren|enable|disable|cancel|annuleer|stop|sluiten|close|starten|start|edit|wijzig|bewerken|toevoegen|add|abonneren|like|vind ik leuk|machtigen|connect|verbinden|openen met|downloaden|delen|wijzigen|selecteer|installeren|meld|inschrijven|bevestigen|goedkeuren|versturen|registreer|ondertekenen|opslaan|bewaar|synchroniseren|checkout|copy|kopieer|plak|aanzetten|uitzetten|wissen|verwijderen|volgen|ontvolgen|favoriet|like|dislike|apply|toepassen|akkoord|eens|acceptatie|afwijzen|weigeren|open in|koppel|koppelen|koop|bestellen|doorgaan|inloggen|uitloggen|log in|sign in|registreren|opslaan|download|kopiëren|uitvoeren|uitschakelen|inschakelen|schakel|wijzigen|selecteren|open met|plaats|aanmelden|afmelden|starten|activate|cancel|unsubscribe|register|allow|agree|reset|clear|uninstall|update|turn on|turn off|open with|connect|submit|publish|join|switch|toggle|call|book now|dismiss|block|herstellen|uitnodigen|lid worden|reageren|klikken|doe mee|verder|nieuw|new|aanvragen|maak|maken|stoppen|meer informatie over rechten)\\b");
    private static final Pattern TITLE=Pattern.compile("\\p{L}{2}");
    static boolean title(String s){
        return s.length()>=3&&Live.canShare(s)&&!"Pictogram".equals(s)&&
             TITLE.matcher(s).find()&&!COMMAND.matcher(s).find();
    }
    private static boolean sameApp(AccessibilityNodeInfo root,AccessibilityNodeInfo child){
        return child!=null&&root.getWindowId()==child.getWindowId()&&child.getPackageName()!=null&&
            child.getPackageName().toString().contentEquals(root.getPackageName());
    }
    private static boolean plain(AccessibilityNodeInfo n){
        return !n.isCheckable()&&!n.isEditable()&&!LiveScreen.secret(n)&&
            !Live.privateText(n.getContentDescription())&&!Live.privateText(n.getText());
    }
    private static boolean matches(AccessibilityNodeInfo n,String name,boolean emptyOk){
        String text=label(n.getText()),desc=label(n.getContentDescription());
        return (emptyOk||!text.isEmpty()||!desc.isEmpty())&&
            (text.isEmpty()||text.equalsIgnoreCase(name))&&(desc.isEmpty()||desc.equalsIgnoreCase(name));
    }
    private static boolean passive(AccessibilityNodeInfo n){
        String cls=label(n.getClassName());
        return cls.equals("android.view.View")||cls.equals("android.widget.TextView")||
            cls.equals("android.view.ViewGroup")||cls.equals("android.widget.FrameLayout")||
            cls.equals("android.widget.LinearLayout")||cls.equals("android.widget.RelativeLayout")||
            cls.equals("android.widget.ImageView")||cls.equals("androidx.cardview.widget.CardView")||
            cls.equals("androidx.constraintlayout.widget.ConstraintLayout");
    }
    // Check ALL children, including controls that didn't fit in the model's
    // options. Bound the total work and fail closed on mixed or mutable rows.
    private static boolean simpleCard(AccessibilityNodeInfo row,AccessibilityNodeInfo origin){
        java.util.ArrayDeque<AccessibilityNodeInfo> q=new java.util.ArrayDeque<>();
        q.add(row);int left=12;boolean found=false;
        while(!q.isEmpty()){
            AccessibilityNodeInfo n=q.removeFirst();
            if(n.equals(origin))found=true;
            int k=n.getChildCount();
            if(k>left||Thread.currentThread().isInterrupted())return false;
            left-=k;
            for(int i=0;i<k;i++){
                AccessibilityNodeInfo ch=n.getChild(i);
                if(!sameApp(row,ch)||!plain(ch)||!passive(ch)||ch.isClickable()||ch.isScrollable())return false;
                String t=label(ch.getText()),d=label(ch.getContentDescription());
                if(!t.isEmpty()&&(!Live.canShare(t)||COMMAND.matcher(t).find())||
                   !d.isEmpty()&&(!Live.canShare(d)||COMMAND.matcher(d).find()))return false;
                q.add(ch);
            }
        }
        return found;
    }
    // Some lists and WebViews expose their result titles as Button instead
    // of TextView. Keep this permission separate from the local title matcher.
    // An ambiguous action, a dialog button or a composite control still needs review.
    private static final Pattern ACTION_BUTTON=Pattern.compile("(?iu)\\b(?:actie|action|nee|no|klaar|done|ja|yes|doe|doen|probeer|proberen|try|voltooi\\w*|finish|authorize|toegang|access|geef|bied|claim|openen met|verdergaan|verzenden|bewaar\\w*|export\\w*|import\\w*|wijzig\\w*|apply|meld\\w*|beschikbaar stellen|verstuur\\w*|lock|unlock|ontgrendel\\w*|abonnement|bestel\\w*|winkelwagen|cart|log ?in|register|approve|decline|confirm\\w*|unsubscribe|opslaan|allow|agree|accept\\w*|oké|bevestig\\w*|toestemming|akkoord|wachtwoord|inschrijven|inschakelen|install\\w*|doorgaan|permissie\\w*|update\\w*)\\b");
    static boolean resultButton(AccessibilityNodeInfo node,AccessibilityNodeInfo origin,String text){
        if(node==null||!node.equals(origin)||!"android.widget.Button".equals(node.getClassName())||
           !node.isEnabled()||!node.isVisibleToUser()||!node.isClickable()||node.isScrollable()||
           node.getChildCount()!=0||!plain(node)||!matches(node,text,false)||!title(text)||
           ACTION_BUTTON.matcher(text).find())return false;
        AccessibilityNodeInfo p=node.getParent();
        for(int i=0;i<16&&p!=null;i++,p=p.getParent()){
            if(!sameApp(node,p)||!plain(p)||p.isClickable())return false;
            String cls=label(p.getClassName());
            if(p.isScrollable()||cls.equals("android.webkit.WebView")||cls.equals("android.widget.ListView")||
               cls.equals("android.widget.GridView")||cls.endsWith(".RecyclerView")||
               cls.equals("android.widget.TabWidget"))return true;
        }
        return false;
    }
    static final int LIST=1,PAGE=2;
    static int contentKind(AccessibilityNodeInfo n,AccessibilityNodeInfo origin,String text,boolean task){
        if(n==null||origin==null||!n.isEnabled()||!n.isVisibleToUser()||!n.isClickable()||
           n.isScrollable()||!plain(n)||!title(text)||!passive(n)||
           !matches(n,text,true)||!matches(origin,text,false)||!sameApp(n,origin))return 0;
        boolean leaf=n.equals(origin)&&n.getChildCount()==0&&
            ("android.widget.TextView".equals(n.getClassName())||"android.view.View".equals(n.getClassName()));
        if(!leaf&&(!task||!simpleCard(n,origin)))return 0;
        AccessibilityNodeInfo p=n.getParent();
        for(int i=0;i<(task?16:4)&&p!=null;i++,p=p.getParent()){
            if(!sameApp(n,p)||!plain(p))return 0;
            if(p.isScrollable())return leaf&&i<4?LIST:PAGE;
            if(task){
                String cls=label(p.getClassName());
                if(cls.equals("android.webkit.WebView")||cls.equals("android.widget.ListView")||
                   cls.equals("android.widget.GridView")||cls.endsWith(".RecyclerView"))return PAGE;
            }
        }
        return 0;
    }
    static boolean content(AccessibilityNodeInfo n,String text){
        return contentKind(n,n,text,false)==LIST;
    }
    static int scale(int pixel,int start,int length){
        return Math.max(0,Math.min(1000,Math.round((pixel-start)*1000f/Math.max(1,length))));
    }
}
