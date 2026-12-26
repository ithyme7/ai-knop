package nl.lokaal.aiknop;
import android.content.Context;
import android.content.Intent;
import android.widget.EditText;
import android.os.PowerManager;
import android.app.KeyguardManager;

/** One draft per open composer. Only an explicit request may start a new note. */
final class NoteComposer {
    private String followup,draft;
    private int count,epoch;
    void clear(){epoch++;followup=draft=null;count=0;}
    boolean handles(String s){
        return NoteRequest.accepts(s)||draft!=null&&open(s)||
              followup!=null&&Assistant.clean(s,400)&&!Live.privateText(s)&&
              !s.matches("(?iu)^(?:open|start|ga naar|zoek|tik|veeg|shell|termux|wis|verwijder|verstuur|stuur)\\b.*");
    }
    private static boolean open(String s){
        return s.matches("(?iu)^(?:open|toon) (?:de )?(?:notitie|notities|samsung notes)[.!]?$");
    }
    private static Intent create(){
        return new Intent(Intent.ACTION_SEND).setClassName(NoteRequest.NOTES,NoteRequest.NEW)
            .setType("text/plain").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
    }
    interface Host {
        boolean present();
        boolean foreground();
        void done(boolean opened);
    }
    void send(Context context,String request,ReplyBox panel,EditText field,Host host){
        int ticket=++epoch;
        if(draft!=null&&open(request)){deliver(context,panel,field,host);return;}
        draft=null;
        String goal=followup==null||NoteRequest.accepts(request)?request:followup;
        String detail=goal.equals(request)?"":request;
        followup=null;
        if(!NoteRequest.accepts(goal)||create().resolveActivityInfo(context.getPackageManager(),0)==null){
            panel.show("Op deze telefoon kan ik geen nieuwe Samsung-notitie openen.",0,16);
            host.done(false);return;
        }
        panel.show("Ik maak een nieuwe notitie…",0,16);
        field.setKeepScreenOn(true);
        ModelLink.writeNote(goal,detail,new ModelLink.Note(){
            public void progress(int done,int total,int words,int target){
                if(ticket!=epoch||!host.present())return;
                String status=done==0?"Ik schrijf…":"Geschreven · "+words+(target>0?" / "+target:"")+" woorden";
                panel.show(status+(total>1?"  ·  "+done+"/"+total+" delen":""),0,16);
            }
            public void finish(String text,int words,String answer,boolean ask){
                field.setKeepScreenOn(false);
                if(ticket!=epoch||!host.present())return;
                if(text==null){
                    if(ask)followup=goal;
                    panel.show(answer,0,16);host.done(false);return;
                }
                draft=text;count=words;deliver(context,panel,field,host);
            }
        });
    }
    private void deliver(Context context,ReplyBox panel,EditText field,Host host){
        if(field.length()==0&&host.foreground()&&context.getSystemService(PowerManager.class).isInteractive()
            &&!context.getSystemService(KeyguardManager.class).isKeyguardLocked()){
            try{
                context.startActivity(create().putExtra(Intent.EXTRA_TEXT,draft));
                clear();host.done(true);return;
            }catch(RuntimeException ignored){}
        }
        panel.show(count+" woorden klaar. Typ ‘open notitie’ om de tekst in Samsung Notes te openen.",0,16);
        host.done(false);
    }
}
