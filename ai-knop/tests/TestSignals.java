package nl.lokaal.aiknop;
import java.util.Arrays;
import java.nio.charset.StandardCharsets;

public class TestSignals {
    static String decode(byte[] bytes){return LinkFrame.decode(bytes,bytes.length);}
    public static void main(String[] args){
        RunSignals s=new RunSignals();
        s.add(-1,0,9);s.add(99,5,8);s.add(250,0,-1);s.add(200,2,1000);
        assert s.size()==0;
        for(int code=93;code<=100;code++)s.add(50,1,code);
        assert s.size()==7&&s.row(6)[2]==99;
        s.clear();
        s.add(0,0,1);s.add(12,1,5);s.add(138,2,48);
        String raw="{\"kind\":\"step\",\"some\":\"é😃} !\"}";
        String out=decode(s.frame(raw));
        assert out.equals(raw.substring(0,raw.length()-1)+",\"trail\":[[0,0,1],[12,1,5],[138,2,48]]}");
        assert s.size()==0&&decode(s.frame(raw)).equals(raw);
        s.add(0,0,1);
        for(int i=1;i<=2000;i++)s.add(i,i%3,9);
        assert s.size()==32&&s.row(0)[2]==1&&s.row(1)[2]==44&&s.row(31)[0]==2000;
        s.add(0,1,3);
        assert s.size()==1&&s.row(0)[2]==3;
        s.add(Long.MAX_VALUE,0,22);assert s.row(1)[0]==Integer.MAX_VALUE;
        byte[] base=raw.getBytes(StandardCharsets.UTF_8);
        for(char unit:new char[]{'X','é','案'}){
            String a="{\"kind\":\"stop\",\"report\":\"";
            String b="\"}";
            int bytes=(""+unit).getBytes(StandardCharsets.UTF_8).length;
            char[] chars=new char[(LinkFrame.LIMIT-a.length()-b.length())/bytes];
            Arrays.fill(chars,unit);
            String full=a+new String(chars)+b;
            s.add(70,0,8);
            assert decode(s.frame(full)).equals(full)&&s.size()==0;
        }
        assert RunSignals.command("testlog")==8;
        assert RunSignals.command("Testlog   aan")==9;
        assert RunSignals.command("testlog uit")==10;
        assert RunSignals.command("testlog wis")==11;
        assert RunSignals.command("typ testlog aan")==0;
        assert RunSignals.command("testlog aan en zoek")==0;
        assert RunSignals.command("Snelheid")==7;
        assert RunSignals.command(" AI snelheid ")==7;
        assert RunSignals.command("controleer mijn snelheid")==0;
        assert RunSignals.command("Taaklog")==1;
        assert RunSignals.command("taaklog fout")==2;
        assert RunSignals.command("waar liep de laatste taak vast?")==2;
        assert RunSignals.command("AI logs analyse")==3;
        assert RunSignals.command(" taaklog  UIT ")==4;
        assert RunSignals.command("ai logs aan")==5;
        assert RunSignals.command("Taaklog wis")==6;
        for(String q:new String[]{"","zet taaklog uit","taaklog uit en zoek","taaklog uit?","typ taaklog uit","taaklog wis!","STOP",null})
            assert RunSignals.command(q)==0;
        System.out.println("OK • numeric-only app signals, bounded events, multibyte overflow preserves STOP, exact typed switches");
    }
}
