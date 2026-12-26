package nl.lokaal.aiknop;
import android.widget.*;
import android.graphics.Color;
import static nl.lokaal.aiknop.TextCommand.*;
import static nl.lokaal.aiknop.Controls.*;
final class TextTools {
    final Controls c;final Companion h;
    final EditorTarget field;
    private static final String[] labels={"Bewerken","Alles selecteren","Kopiëren","Plakken","Invoegen","Alles kopiëren","Naar begin","Naar einde","Met muis"};
    TextTools(Controls service,EditorTarget target){c=service;h=c.helper;field=target;}
    void show(int op,String value){
        if(field==null){
            LinearLayout a=h.card("Geen actief tekstveld","Sluit",()->c.cancel(null),"Opnieuw",()->h.openTools(null,false));
            h.text(a,"Tik eerst in een gewoon tekstvak in je app en houd daarna Vraag AI ingedrukt. Beveiligde velden en terminals blijven buiten bereik.",16,Color.WHITE);
            return;
        }
        if(op!=MENU&&field.available(op)){
            LinearLayout a=h.card(labels[op],labels[op],()->run(op,value),"Terug",()->show(MENU,""));
            details(a);
            if(op==TYPE||op==POINTER)h.text(a,value,18,Color.WHITE);
            if(op==TYPE&&field.available(POINTER)&&KeyPointer.valid(value))
                h.button(a,"Met muis",false,()->run(POINTER,value));
            if((op==TYPE||op==PASTE)&&field.end>field.start)h.text(a,"Dit vervangt de selectie van "+(field.end-field.start)+" tekens.",16,0xffffd78c);
            if(op==PASTE)h.text(a,"De app plakt vanuit het systeemklembord. Controleer zelf wat erop staat.",15,Color.WHITE);
            return;
        }
        LinearLayout a=h.card("Tekst bewerken","Sluit",()->c.cancel(null),"Ververs",()->h.openTools(null,false));
        details(a);
        if(op!=MENU)h.text(a,"Deze actie is nu niet beschikbaar in dit veld.",15,0xffffd78c);
        key(a,ALL);key(a,ALL_COPY);
        LinearLayout row=h.row(a);key(row,COPY);key(row,PASTE);
        row=h.row(a);key(row,START);key(row,END);
        h.button(a,"Tekst invoegen",false,()->{c.draft="typ: ";h.write();}).setEnabled(field.available(TYPE));
        h.text(a,"Selectie en klembord blijven lokaal. De app bepaalt welke acties beschikbaar zijn.",14,0xffc7dae3);
    }
    private void details(LinearLayout a){
        h.text(a,field.pkg,14,MINT);
        String state=field.length==0?"Leeg tekstveld":field.start<0?"Geen cursor":field.start==field.end?
            "Cursor bij "+field.start+" van "+field.length:"Geselecteerd   "+(field.end-field.start)+" van "+field.length;
        h.text(a,state,16,Color.WHITE);
    }
    private void key(LinearLayout area,int op){
        TextView b=h.button(area,labels[op],op==ALL,()->{
            if(op==PASTE)show(op,"");else run(op,"");
        });
        if(!field.available(op)){b.setEnabled(false);b.setAlpha(.46f);}
    }
    private void run(int op,String value){
        if(c.mode!=CARD||!c.stopReady())return;
        try{
            if(op==POINTER){c.keys.start(field,value);return;}
            if(field.apply(c,CARD,op,value)){
                if(op==ALL){h.openTools(null,false);return;}
                c.cancel(op==TYPE?"Tekst ingevoegd":null);return;
            }
        }catch(RuntimeException ignored){}
        c.cancel("Controleer het tekstveld. De actie is niet bevestigd.");
    }
}
