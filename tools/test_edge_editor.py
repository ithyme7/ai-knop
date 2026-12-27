"""Run the actual 10.8 microphone callbacks with a synthetic editor and clock."""
from pathlib import Path
import tempfile
import subprocess

root = Path(__file__).resolve().parents[1] / 'ai-knop'
src = (root / 'Companion.java').read_text()
controls = (root / 'Controls.java').read_text()
if not __debug__:
    raise SystemExit('Run with assertions enabled')
assert 'helper.endDictation();' in controls and '!stopReady()||helper.dictating()' in controls
assert 'mic.setOnClickListener(v->helper.listen())' in controls
assert 'mic.setVisibility((idle&&!tucked)||write||' in controls
assert 'voiceField=null;long id=speech;speech=0;Speak.dismiss(id);' in src

methods = src[src.index('    boolean dictating()'):src.index('    private boolean ownHome()')]
methods += src[src.index('    void listen()'):src.index('    interface Screen {')]
prefix = r'''
class Companion {
    static final int WRITE=1, LISTEN=5, IDLE=0, LIVE=11, LIVE_PAUSE=12, TASK=9, PAUSED=10;
    static class SystemClock {static long n;static long elapsedRealtimeNanos(){return ++n;}}
    static class Speak {static long dismissed; static void dismiss(long id){dismissed=id;}}
    static class Intent {
        static final int FLAG_ACTIVITY_NEW_TASK=1,FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS=2;
        Intent(Object c,Class<?> k){}
        Intent putExtra(String key,long id){return this;}
        Intent addFlags(int f){return this;}
    }
    static class Brief {static int MAX=100000;static String LENGTH="long";}
    static class EditText {
        String text; int at;
        EditText(String t){text=t;}
        String getText(){return text;}
        void append(String s){text+=s;}
        int length(){return text.length();}
        void setSelection(int i){at=i;}
    }
    static class TextCommand {static String parse(String s){return null;}}
    static class Live {static boolean menuSequence(String s){return false;}}
    interface Handler {void accept(Object x);}
    Companion c=this,live=this,task=this,tasks=this;
    EditText input,voiceField; int mode=WRITE,stops,submits;
    boolean follow,forceQuestion,closing,typed,fail,locked,missing,question;
    String draft="",sent="",hint=""; long speech; Object reply; Runnable timeout;
    boolean stopReady(){return !missing;} boolean unlocked(){return !locked;}
    void stopNow(){stops++;} void focus(EditText e){assert e==input;}
    void hint(String s){hint=s;} boolean asking(){return question;}
    void pause(String s){} void pause(){} boolean active(){return false;}
    boolean paused(){return false;} boolean spoken(String s){return false;}
    String waitingText(){return "";} Object window(boolean a,Object b,boolean d){return this;}
    void hush(){} void layout(int n){mode=n;} void cancel(String s){mode=IDLE;}
    void write(){mode=WRITE;} void edit(){} void openTools(String s,boolean b){throw new AssertionError();}
    void verify(Handler h){h.accept(this);} void submit(String s){sent=s;submits++;}
    void startActivity(Intent i){if(fail)throw new RuntimeException();}
    void postDelayed(Runnable job,int t){timeout=job;}
    Companion(String text){input=new EditText(text);}
'''
tests = r'''
    public static void main(String[] args){
        for(int i=0;i<14;i++){
            Companion m=new Companion(i==11?"":i==13?"zoek ":"zoek");
            if(i==6)m.fail=true;
            if(i==11)m.question=true;
            if(i==12)m.input.text=new String(new char[Brief.MAX-1]);
            String original=m.input.text;EditText before=m.input;
            m.listen();long id=m.speech;
            if(i!=6)assert id!=0&&m.dictating()&&m.listening(id);
            if(i==1)m.recognized(id,null);
            else if(i==2)m.recognized(id,"");
            else if(i==3)m.endDictation();
            else if(i==4)m.timeout.run();
            else if(i==5)m.recognized(id," STOP ");
            else if(i==7)m.locked=true;
            else if(i==8)m.missing=true;
            else if(i==9)m.input=new EditText("new");
            else if(i==10){m.listen();assert m.speech==id;m.recognized(id-1,"old");}
            m.recognized(id," atlas ");m.recognized(id,"extra");
            String expected=i==0||i==10||i==13?"zoek atlas":i==11?"atlas":original;
            assert expected.equals(before.text): i;
            assert m.mode==WRITE&&m.submits==0&&m.stops==(i==5?1:0): i;
            if(i==9)assert "new".equals(m.input.text)&&!m.listening(id);
            if(i==3||i==4)assert Speak.dismissed==id;
            if(i==12)assert Brief.LENGTH.equals(m.hint);
        }
        Companion empty=new Companion("");
        empty.listen();assert empty.mode==LISTEN&&!empty.dictating();
        empty.recognized(empty.speech,"zoek atlas");
        assert empty.submits==1&&"zoek atlas".equals(empty.sent);
        System.out.println("OK | 15 microphone cases including cancellation, STOP, late results, stale editor and long draft");
    }
}
'''
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / 'Companion.java'
    file.write_text(prefix + methods + tests, encoding='utf-8')
    subprocess.run(['javac', '--release', '8', '-encoding', 'UTF-8', '-d', folder, str(file)], check=True)
    subprocess.run(['java', '-ea', '-cp', folder, 'Companion'], check=True)
