package nl.lokaal.aiknop;
import java.util.*;

final class ExactTreeStampTest {
    private static int checks;
    private static void check(boolean ok){checks++;if(!ok)throw new AssertionError("stamp control "+checks);}
    private static String stamp(int k,boolean flag,String first,String second){
        ExactTreeStamp s=new ExactTreeStamp();s.integer(k);s.flag(flag);s.text(first);s.text(second);return s.finish();
    }
    private static String repeat(int n){char[] a=new char[n];Arrays.fill(a,'x');return new String(a);}
    public static void main(String[] args){
        Set<String> seen=new HashSet<>();
        for(int i=0;i<512;i++){
            String a=stamp(i,i%2==0,"waarde"+i,"é🙂");
            check(a.matches("[0-9a-f]{64}"));check(seen.add(a));
            check(a.equals(stamp(i,i%2==0,"waarde"+i,"é🙂")));
            check(!a.equals(stamp(i,i%2!=0,"waarde"+i,"é🙂")));
            check(!a.equals(stamp(i,i%2==0,"waarde"+i,"e🙂")));
            check(!a.equals(stamp(i,i%2==0,"waarde"+i+" ","é🙂")));
        }
        check(!stamp(0,true,"ab","c").equals(stamp(0,true,"a","bc")));
        check(!stamp(0,true,null,"").equals(stamp(0,true,"",null)));
        check(!stamp(0,true,"\ud800","").equals(stamp(0,true,"\ud801","")));
        check(!stamp(0,true,"\ud800","").equals(stamp(0,true,"?","")));
        ExactTreeStamp types1=new ExactTreeStamp(),types2=new ExactTreeStamp();
        types1.integer(1);types2.flag(true);check(!types1.finish().equals(types2.finish()));
        ExactTreeStamp bounded=new ExactTreeStamp();bounded.text(repeat(4096));check(bounded.finish()!=null);
        ExactTreeStamp oversize=new ExactTreeStamp();oversize.text(repeat(4097));check(oversize.finish()==null);
        ExactTreeStamp total=new ExactTreeStamp();
        for(int i=0;i<16;i++)total.text(repeat(4096));
        check(total.finish()!=null);
        total=new ExactTreeStamp();for(int i=0;i<16;i++)total.text(repeat(4096));total.text("a");check(total.finish()==null);
        ExactTreeStamp invalid=new ExactTreeStamp();invalid.text("native");invalid.invalidate();check(invalid.finish()==null);
        ExactTreeStamp done=new ExactTreeStamp();check(done.finish()!=null);done.text("more");check(done.finish()==null);
        System.out.println("{\"measurement\":\"JVM stamp controls only\",\"assertions\":"+checks+",\"physical_runs\":0,\"actual_model_calls\":0}");
    }
}
