package nl.lokaal.aiknop;
import android.app.Activity;
import android.content.Intent;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.*;
import android.widget.*;
import static android.view.ViewGroup.LayoutParams.*;

/** Non-exported test activity. Only synthetic buttons in this activity may
 * change during its test. The second exercise needs separate on-device
 * consent for images, which is never inferred from an intent extra. */
public final class LiveLab extends Activity {
    private static LiveLab current;
    private LinearLayout board;
    private boolean foreground,began,arming;
    private int generation;
    private int page,variant,green,secondGreen;
    private boolean color,speed;
    private Detour detour;
    static boolean detouring(){return ready()&&current.detour!=null;}
    private static final String[] ROUTE={"Menu","Overzicht","Bibliotheek","Collecties","Ontdekken","Verkennen",
        "Informatie","Details","Weergave","Tabbladen","Vandaag","Week","Maand","Kaart","Bekijk alles",
        "Geschiedenis","Lijst","Raster","Zoekresultaten","Afbeeldingen","Taal","Instellingen","Thema","Info"};
    private boolean chain;
    static boolean longTest(){return ready()&&current.chain;}
    static int actions(){return longTest()?ROUTE.length:detouring()?3:2;}
    private String goal(){return chain?"Kies "+String.join(", kies ",ROUTE)+", stop zodra je de knop Meer opties ziet.":
        detour!=null?Live.DETOUR_GOAL:color?Live.COLOR_GOAL:Live.DEMO_GOAL;}
    static boolean quick(){return ready()&&current.speed&&!current.color;}
    private String expected="",firstHit="",secondHit="";
    static boolean permitted(boolean image,String goal){
        return ready()&&current.began&&current.color==image&&
            current.goal().equals(goal);
    }
    static boolean ready(){return current!=null&&current.foreground&&current.hasWindowFocus()&&!current.isFinishing();}
    static boolean solved(){return ready()&&current.page==(current.chain?ROUTE.length:2);}
    static boolean accepts(String label){
        if(longTest())return current.began&&current.page<ROUTE.length&&ROUTE[current.page].equals(label);
        return ready()&&current.began&&current.page<2&&(current.detour!=null?
            current.detour.accepts(label):current.expected.equals(label));
    }
    static void launch(Activity owner,boolean start){
        if(!owner.hasWindowFocus()||Controls.busy())return;
        owner.startActivity(new Intent(owner,LiveLab.class).putExtra("synthetic",start));
    }
    static void launchChain(Activity owner){
        if(!owner.hasWindowFocus()||Controls.busy())return;
        owner.startActivity(new Intent(owner,LiveLab.class).putExtra("synthetic",true).putExtra("chain",true));
    }
    static void launchSpeed(Activity owner){
        if(!owner.hasWindowFocus()||Controls.busy())return;
        owner.startActivity(new Intent(owner,LiveLab.class).putExtra("synthetic",true).putExtra("quick",true));
    }
    static void launchDetour(Activity owner){
        if(!owner.hasWindowFocus()||Controls.busy())return;
        owner.startActivity(new Intent(owner,LiveLab.class).putExtra("synthetic",true).putExtra("detour",true));
    }
    static void previewColor(Activity owner){
        if(!owner.hasWindowFocus()||Controls.busy())return;
        owner.startActivity(new Intent(owner,LiveLab.class).putExtra("showColor",true));
    }
    static void result(boolean ok,int count,int elapsed){
        if(current!=null&&current.foreground)current.finished(ok&&solved()&&count==actions(),elapsed);
    }
    static void again(){if(ready()){if(current.color)current.consent();else current.start();}}
    private int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
    private TextView text(String s,int size,int color){
        TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);
        t.setPadding(0,dp(4),0,dp(5));board.addView(t,new LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));return t;
    }
    private Button button(String name,boolean highlight,Runnable action){
        Button b=new Button(this);b.setAllCaps(false);b.setTextSize(17);b.setText(name);
        b.setTextColor(highlight?Main.INK:Color.WHITE);
        GradientDrawable bg=new GradientDrawable();bg.setCornerRadius(dp(15));bg.setColor(highlight?Main.MINT:Main.SURFACE);b.setBackground(bg);
        b.setOnClickListener(v->action.run());b.setPadding(dp(8),dp(6),dp(8),dp(6));
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(MATCH_PARENT,dp(59));p.topMargin=dp(10);board.addView(b,p);return b;
    }
    private void badge(String label){text(label,15,Main.MINT).setTypeface(Typeface.DEFAULT_BOLD);}
    public void onCreate(Bundle state){
        super.onCreate(state);variant=(int)(android.os.SystemClock.elapsedRealtime()%2);
        ScrollView scroll=new ScrollView(this);scroll.setBackgroundColor(Main.NAVY);
        board=new LinearLayout(this);board.setOrientation(LinearLayout.VERTICAL);
        board.setPadding(dp(22),dp(124),dp(22),dp(30));
        scroll.addView(board);setContentView(scroll);
        if(getIntent().getBooleanExtra("showColor",false)){consent();return;}
        intro();
        if(state==null&&getIntent().getBooleanExtra("synthetic",false)){
            chain=getIntent().getBooleanExtra("chain",false);
            speed=chain||getIntent().getBooleanExtra("quick",false);
            if(!speed&&getIntent().getBooleanExtra("detour",false))detour=new Detour(0);
            int token=++generation;
            board.postDelayed(()->{if(token==generation&&!color)start();},410);
        }
    }
    private void intro(){
        detour=null;chain=color=speed=false;began=false;generation++;board.removeAllViews();
        badge("AI-KNOP    /    LIVE PROEF");
        text("Volg de aanwijzer",26,Color.WHITE).setTypeface(Typeface.DEFAULT_BOLD);
        text("Kies een proef. De gewone en snelle proef gebruiken twee tikken. De lange proef controleert 24 stappen.",17,Main.LIGHT);
        text("Alleen de vaste oefenzin en standaardknoppen van deze proef gaan naar Codex. Andere apps en vensterbeelden staan uit.",15,Main.LIGHT);
        button("Proef met Codex",true,()->{detour=null;chain=speed=false;start();});
        button("Snelle proef",false,()->{detour=null;chain=false;speed=true;start();});
        button("Lange proef  ·  24 tikken",false,()->{detour=null;speed=chain=true;start();});
        text("Snel volgt de genoemde knoppen lokaal. Als er twijfel is, kijkt Codex mee via de knopnamen.",14,Main.LIGHT);
        button("Omwegproef",false,()->{chain=color=speed=false;detour=new Detour(0);start();});
        text("Codex zoekt zelf de kleurinstellingen. Eén ingang doet expres niets. Kan hij een andere vinden?",14,Main.LIGHT);
        button("Kleurproef met beeld",false,this::consent);
        button("Sluit proef",false,this::finish);
    }
    private void consent(){
        detour=null;chain=false;
        generation++;began=false;color=speed=false;board.removeAllViews();
        badge("AI-KNOP    /    KLEURPROEF");
        text("Volg het groen",26,Color.WHITE).setTypeface(Typeface.DEFAULT_BOLD);
        text("De groene knop wisselt van plek. Codex bekijkt de kleur, kiest een knop en controleert het volgende scherm.",17,Main.LIGHT);
        text("Met Deel + start deel je via Termux de vaste opdracht, knopnamen en beelden van alleen dit oefenvenster met Codex. Twee tikken. STOP breekt de proef af.",16,0xffffd78c);
        button("Deel + start",true,()->{
            if(!ready()||Controls.busy())return;
            if(Controls.instance==null||!LiveImage.available(Controls.instance)){
                Toast.makeText(this,"Vensterbeeld is niet beschikbaar.",Toast.LENGTH_SHORT).show();return;
            }
            color=true;start();
        }).setFilterTouchesWhenObscured(true);
        button("Zonder beeld oefenen",false,this::intro);button("Sluit proef",false,this::finish);
    }
    private void start(){
        if(!ready()||Controls.busy())return;
        if(!ModelLink.live()||Controls.instance==null){
            Toast.makeText(this,"Zet Bediening aan en kies in Termux AI → l.",Toast.LENGTH_LONG).show();return;
        }
        java.util.Random random=new java.util.Random();
        if(detour!=null)detour=new Detour(random.nextInt(6));
        variant=random.nextInt(3);green=random.nextInt(3);secondGreen=(green+1+random.nextInt(2))%3;
        firstHit=secondHit="";page=0;began=true;arming=true;drawPage();
        int token=++generation;
        Controls.instance.layout(Controls.VERIFY);
        board.postDelayed(()->{
            Controls c=Controls.instance;
            if(token!=generation||c==null||!arming||!began)return;
            arming=false;
            if(!ready()||c.mode!=Controls.VERIFY){stopped();if(c.mode==Controls.VERIFY)c.cancel(null);return;}
            if(c.window(true)==null||!getPackageName().equals(c.targetPackage)){
                began=false;intro();c.cancel("Open de proef opnieuw.");return;
            }
            String name="Oefenscherm";
            Phone.Entry entry=new Phone.Entry(name,name,getPackageName(),getClass().getName());
            c.live.start(goal(),new Phone.Entry[]{entry},false,color,false,true);
        },175);
    }
    private void drawPage(){
        if(chain){
            board.removeAllViews();badge("LANGE PROEF    /    "+page+" VAN "+ROUTE.length);
            text(page==ROUTE.length?"Eindcontrole":"Alleen oefenknoppen",24,Color.WHITE).setTypeface(Typeface.DEFAULT_BOLD);
            text("De volgende knop wisselt van plek. Je kunt op elk moment op STOP tikken.",16,Main.LIGHT);
            final int step=page;
            String[] options={page<ROUTE.length?ROUTE[page]:"Meer opties","Help","Zoeken"};
            for(int i=0;i<options.length;i++){
                String name=options[(i+variant+step)%options.length];
                button(name,false,()->{
                    if(page!=step||!accepts(name)||Controls.instance==null||!Controls.instance.live.demo())return;
                    page++;drawPage();
                });
            }
            return;
        }
        if(detour!=null){
            board.removeAllViews();badge("OMWEGPROEF    /    "+(page+1)+" VAN 3");
            text(new String[]{"Mijn overzicht","Kies een ingang","Uiterlijk"}[page],25,Color.WHITE).setTypeface(Typeface.DEFAULT_BOLD);
            text("Codex zoekt zelf de kleurinstellingen. De eerste ingang in het tweede menu doet niets.",16,Main.LIGHT);
            for(String label:detour.choices())button(label,false,()->{
                if(!accepts(label)||Controls.instance==null||!Controls.instance.live.demo())return;
                detour.choose(label);
                if(page!=detour.page()){page=detour.page();drawPage();}
            });
            text("STOP breekt de proef af.",14,Main.LIGHT);return;
        }
        board.removeAllViews();badge((speed?"SNELLE PROEF":color?"KLEURPROEF":"LIVE PROEF")+"    /    "+(page+1)+" VAN 3");
        text(color?(page<2?"Welke knop is groen?":"Doel in beeld"):new String[]{"Mijn overzicht","In de bibliotheek","Mijn collecties"}[page],25,Color.WHITE).setTypeface(Typeface.DEFAULT_BOLD);
        text(color?"De kleur bepaalt de volgende stap.":"Het doel is Meer opties zichtbaar maken.",16,Main.LIGHT);
        String[][] pages={{"Zoeken","Bibliotheek","Help"},{"Startpagina","Help","Collecties"},{"Meer opties","Startpagina","Zoeken"}};
        String[] labels=pages[page];
        int target=page==0?green:secondGreen;
        expected=page==2?"":color?labels[(target+variant)%3]:page==0?"Bibliotheek":"Collecties";
        for(int i=0;i<3;i++){
            String label=labels[(i+variant)%labels.length];
            Button b=button(label,false,()->{
                if(!accepts(label)||Controls.instance==null||!Controls.instance.live.demo())return;
                if(page==0)firstHit=label;else secondHit=label;
                page++;drawPage();
            });
            if(color&&page<2&&target==i){
                GradientDrawable hot=new GradientDrawable();hot.setCornerRadius(dp(15));hot.setColor(0xff36f54e);b.setBackground(hot);
                b.setTextColor(Main.INK);
            }
        }
        text("Tik op de rode STOP om meteen af te breken.",14,Main.LIGHT);
    }
    private void finished(boolean ok,int elapsed){
        began=false;board.removeAllViews();badge("LIVE PROEF    /    RESULTAAT");
        text(ok?"Doel bereikt":"Proef gestopt",25,Color.WHITE);
        String route=chain?ROUTE.length+" tikken en eindcontrole in ":detour!=null?detour.summary()+"Drie tikken in ":firstHit+" → "+secondHit+" → Meer opties. Twee tikken in ";
        text(ok?route+Live.duration(elapsed)+".":"Er zijn geen stappen meer actief.",17,Main.LIGHT);
        button("Opnieuw",true,LiveLab::again);button("Naar AI-knop",false,this::finish);
    }
    static void disarm(){
        LiveLab x=current;
        if(x==null)return;
        x.generation++;
        if(x.arming){x.arming=false;stopped();}
    }
    static void stopped(){
        LiveLab x=current;
        if(x!=null&&x.began&&x.foreground)x.finished(false,0);
    }
    public void onResume(){super.onResume();foreground=true;current=this;if(began)intro();}
    public void onPause(){
        foreground=false;generation++;
        if(arming&&Controls.instance!=null&&Controls.instance.mode==Controls.VERIFY)Controls.instance.cancel(null);
        arming=false;
        if(current==this)current=null;
        if(Controls.instance!=null&&Controls.instance.live.demo())Controls.instance.cancel(null);
        began=false;super.onPause();
    }
}
