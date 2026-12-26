"""Run LivePanel with a fixed local catalog. No real apps or Android actions."""
import subprocess as sp,tempfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]
stubs={
'android.widget.TextView':'''public class TextView{public void setText(String s){} public void setAlpha(float a){}}''',
'android.widget.LinearLayout':'''public class LinearLayout{
 public LinearLayout(Object c){} public static final int VERTICAL=1;
 public static class LayoutParams{public LayoutParams(int x,int y){}}
 public void setOrientation(int i){} public void addView(Object... v){} public void removeAllViews(){}
}''',
'android.widget.EditText':'''public class EditText extends TextView{
 public EditText(Object c){} public void setHint(String s){} public void setTextColor(int c){}
 public void setHintTextColor(int c){} public void setTextSize(int i){} public void setSingleLine(boolean b){}
 public void setImportantForAutofill(int i){} public void setImportantForContentCapture(int i){}
 public void setFilters(Object o){} public void setInputType(int n){} public void setImeOptions(int n){}
 public String getText(){return "";} public void addTextChangedListener(Object o){}
 public void requestFocus(){} public void postDelayed(Runnable r,int i){}
}''',
'android.view.inputmethod.InputMethodManager':'''public class InputMethodManager{
 public static final int SHOW_IMPLICIT=1;public void showSoftInput(Object v,int n){}
}''',
'android.text.InputFilter':'''public interface InputFilter{public class LengthFilter implements InputFilter{public LengthFilter(int n){}}}'''
}
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as h:
        paths=[]
        for name,source in stubs.items():
            path=Path(h)/(name.split('.')[-1]+'.java')
            path.write_text('package '+name.rsplit('.',1)[0]+';\n'+source+'\n');paths.append(str(path))
        cp=str(src/'classes')+':'+str(src/'android.jar')
        sp.run(['javac','-cp',cp,'-sourcepath',h,'-d',h,*paths,str(src/'LivePanel.java'),str(src/'tests/PanelUi.java'),str(src/'tests/TestLivePanel.java')],check=True)
        sp.run(['java','-ea','-cp',h+':'+cp,'nl.lokaal.aiknop.TestLivePanel'],check=True,timeout=12)
