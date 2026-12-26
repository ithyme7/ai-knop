"""Run production copy/paste actions with a fake Android clipboard.
The fake has no read method. No installed app or actual clipboard access."""
from pathlib import Path
import tempfile,subprocess as sp
root=Path(__file__).resolve().parents[1]
src={
'android.R':'''public final class R{public static final class id{public static int pasteAsPlainText=57;}}''',
'android.os.Build':'''public final class Build{public static final class VERSION{public static int SDK_INT=36;}}''',
'android.os.PersistableBundle':'''public class PersistableBundle{public boolean secret;
 public void putBoolean(String key,boolean b){assert key.equals("android.content.extra.IS_SENSITIVE");secret=b;}}''',
'android.text.InputFilter':'''public interface InputFilter{}''',
'android.content.ClipDescription':'''public class ClipDescription{public boolean hidden;
 public void setExtras(android.os.PersistableBundle b){hidden=b.secret;}}''',
'android.content.ClipData':'''public class ClipData{public String text;
 ClipDescription desc=new ClipDescription();
 public static ClipData newPlainText(CharSequence label,CharSequence value){ClipData d=new ClipData();d.text=value.toString();return d;}
 public ClipDescription getDescription(){return desc;}}''',
'android.content.ClipboardManager':'''public class ClipboardManager{
 public int writes;public ClipData last;public boolean fail;
 public void setPrimaryClip(ClipData c){if(fail)throw new IllegalStateException();writes++;last=c;}}''',
'android.content.Context':'''public class Context{
 public final ClipboardManager stub=new ClipboardManager();
 public <T> T getSystemService(Class<T> c){return c.cast(stub);}
}''',
'android.view.View':'''public class View{
 public boolean attached,shown;
 public final android.content.Context ctx=new android.content.Context();
 public boolean isAttachedToWindow(){return attached;}public boolean isShown(){return shown;}
 public android.content.Context getContext(){return ctx;}}''',
'android.widget.Toast':'''public class Toast{
 public static final int LENGTH_SHORT=1;public static int seen;
 public static Toast makeText(android.content.Context c,CharSequence s,int d){return new Toast();}
 public void show(){seen++;}}''',
'android.widget.EditText':'''public class EditText extends android.view.View{
 public boolean enabled,focus,save=true;public int filters=-1,requests,pastes;
 public boolean requestFocus(){requests++;return focus;}
 public boolean isEnabled(){return enabled;}
 public void setFilters(android.text.InputFilter[] a){filters=a.length;}
 public void setSaveEnabled(boolean b){save=b;}
 public boolean onTextContextMenuItem(int id){assert id==android.R.id.pasteAsPlainText;pastes++;return true;}
}''',
'nl.lokaal.aiknop.TextTest':'''import android.widget.*;
public class TextTest {
 public static void main(String[] args){
  EditText f=new EditText();TextActions.prepare(f);
  assert !f.save && f.filters==0;
  TextActions.copy(f,"tekst");TextActions.paste(f);
  assert f.requests==0&&f.ctx.stub.writes==0;
  f.attached=true;TextActions.copy(f,"tekst");TextActions.paste(f);
  assert f.ctx.stub.writes==0&&f.requests==0;
  f.shown=true;TextActions.copy(f,"");TextActions.copy(f,null);TextActions.paste(f);
  assert f.ctx.stub.writes==0&&f.requests==0;
  String s="Foutmelding \\n\\n tweede regel, 🌿";
  TextActions.copy(f,s);
  assert f.ctx.stub.writes==1&&f.ctx.stub.last.text.equals(s)&&f.ctx.stub.last.getDescription().hidden;
  f.enabled=true;TextActions.paste(f);assert f.pastes==0;
  f.focus=true;TextActions.paste(f);
  assert f.pastes==1&&f.requests==2&&f.ctx.stub.writes==1;
  f.ctx.stub.fail=true;TextActions.copy(f,"veranderd");
  assert f.ctx.stub.writes==1&&f.ctx.stub.last.text.equals(s)&&Toast.seen==2;
  f.attached=false;TextActions.paste(f);assert f.pastes==1;
  System.out.println("OK answer copy + error copy, plain paste only on request, no read or send, full text and detached owner");
 }
}'''
}
with tempfile.TemporaryDirectory() as h:
    paths=[]
    for name,value in src.items():
        pack,cl=name.rsplit('.',1)
        path=Path(h)/(cl+'.java')
        path.write_text('package '+pack+';\n'+value+'\n')
        paths.append(str(path))
    sp.run(['javac','-cp',h,'-d',h,*paths,str(root/'TextActions.java')],check=True)
    sp.run(['java','-ea','-cp',h,'nl.lokaal.aiknop.TextTest'],check=True,timeout=10)

