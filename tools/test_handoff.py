"""Exercise the actual Java editor/phase methods with a fake clock and file."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'ai-knop' / 'ModelLink.java').read_text(encoding='utf-8')
methods = source[source.index('static final int TEXT_HINT='):source.index('static void stop(String report,int count)')]
stub = r'''
import java.util.ArrayList;
final class ModelLink {
    static ModelLink current;
    final ModelLink file=this;
    Object getFileDescriptor(){return this;}
    boolean ready=true, closed, idle=true, valid=true;
    boolean valid(){return valid;}
    boolean free(){return idle;}
    static class SystemClock {
        static long elapsedRealtime(){return 5000;}
    }
    static class Loop {
        Runnable pending;
        boolean working=true;
        boolean postDelayed(Runnable job,long delay){
            if(!working)return false;
            assert pending==null && delay==1500;
            pending=job;
            return true;
        }
        void removeCallbacks(Runnable job){if(job==pending)pending=null;}
        void expire(){
            Runnable job=pending;
            pending=null;
            if(job!=null)job.run();
        }
    }
    static final Loop ui=new Loop();
    static final ArrayList<Integer> writes=new ArrayList<>();
    static class Os {
        static int pwrite(Object fd,byte[] buf,int off,int n,int pos){
            assert fd==current && buf.length==1 && n==1 && off==0;
            assert pos==30721 || pos==30722;
            writes.add((pos==30721?1000:0)+(buf[0]&255));
            return 1;
        }
    }
'''
tests = r'''
    static void expect(Integer... events){
        assert writes.equals(java.util.Arrays.asList(events)):writes;
    }
    public static void main(String[] args){
        Object a=new Object(), b=new Object();
        for(int i=0;i<9;i++){
            current=new ModelLink();
            ui.working=true;
            writes.clear();
            typingToTask(a);
            expect();
            textHint(a,true);
            typingToTask(b);
            assert ui.pending==null;
            expect(1);
            if(i==6)current.idle=false;
            if(i==7)ui.working=false;
            if(i==8)current.valid=false;
            typingToTask(a);
            if(i<6)assert ui.pending!=null;
            switch(i){
                case 0: phase(5); expect(1,1005,0);break;
                case 1: phase(3); expect(1,1003,0);break;
                case 2: current.clearTextHint();expect(1,0);break;
                case 3: ui.expire();expect(1,0);break;
                case 4:
                    textHint(b,true);ui.expire();textHint(a,false);expect(1,2);
                    textHint(b,false);expect(1,2,0);break;
                case 5:
                    textHint(a,true);ui.expire();expect(1);
                    textHint(a,false);expect(1,0);break;
                default: expect(1,0);
            }
            assert ui.pending==null && current.handoff==null && current.textOwner==null;
        }
        System.out.println("OK | 9 handoff cases, phase before release, expiry, ownership, pause and cleanup");
    }
}
'''

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'ModelLink.java'
        path.write_text(stub + methods + tests, encoding='utf-8')
        subprocess.run(['javac', '-encoding', 'UTF-8', '-d', folder, str(path)], check=True)
        subprocess.run(['java', '-ea', '-cp', folder, 'ModelLink'], check=True)
