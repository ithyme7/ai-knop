#!/bin/sh
# Matched in-process local benchmark against the prior Java kernel, NOT 10.6
# end-to-end. Use a verified file from the exact published control commit.
set -eu
[ "$#" -eq 1 ] || { echo "usage: $0 /path/to/old/RouteKernel.java" >&2; exit 2; }
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
control=$1
expected=e458d983f4d538c927ea7cb1937cf368f0ce8b3d6468da4eeff5825ce9324bbd
[ "$(sha256sum "$control" | cut -d' ' -f1)" = "$expected" ] || { echo "wrong control source" >&2; exit 2; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir "$tmp/old" "$tmp/classes"
sed 's/^package route20x;/package route20x.control;/' "$control" > "$tmp/old/RouteKernel.java"
sed 's/^package route20x;/package route20x.control;/;s/import static route20x.RouteKernel.\*;/import static route20x.control.RouteKernel.*;/' "$here/RouteReplayBench.java" > "$tmp/old/RouteReplayBench.java"
cat > "$tmp/Compare.java" <<'JAVA'
import java.util.Arrays;
import java.util.Locale;
import java.lang.management.ManagementFactory;
public final class Compare {
    private static final com.sun.management.ThreadMXBean memory=allocationCounter();
    private static com.sun.management.ThreadMXBean allocationCounter(){
        java.lang.management.ThreadMXBean bean=ManagementFactory.getThreadMXBean();
        if(!(bean instanceof com.sun.management.ThreadMXBean))return null;
        com.sun.management.ThreadMXBean extended=(com.sun.management.ThreadMXBean)bean;
        if(!extended.isThreadAllocatedMemorySupported())return null;
        try{extended.setThreadAllocatedMemoryEnabled(true);return extended;}
        catch(RuntimeException denied){return null;}
    }
    private static long allocated(){
        return memory==null?-1:memory.getThreadAllocatedBytes(Thread.currentThread().getId());
    }
    private static double bytes(long start,int count){
        long end=allocated();return end<0||start<0?Double.NaN:(double)(end-start)/count;
    }
    private static double median(double[] ns){Arrays.sort(ns);return ns[ns.length/2];}
    public static void main(String[] args) {
        final int count=40000;
        for(int size:new int[]{1,16,64}){
            route20x.control.RouteReplayBench.Prepared before=new route20x.control.RouteReplayBench.Prepared(size);
            route20x.RouteReplayBench.Prepared after=new route20x.RouteReplayBench.Prepared(size);
            for(int i=0;i<5;i++){before.run(count);after.run(count);}
            double[] old=new double[7],candidate=new double[7],oldBytes=new double[7],newBytes=new double[7];
            for(int i=0;i<7;i++){
                long b;
                if((i&1)==0){
                    b=allocated();old[i]=before.run(count);oldBytes[i]=bytes(b,count);
                    b=allocated();candidate[i]=after.run(count);newBytes[i]=bytes(b,count);
                }else {
                    b=allocated();candidate[i]=after.run(count);newBytes[i]=bytes(b,count);
                    b=allocated();old[i]=before.run(count);oldBytes[i]=bytes(b,count);
                }
            }
            double a=median(old),b=median(candidate);
            System.out.printf(Locale.ROOT,"%d witnesses: prior %.1f ns, mask %.1f ns per 3-step replay, %.2fx ratio%n",size,a,b,a/b);
            if(memory!=null)System.out.printf(Locale.ROOT,"  allocated per replay: %.1f -> %.1f bytes%n",
                median(oldBytes),median(newBytes));
        }
        System.out.println("In-process JVM replay only; no real Android or model calls.");
    }
}
JAVA
if command -v javac >/dev/null 2>&1;then compiler(){ javac -source 8 -target 8 "$@"; }
else compiler(){ java -m jdk.compiler/com.sun.tools.javac.Main -source 8 -target 8 "$@"; };fi
compiler -d "$tmp/classes" "$here/RouteKernel.java" "$here/RouteReplayBench.java" "$tmp/old/"*.java "$tmp/Compare.java"
java -Xms128m -Xmx512m -cp "$tmp/classes" Compare
