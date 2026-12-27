package nl.lokaal.aiknop;
import java.util.*;

public final class LiteralLoadWaitTest {
    static int checks;
    static final Object RUN=new Object(),REQUEST=new Object(),OTHER=new Object();
    static void check(boolean b){if(!b)throw new AssertionError("case "+checks);checks++;}
    static boolean bit(int n,int i){return (n&(1<<i))!=0;}
    static LiteralLoadWait.Receipt receipt(){return new LiteralLoadWait.Receipt(RUN,REQUEST,100,2,7,5,3,1,1);}
    static int next(LiteralLoadWait.Receipt r,long now,boolean fresh,boolean dirty){
        return r.next(RUN,REQUEST,now,2,7,5,3,1,1,true,true,fresh,dirty);
    }
    public static void main(String[] args){
        for(String name:new String[]{"Laden","Loading"}){
            check(LiteralLoadWait.exact(name,null));check(LiteralLoadWait.exact(name,""));
            check(LiteralLoadWait.exact(name,name));check(LiteralLoadWait.related(" "+name.toLowerCase(Locale.ROOT)+" ").equals(name));
            check(!LiteralLoadWait.exact(" "+name,null));check(!LiteralLoadWait.exact(name.toUpperCase(Locale.ROOT),null));
            check(!LiteralLoadWait.exact(null,name));check(!LiteralLoadWait.exact(name,"Andere"));
            LiteralLoadWait.Frame<Object> f=new LiteralLoadWait.Frame<>();
            f.see("Andere tekst",null,false,null);f.see(name,null,true,RUN);check(f.proof()==RUN);
            f.see(name.toLowerCase(Locale.ROOT),null,true,RUN);check(f.proof()==null);
            f=new LiteralLoadWait.Frame<>();f.see(name,null,false,RUN);f.see(name,null,true,RUN);check(f.proof()==null);
            f=new LiteralLoadWait.Frame<>();f.see(name,null,true,null);check(f.proof()==null);
            f=new LiteralLoadWait.Frame<>();f.see(name,null,true,RUN);f.invalidate();check(f.proof()==null);
            f=new LiteralLoadWait.Frame<>();f.see(name,null,true,RUN);f.see(String.join("",Collections.nCopies(257,"x")),null,false,null);check(f.proof()==null);
        }
        for(String no:new String[]{"","Laden...","Laden…"," Laden","laden","Loading now","Resultaten","wachtwoord","Laden winkel","LOADING",null})
            check(!LiteralLoadWait.exact(no,null));
        for(int n=0;n<512;n++){
            boolean expected=(n&7)==7&&(n&248)==0&&(n&256)==256;
            check(LiteralLoadWait.eligible(bit(n,0),bit(n,1),bit(n,2),bit(n,3),bit(n,4),bit(n,5),bit(n,6),bit(n,7),bit(n,8))==expected);
        }
        // Independent receipt identity, time, fresh proof, and original scope.
        for(int n=0;n<2048;n++){
            LiteralLoadWait.Receipt r=receipt();
            int ms=r.next(bit(n,0)?RUN:OTHER,bit(n,1)?REQUEST:OTHER,bit(n,2)?110:99,bit(n,3)?2:3,
                bit(n,4)?7:8,bit(n,5)?5:6,bit(n,6)?3:4,bit(n,7)?1:2,bit(n,8)?1:2,bit(n,9),bit(n,10),true,false);
            check(ms==(n==2047?250:0));
            if(n!=2047)check(next(r,120,true,false)==0);
        }
        for(int n=0;n<4;n++){
            LiteralLoadWait.Receipt r=receipt();int ms=next(r,100,bit(n,0),bit(n,1));
            check(ms==(n==1?250:n==2?35:0));
        }
        LiteralLoadWait.Receipt r=receipt();
        check(next(r,100,false,true)==35);check(next(r,140,false,true)==0);check(next(r,175,true,false)==0);
        r=receipt();check(next(r,100,false,true)==35);check(next(r,135,true,false)==250);
        check(next(r,385,true,false)==250);check(next(r,635,true,false)==250);check(next(r,885,true,false)==0);
        r=receipt();check(next(r,100,true,false)==250);check(next(r,350,true,false)==250);
        check(next(r,600,true,false)==250);check(next(r,850,true,false)==150);check(next(r,990,true,false)==0);
        for(int age=0;age<=950;age++){
            int remain=900-age;
            LiteralLoadWait.Receipt ticket=receipt();
            check(next(ticket,100+age,true,false)==(remain>=35?Math.min(250,remain):0));
        }
        check(next(new LiteralLoadWait.Receipt(null,REQUEST,100,2,7,5,3,1,1),110,true,false)==0);
        check(next(new LiteralLoadWait.Receipt(RUN,null,100,2,7,5,3,1,1),110,true,false)==0);
        check(next(new LiteralLoadWait.Receipt(RUN,REQUEST,-1,2,7,5,3,1,1),110,true,false)==0);
        check(next(new LiteralLoadWait.Receipt(RUN,REQUEST,100,2,7,5,3,0,1),110,true,false)==0);
        System.out.println("Literal accepted-action loading controls: "+checks);
    }
}
