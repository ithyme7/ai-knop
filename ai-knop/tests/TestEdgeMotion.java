package nl.lokaal.aiknop;
public class TestEdgeMotion {
    private static int checks;
    private static void ok(boolean b){if(!b)throw new AssertionError("check "+checks);checks++;}
    public static void main(String[] args){
        EdgeMotion m=new EdgeMotion();
        ok(!m.moving(0)&&!m.textMoving(0));
        m.open(1000);
        ok(m.moving(1000)&&m.rotation(1000)==0);
        ok(m.rotation(1325)>170&&m.rotation(1325)<190);
        ok(!m.moving(1650));
        m.edit(2000);float first=m.level(2000);
        m.edit(2080);ok(m.level(2080)>first&&m.wave(2080)>0);
        for(int i=1;i<=2000;i++){
            long now=2080+i*10;
            m.edit(now);ok(m.intensity(now)>=0&&m.intensity(now)<=1&&m.level(now)<=1);
        }
        long last=22080;
        ok(m.level(last+100)<m.level(last));
        ok(!m.moving(last+EdgeMotion.DECAY_MS+1));
        ok(!m.textMoving(last+EdgeMotion.WAVE_MS+1));
        m.send(last+1000);ok(m.moving(last+1000)&&!m.textMoving(last+1000));
        ok(!m.moving(last+1000+EdgeMotion.SEND_MS));
        m.clear();ok(m.intensity(last+1000)==0&&!m.moving(last+1000));
        System.out.println("OK "+checks+" bounded edge motion checks: activation, fast typing, decay, submit, clear");
    }
}
