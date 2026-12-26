package nl.lokaal.aiknop;

import java.util.*;
import java.util.regex.*;

/** The only command language accepted by the overlay. No intents, links or scripts. */
final class Moves {
 static final int MAX=12, TAP_MS=55, SWIPE_MS=220, DELAY_MS=850, ARM_MS=1100;
 // Dispatch a single stroke, then wait for its Android receipt. Never queue
 // a batch of future touches. Keep practice and slow mode unchanged.
 static int arm(boolean fast){return fast?170:ARM_MS;}
 static int duration(Step s,boolean fast){return s.tap()?(fast?40:TAP_MS):(fast?175:SWIPE_MS);}
 static int gap(Step s,boolean fast){
  if(!fast)return DELAY_MS;
  return s.label!=null?145:s.tap()?60:135;
 }
 static class Step {
  final float x,y,u,v;
  final String label;
  Step(float x,float y,float u,float v){
   if(!(in(x)&&in(y)&&in(u)&&in(v)))throw bad("Kies een plek binnen het vlak.");
   this.x=x;this.y=y;this.u=u;this.v=v;this.label=null;
  }
  Step(String target){x=y=u=v=0;label=target;}
  boolean tap(){return x==u && y==v;}
  static boolean in(float a){return a>=0 && a<=1;}
 }
 static IllegalArgumentException bad(String text){return new IllegalArgumentException(text);}
 static final Pattern REPEAT=Pattern.compile("^(.*?)\\s+(\\d{1,3})\\s*(?:x|keer|maal)$",Pattern.CASE_INSENSITIVE);
 static final Pattern GRID=Pattern.compile("(?:vak\\s*)?([1-9]|1[0-2])");
 static final Pattern PERCENT=Pattern.compile("([0-9]{1,2})%?\\s+([0-9]{1,2})%?");
 static Step tap(float x,float y){return new Step(x,y,x,y);}
 static Step cell(int number){return tap(((number-1)%3+.5f)/3,((number-1)/3+.5f)/4);}
 static List<Step> parse(String text){
  if(text==null||text.trim().isEmpty())throw bad("Typ een opdracht of kies een voorbeeld.");
  if(text.length()>400)throw bad("Gebruik maximaal 400 tekens.");
  List<Step> steps=new ArrayList<>();
  for(String raw:text.trim().split("(?i)\\s*(?:[,;\\n]+|\\s+(?:en dan|daarna|en daarna|dan|en(?=\\s+(?:tik|klik|veeg|swipe|scroll|druk|tap)\\b))\\s+)\\s*")){
   String s=raw.trim().replaceAll("\\s+"," ").replaceAll("[.!]$","");
   if(s.isEmpty())continue;
   s=natural(s);
   Matcher m=REPEAT.matcher(s);
   int n=1;
   if(m.matches()){n=Integer.parseInt(m.group(2));s=m.group(1).trim();}
   if(n<1||n+steps.size()>MAX)throw bad("Kies 1 tot 12 acties per reeks.");
   Step item=parseOne(s);
   for(int a=0;a<n;a++)steps.add(item);
  }
  if(steps.isEmpty())throw bad("Geen stappen gevonden.");
  return steps;
 }
 private static final String NUMBER="(een|één|twee|drie|vier|vijf|zes|zeven|acht|negen|tien|elf|twaalf|[0-9]+)";
 private static final Pattern BEFORE=Pattern.compile("(?iu)^(tik|klik|druk|veeg|swipe|scroll|tap) "+NUMBER+" *(?:keer|maal|x) (.+)$");
 private static final Pattern AFTER=Pattern.compile("(?iu)^(.+?) "+NUMBER+" *(?:keer|maal|x)$");
 static String count(String s){
  String word=s.toLowerCase(Locale.ROOT).replace('é','e');
  int n=Arrays.asList("","een","twee","drie","vier","vijf","zes","zeven","acht","negen","tien","elf","twaalf").indexOf(word);
  return n>0?Integer.toString(n):word;
 }
 static String natural(String s){
  Matcher m=BEFORE.matcher(s);
  if(m.matches())return m.group(1)+" "+m.group(3)+" "+count(m.group(2))+"x";
  m=AFTER.matcher(s);
  return m.matches()?m.group(1)+" "+count(m.group(2))+"x":s;
 }
 static Step parseOne(String s){
  String t=s.toLowerCase(Locale.ROOT);
  if(t.matches("(?:swipe|veeg|scroll) (?:naar )?(?:omhoog|omlaag|boven|beneden|links|rechts)")){
   String d=t.substring(t.lastIndexOf(' ')+1);
   boolean reverse=t.startsWith("scroll ");
   boolean up=d.equals("omhoog")||d.equals("boven"), left=d.equals("links");
   if(left||d.equals("rechts")){
    float a=left^reverse?.78f:.22f;
    return new Step(a,.50f,1-a,.50f);
   }
   float b=up^reverse?.72f:.28f;
   return new Step(.5f,b,.5f,1-b);
  }
  Matcher start=Pattern.compile("(?i)^(?:tik|klik|druk|tap) (?:op )?(.+)$").matcher(s);
  if(!start.matches())throw bad("Probeer ‘tik op Zoeken’, ‘tik 5’ of ‘swipe omhoog 2x’.");
  String target=start.group(1).trim();
  String key=target.toLowerCase(Locale.ROOT);
  if(key.equals("midden")||key.equals("centrum")||key.equals("het midden"))return tap(.5f,.5f);
  switch(key.replace(" ","")){
   case "linksboven":return cell(1);
   case "boven":case "middenboven":return cell(2);
   case "rechtsboven":return cell(3);
   case "links":return tap(1/6f,.5f);
   case "rechts":return tap(5/6f,.5f);
   case "linksonder":return cell(10);
   case "onder":case "middenonder":return cell(11);
   case "rechtsonder":return cell(12);
  }
  Matcher grid=GRID.matcher(key);
  if(grid.matches())return cell(Integer.parseInt(grid.group(1)));
  Matcher xy=PERCENT.matcher(key);
  if(xy.matches())return tap(Integer.parseInt(xy.group(1))/100f,Integer.parseInt(xy.group(2))/100f);
  if(key.matches("(?:vak *)?[0-9% ]+")||key.matches(".*\\s+[0-9]+\\s*(?:x|keer|maal)$"))
   throw bad("Gebruik vak 1–12 of twee percentages, zoals 50% 65%.");
  if(target.startsWith("\"")&&target.endsWith("\"")&&target.length()>1)target=target.substring(1,target.length()-1).trim();
  if(target.isEmpty()||target.length()>70||key.equals("op"))throw bad("Vul de naam van een knop in.");
  return new Step(target);
 }

 // All transitions run on Android's main thread. A stopped generation cannot restart.
 static final class Run {
  private long generation;
  private List<Step> plan=Collections.emptyList();
  int index;
  private boolean flight;
  long begin(List<Step> steps){
   stop();
   if(steps.isEmpty()||steps.size()>MAX)throw bad("Ongeldige reeks");
   plan=new ArrayList<>(steps);
   return generation;
  }
  int size(){return plan.size();}
  boolean active(){return index<size();}
  boolean current(long token){return token==generation && active();}
  Step take(long token,boolean safe){
   if(!current(token)||flight)return null;
   if(!safe){stop();return null;}
   flight=true;
   return plan.get(index);
  }
  boolean finish(long token,int position,boolean ok){
   if(!current(token)||position!=index||!flight)return false;
   if(!ok){stop();return false;}
   flight=false;
   index++;
   if(!active())stop();
   return active();
  }
  void stop(){generation++;flight=false;index=0;plan=Collections.emptyList();}
 }
}
