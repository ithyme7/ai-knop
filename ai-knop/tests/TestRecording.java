package nl.lokaal.aiknop;
public class TestRecording {
    static void ok(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args){
        RecordingPolicy p=new RecordingPolicy();
        ok(!p.allowed(0));ok(!p.allowed(200000));
        ok(RecordingPolicy.command(" Opname aan ")==1);
        ok(RecordingPolicy.command("OPNAME UIT")==-1);
        for(String s:new String[]{"opname","film","zet opname aan","Schrijf opname aan in Notities","opname aan?","opname aan\nextra"})
            ok(RecordingPolicy.command(s)==0);
        for(int i=1;i<=200;i++){
            long now=i*600000L;
            p.allow(now);ok(p.allowed(now));ok(p.allowed(now+299999));
            ok(!p.allowed(now+300000));ok(!p.allowed(now+300001));
            p.allow(now+350000);p.reset();ok(!p.allowed(now+350001));
        }
        System.out.println("OK recording visibility, exact commands, expiry and STOP");
    }
}
