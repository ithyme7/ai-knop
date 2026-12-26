package nl.lokaal.aiknop;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Build;
import android.os.PersistableBundle;
import android.text.InputFilter;
import android.view.View;
import android.widget.EditText;
import android.widget.Toast;

/** Manual, foreground operations. The app does not fetch or monitor the
 * clipboard. Pasting uses the Android editor and never submits the text. */
final class TextActions {
    static void prepare(EditText field){
        field.setSaveEnabled(false);
        // Set this after the single-line and input-type flags. Validate the
        // entire draft on submit, never discard the end of a paste.
        field.setFilters(new InputFilter[0]);
    }
    static void copy(View owner,String text){
        if(!owner.isAttachedToWindow()||!owner.isShown()||text==null||text.isEmpty())return;
        Context c=owner.getContext();
        try{
            ClipData item=ClipData.newPlainText("AI-knop",text);
            PersistableBundle extras=new PersistableBundle();
            extras.putBoolean("android.content.extra.IS_SENSITIVE",true);
            item.getDescription().setExtras(extras);
            c.getSystemService(ClipboardManager.class).setPrimaryClip(item);
            if(Build.VERSION.SDK_INT<33)Toast.makeText(c,"Gekopieerd",Toast.LENGTH_SHORT).show();
        }catch(RuntimeException failure){
            Toast.makeText(c,"Kopiëren lukt hier niet. Houd de tekst ingedrukt.",Toast.LENGTH_SHORT).show();
        }
    }
    static void paste(EditText field){
        if(field==null||!field.isAttachedToWindow()||!field.isShown()||!field.isEnabled())return;
        try{
            if(field.requestFocus()&&field.onTextContextMenuItem(android.R.id.pasteAsPlainText))return;
        }catch(RuntimeException ignored){}
        Toast.makeText(field.getContext(),"Tik in het tekstvak en kies Plakken.",Toast.LENGTH_SHORT).show();
    }
    private TextActions(){}
}
