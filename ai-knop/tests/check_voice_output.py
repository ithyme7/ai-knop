"""Compile the real voice lifecycle against small deterministic Android fakes."""
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]
files = {
    'android/content/Context.java': '''package android.content;
public class Context { public Context getApplicationContext(){return this;} }''',
    'android/os/Looper.java': '''package android.os;
public class Looper { public static Looper getMainLooper(){return new Looper();} }''',
    'android/os/Handler.java': '''package android.os;
import java.util.ArrayDeque;
public class Handler {
 public static ArrayDeque<Runnable> waiting=new ArrayDeque<>();
 public Handler(Looper l){}
 public boolean post(Runnable r){waiting.add(r);return true;}
 public static void drain(){while(!waiting.isEmpty())waiting.remove().run();}
}''',
    'android/speech/tts/Voice.java': '''package android.speech.tts;
import java.util.Locale;
public class Voice {
 final String name, lang;final boolean net;final int quality,latency;
 public Voice(String n,String l,boolean o,int q,int t){name=n;lang=l;net=o;quality=q;latency=t;}
 public Locale getLocale(){return new Locale(lang);}
 public boolean isNetworkConnectionRequired(){return net;}
 public int getQuality(){return quality;}
 public int getLatency(){return latency;}
 public String getName(){return name;}
}''',
    'android/speech/tts/TextToSpeech.java': '''package android.speech.tts;
import android.content.Context;
import java.util.*;
public class TextToSpeech {
 public static final int SUCCESS=0, QUEUE_FLUSH=0;
 public interface OnInitListener {void onInit(int status);}
 public static TextToSpeech last;
 public static boolean sync,failSpeak;
 public static List<String> spoken=new ArrayList<>(),selected=new ArrayList<>();
 public static Set<Voice> voices=new LinkedHashSet<>();
 public static String reject="";
 private final OnInitListener callback;
 public int stops,closes;
 public TextToSpeech(Context c,OnInitListener listener){callback=listener;last=this;if(sync)listener.onInit(SUCCESS);}
 public static int getMaxSpeechInputLength(){return 4000;}
 public void init(int status){callback.onInit(status);}
 public Set<Voice> getVoices(){return voices;}
 public int setVoice(Voice v){selected.add(v.name);return v.name.equals(reject)?-1:0;}
 public int speak(CharSequence text,int q,Object p,String id){if(failSpeak)return -1;spoken.add(text.toString());return 0;}
 public int stop(){stops++;return 0;}
 public void shutdown(){closes++;}
}''',
    'nl/lokaal/aiknop/TestVoiceOutput.java': '''package nl.lokaal.aiknop;
import android.content.Context;
import android.os.Handler;
import android.speech.tts.*;
public class TestVoiceOutput {
 static boolean visible=true;static int errors,n;
 static void ok(boolean b){if(!b)throw new AssertionError("case "+n);n++;}
 static VoiceOutput output(){return new VoiceOutput(new Context(),()->errors++);}
 static void voices(){
  TextToSpeech.voices.clear();TextToSpeech.selected.clear();
  TextToSpeech.voices.add(new Voice("online","nl",true,999,1));
  TextToSpeech.voices.add(new Voice("foreign","en",false,999,1));
  TextToSpeech.voices.add(new Voice("slow","nl",false,100,100));
  TextToSpeech.voices.add(new Voice("best","nl",false,400,10));
 }
 public static void main(String[] args){
  ok(VoiceReply.requested("Jarvis, hoe laat is het?"));
  ok(VoiceReply.requested("Jarvis wat is mijn toestelstatus"));
  ok(!VoiceReply.requested("Hoe laat is het?"));
  ok(!VoiceReply.requested("Jarvis, onthoud naam: iets privés"));
  ok(!VoiceReply.requested("Jarvis geheugen lees afspraak"));
  ok(!VoiceReply.requested("Jarvis, wat heb je onthouden?"));
  ok(VoiceReply.privateMemory("Jarvis, onthoud getal: 1234567890123456789"));
  ok(!VoiceReply.privateMemory("wat is geheugen?"));
  ok(VoiceReply.addressed("Jarvis, open Bibliotheek").equals("open Bibliotheek"));
  ok(VoiceReply.addressed("Typ Jarvis, open Bibliotheek").equals("Typ Jarvis, open Bibliotheek"));
  voices();VoiceOutput out=output();
  out.speak("old",()->visible);TextToSpeech engine=TextToSpeech.last;
  out.stop();engine.init(0);Handler.drain();ok(TextToSpeech.spoken.isEmpty());
  out.speak("fresh",()->visible);ok(TextToSpeech.spoken.size()==1);
  ok(TextToSpeech.spoken.get(0).equals("fresh"));
  ok(TextToSpeech.selected.size()==1&&TextToSpeech.selected.get(0).equals("best"));
  out.close();out.speak("closed",()->true);ok(engine.closes==1);
  ok(TextToSpeech.spoken.size()==1);
  out=output();out.speak("late",()->visible);engine=TextToSpeech.last;
  visible=false;engine.init(0);Handler.drain();ok(TextToSpeech.spoken.size()==1);out.close();visible=true;
  out=output();out.speak("gone",()->true);engine=TextToSpeech.last;out.close();
  engine.init(0);Handler.drain();ok(TextToSpeech.spoken.size()==1);
  out=output();out.speak("first",()->true);engine=TextToSpeech.last;
  out.speak("second",()->true);engine.init(0);Handler.drain();
  ok(TextToSpeech.spoken.size()==2&&TextToSpeech.spoken.get(1).equals("second"));out.close();
  TextToSpeech.voices.clear();TextToSpeech.voices.add(new Voice("online","nl",true,999,1));
  out=output();out.speak("offline only",()->true);TextToSpeech.last.init(0);Handler.drain();
  ok(errors==1&&TextToSpeech.spoken.size()==2);out.close();
  voices();TextToSpeech.reject="best";TextToSpeech.sync=true;
  out=output();out.speak("fallback",()->true);Handler.drain();
  ok(TextToSpeech.selected.size()==2&&TextToSpeech.selected.get(1).equals("slow"));
  ok(TextToSpeech.spoken.get(2).equals("fallback"));
  TextToSpeech.failSpeak=true;out.speak("failed",()->true);ok(errors==2);out.close();
  System.out.println("OK | "+n+" voice lifecycle checks");
 }
}'''
}
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp)
    for name, content in files.items():
        p = temp/name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    java = temp/'nl/lokaal/aiknop/VoiceOutput.java'
    shutil.copyfile(ROOT/'VoiceOutput.java',java)
    shutil.copyfile(ROOT/'VoiceReply.java',java.with_name('VoiceReply.java'))
    # Some runtime images include the compiler module but not the javac wrapper.
    javac = ['javac','--release','8'] if shutil.which('javac') else [
        'java','-m','jdk.compiler/com.sun.tools.javac.Main','-source','8','-target','8']
    sp.run([*javac,'-d',str(temp),*[str(p) for p in temp.rglob('*.java')]],check=True)
    sp.run(['java','-ea','-cp',str(temp),'nl.lokaal.aiknop.TestVoiceOutput'],check=True)
