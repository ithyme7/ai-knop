package nl.lokaal.aiknop;
import android.content.Context;
import android.graphics.Color;
import android.text.Layout;
import android.text.StaticLayout;
import android.view.*;
import android.widget.*;
import static android.view.ViewGroup.LayoutParams.*;

/** Content height comes from the actual font and wrapping. The grip can
 * resize only this answer, never the keyboard, STOP or a different app. */
final class ReplyBox extends LinearLayout {
    final TextView message;
    final ScrollView scroll;
    final LinearLayout content;
    private EditText editor;
    private final TextView paste,copy;
    private ImageView image;
    private Runnable another;
    final Runnable resize;
    private int rows,user,start,max,width,measured;
    private float from;
    private int d(int n){return Neon.dp(getContext(),n);}
    private TextView control(String name,String hint){
        TextView t=new TextView(getContext());
        t.setText(name);t.setContentDescription(hint);t.setTextColor(Neon.ICE);
        t.setGravity(Gravity.CENTER);t.setTextSize(14);t.setMaxLines(1);
        t.setAutoSizeTextTypeUniformWithConfiguration(11,14,1,2);
        t.setClickable(true);t.setFocusable(true);t.setFilterTouchesWhenObscured(true);
        t.setBackground(Neon.surface(getContext(),Neon.WELL,Neon.LINE,13));
        return t;
    }
    private LayoutParams keySize(){
        LayoutParams p=new LayoutParams(d(78),d(40));
        p.setMargins(d(5),d(4),d(5),d(4));return p;
    }
    void editWith(EditText value){editor=value;paste.setVisibility(value==null?INVISIBLE:VISIBLE);}
    ReplyBox(Context ctx,Runnable fit){
        super(ctx);resize=fit;setOrientation(VERTICAL);
        setBackground(Neon.surface(ctx,Neon.PANEL,Neon.LINE,16));
        FrameLayout grip=new FrameLayout(ctx);
        View handle=new View(ctx);handle.setBackground(Neon.gradient(ctx,Neon.ICE,Neon.VIOLET,3));
        grip.addView(handle,new FrameLayout.LayoutParams(d(46),d(4),Gravity.CENTER));
        grip.setContentDescription("Sleep om het antwoord groter of kleiner te maken. Tik voor automatische hoogte.");
        grip.setOnClickListener(v->{user=0;resize.run();});
        grip.setOnTouchListener((v,e)->{
            switch(e.getActionMasked()){
                case MotionEvent.ACTION_DOWN:
                    from=e.getRawY();start=getHeight();v.getParent().requestDisallowInterceptTouchEvent(true);return true;
                case MotionEvent.ACTION_MOVE:
                    if(Math.abs(e.getRawY()-from)>d(4)){
                        user=DialogSize.clamp(start+Math.round(from-e.getRawY()),d(60),max);
                        resize.run();
                    }
                    return true;
                case MotionEvent.ACTION_UP:
                    if(Math.abs(e.getRawY()-from)<=d(4))v.performClick();
                    return true;
                default:return true;
            }
        });
        LinearLayout tools=new LinearLayout(ctx);
        tools.setGravity(Gravity.CENTER_VERTICAL);
        copy=control("Kopieer","Volledige antwoord of foutmelding kopiëren");
        copy.setOnClickListener(v->TextActions.copy(v,messageText()));
        paste=control("Plak","Plak als tekst in je opdracht, zonder te versturen");
        paste.setVisibility(INVISIBLE);
        paste.setOnClickListener(v->{if(isAttachedToWindow()&&v.isShown())TextActions.paste(editor);});
        tools.addView(copy,keySize());
        tools.addView(grip,new LayoutParams(0,MATCH_PARENT,1));
        tools.addView(paste,keySize());
        addView(tools,new LayoutParams(MATCH_PARENT,d(48)));
        scroll=new ScrollView(ctx);
        message=new TextView(ctx);
        message.setTextColor(Color.WHITE);message.setTextSize(17);
        message.setLineSpacing(d(2),1f);message.setTextIsSelectable(true);
        message.setAccessibilityLiveRegion(ACCESSIBILITY_LIVE_REGION_POLITE);
        message.setPadding(d(15),0,d(15),d(12));
        content=new LinearLayout(ctx);content.setOrientation(VERTICAL);
        content.addView(message,new LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        scroll.addView(content,new FrameLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        addView(scroll,new LayoutParams(MATCH_PARENT,0,1));
    }
    private String messageText(){return message.getText().toString();}
    void show(String text,int count,int font){
        if(image!=null){
            image.setImageDrawable(null);image=null;another=null;
            content.removeAllViews();content.addView(message,new LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        }
        rows=DialogSize.rows(count);
        copy.setEnabled(text!=null&&!text.isEmpty());
        message.setTextSize(DialogSize.font(font));message.setText(text);width=0;
        scroll.scrollTo(0,0);setVisibility(VISIBLE);resize.run();
    }
    boolean next(String text){
        if(another==null||!PhotoRequest.another(text))return false;
        another.run();return true;
    }
    void picture(PhotoCard card,Runnable more){
        Context ctx=getContext();
        show(card.answer,0,16);another=more;
        image=new ImageView(ctx);image.setScaleType(ImageView.ScaleType.FIT_CENTER);
        image.setImageBitmap(card.image);image.setContentDescription(card.answer);
        content.addView(image,0,new LayoutParams(MATCH_PARENT,d(200)));
        LinearLayout row=new LinearLayout(ctx);row.setGravity(Gravity.CENTER_VERTICAL);
        TextView source=new TextView(ctx);source.setText(card.credit+"  ↗");
        source.setTextSize(12);source.setTextColor(Neon.ICE);source.setMaxLines(2);
        source.setPadding(d(14),0,d(4),0);source.setMinHeight(d(46));
        source.setGravity(Gravity.CENTER_VERTICAL);source.setFilterTouchesWhenObscured(true);
        source.setOnClickListener(v->{
            if(!isAttachedToWindow())return;
            try{ctx.startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW,
                android.net.Uri.parse(card.link)).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK));}
            catch(RuntimeException ignored){Toast.makeText(ctx,"Bron niet beschikbaar",Toast.LENGTH_SHORT).show();}
        });
        row.addView(source,new LayoutParams(0,d(46),1));
        if(more!=null){
            TextView next=new TextView(ctx);next.setText("Andere");next.setTextSize(15);
            next.setTextColor(Neon.ICE);next.setGravity(Gravity.CENTER);
            next.setFilterTouchesWhenObscured(true);
            next.setOnClickListener(v->{if(isAttachedToWindow()&&another==more)more.run();});
            row.addView(next,new LayoutParams(d(80),d(46)));
        }
        content.addView(row,new LayoutParams(MATCH_PARENT,d(46)));
        width=0;resize.run();
    }
    int height(int w,int limit){
        max=Math.max(0,limit);
        if(width!=w||width<=0){
            width=w;
            measured=StaticLayout.Builder.obtain(message.getText(),0,message.length(),
                message.getPaint(),Math.max(1,w-d(32))).setAlignment(Layout.Alignment.ALIGN_NORMAL)
                .setLineSpacing(d(2),1f).setIncludePad(true).build().getHeight();
        }
        int extra=0;
        if(image!=null){
            int height=DialogSize.clamp(max-measured-d(115),d(114),d(264));
            if(image.getLayoutParams().height!=height){image.getLayoutParams().height=height;image.requestLayout();}
            extra=height+d(48);
        }
        return DialogSize.fit(message.getLineHeight(),measured+extra,rows,d(48),d(14),user>0?Math.max(user,message.getLineHeight()+d(62)):0,max);
    }
}
