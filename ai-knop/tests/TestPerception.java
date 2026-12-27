package nl.lokaal.aiknop;

import java.util.*;
import java.util.regex.Pattern;

/** Host JVM benchmark of actual text classifiers, NOT an Android tree/IPC benchmark.
 * Baseline mode is run against the original Live.java in a separate classpath. */
public final class TestPerception {
    private static final Pattern SPACES=Pattern.compile("\\s+");
    private static final String[] COMMON={null,"","Menu","Bibliotheek","Collecties","  Help  ","Zoeken","Resultaat A","Loading…","Wandelroute","Pictogram","Meer opties","Wachtwoord","sign in","€12","\u0130nfo","VİDEO'S","a\u202eb","Tekst\tmet spatie","Achtergrond"};
    private static String oldLabel(String s){
        if(s==null||s.length()>100)return "";
        String v=SPACES.matcher(s.trim()).replaceAll(" ");
        return Live.canShare(v)?v:"";
    }
    private static String[] scene(int seed){
        Random r=new Random(9485L+seed);int family=seed%6;
        int size=family==0?8+r.nextInt(20):family==1?150+r.nextInt(300):family==2?700+r.nextInt(600):family==3?400+r.nextInt(350):family==4?32+r.nextInt(90):200+r.nextInt(300);
        String[] result=new String[size];
        for(int i=0;i<size;i++){
            if(family==2||family==3&&i%3==0)result[i]="Fictief artikel "+seed+" onderdeel "+i;
            else if(family==4&&i%7==0)result[i]=String.join("",Collections.nCopies(110,"a"));
            else result[i]=COMMON[r.nextInt(12)];
        }
        if(family==5)result[size-1]=COMMON[12+r.nextInt(8)];
        return result;
    }
    private static long classify(String[] scene,boolean fast){
        ScanText scan=fast?new ScanText():null;
        long hash=1;
        for(String text:scene){
            boolean secret=fast?scan.privateText(text):Live.privateText(text);
            hash=31*hash+(secret?1:0);
            if(secret)return hash;
            String label=fast?scan.label(text):oldLabel(text);
            hash=31*hash+label.hashCode();
            if(!label.isEmpty())hash=31*hash+Objects.hashCode(fast?scan.standard(label):Live.standard(label));
        }
        return hash;
    }
    private static double percentile(long[] times,double fraction){
        long[] copy=times.clone();Arrays.sort(copy);return copy[(int)Math.ceil(copy.length*fraction)-1]/1e6;
    }
    private static void benchmark(boolean fast){
        for(int i=0;i<180;i++)classify(scene(i),fast);
        long[] times=new long[1200];long hash=1;int nodes=0;
        for(int i=0;i<times.length;i++){
            String[] scene=scene(i);nodes+=scene.length;
            long start=System.nanoTime();long result=classify(scene,fast);times[i]=System.nanoTime()-start;
            hash=31*hash+result;
            if(result!=classify(scene,!fast))throw new AssertionError("classifier mismatch "+i);
        }
        System.out.printf(Locale.ROOT,"%s scenes=%d inputs=%d median_ms=%.4f p95_ms=%.4f checksum=%d errors=0%n",
            fast?"optimized":"baseline",times.length,nodes,percentile(times,.5),percentile(times,.95),hash);
        for(int family=0;family<6;family++){
            long[] part=new long[times.length/6];for(int i=0;i<part.length;i++)part[i]=times[i*6+family];
            System.out.printf(Locale.ROOT,"family=%d median_ms=%.4f p95_ms=%.4f%n",family,percentile(part,.5),percentile(part,.95));
        }
    }
    private static void correctness(){
        ScanText scan=new ScanText();
        for(String raw:COMMON){
            if(scan.privateText(raw)!=Live.privateText(raw)||!scan.label(raw).equals(oldLabel(raw)))throw new AssertionError("text parity");
        }
        for(String gap:new String[]{" ","  ","\t","\n","\r","\f","\u000b","\u00a0","\u2003","\u200b"})
            for(String raw:new String[]{"A"+gap+"B",gap+"Menu"+gap,"A "+gap+" B"})
                if(!scan.label(raw).equals(oldLabel(raw)))throw new AssertionError("whitespace parity");
        for(int i=0;i<4096;i++){
            String raw=(i%2==0?"Resultaat ":"wachtwoord ")+i;
            if(scan.privateText(raw)!=Live.privateText(raw)||!scan.label(raw).equals(oldLabel(raw)))throw new AssertionError("overflow");
        }
        // Normalization can reveal a private phrase absent in raw text.
        for(String raw:new String[]{"log   in","sign\t in","recovery  phrase","private  key","pay  now"}){
            scan.privateText(raw);
            if(!scan.label(raw).equals(oldLabel(raw))||!scan.label(raw).isEmpty())throw new AssertionError("normalized private phrase");
        }
        // Cache keys are exact strings, not hashes, case variants, prefixes,
        // mutable objects or positions. A late secret cannot reuse old proof.
        StringBuilder text=new StringBuilder("Menu");
        if(scan.privateText(text))throw new AssertionError();
        text.replace(0,text.length(),"password");
        if(!scan.privateText(text)||scan.privateText("Aa")||scan.privateText("BB"))throw new AssertionError();
        System.out.println("Classifier parity, Unicode, cache overflow and mutable input: OK");
    }
    public static void main(String[] args){correctness();benchmark(args.length==0||!args[0].equals("baseline"));}
}
