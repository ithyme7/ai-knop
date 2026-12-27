package nl.lokaal.aiknop;

import java.lang.reflect.Field;
final class LiteralPrefixCleanupTest {
    private static int checks;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("prefix cleanup control "+checks);}
    private static Object field(Object o,String name)throws Exception{
        Field f=o.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(o);
    }
    private static void wiped(LiteralPrefixShape.Frame f)throws Exception{
        must(!f.accepting());must(((StringBuilder)field(f,"data")).length()==0);
        for(String b:(String[])field(f,"buttons"))must(b==null);
        for(int p:(int[])field(f,"expectedParents"))must(p==0);
        for(int n:(int[])field(f,"buttonNodes"))must(n==0);
        for(int[] box:(int[][])field(f,"boxes"))for(int v:box)must(v==0);
    }
    private static final int C=31+LiteralPrefixShape.PASSIVE,
        H=C+LiteralPrefixShape.LEAF+LiteralPrefixShape.HEADING_FLAG,B=31+LiteralPrefixShape.CLICK+LiteralPrefixShape.LEAF;
    private static LiteralPrefixShape.Frame make(){
        LiteralPrefixShape.Frame f=new LiteralPrefixShape.Frame(0,0,100,100);
        must(f.accepting());must(f.node(-1,2,LiteralPrefixShape.LINEAR,C,0,0,100,100,null,null,false));
        must(f.node(0,0,LiteralPrefixShape.HEADING,H,1,1,99,20,"Start",null,false));
        must(f.node(0,0,LiteralPrefixShape.BUTTON,B,1,25,99,50,"Menu",null,false));return f;
    }
    public static void main(String[] args)throws Exception{
        LiteralPrefixMemory m=new LiteralPrefixMemory();LiteralPrefixShape.Frame f=make();
        must(f.finish(m,true)!=null);wiped(f);must(f.finish(m,true)==null);
        f=make();f.invalidate();wiped(f);f.invalidate();wiped(f);must(f.finish(m,true)==null);
        must(!f.node(0,0,LiteralPrefixShape.BUTTON,B,1,60,99,80,"Andere",null,false));
        f=make();must(f.finish(m,false)==null);wiped(f);
        f=new LiteralPrefixShape.Frame(0,0,100,100);must(f.node(-1,2,LiteralPrefixShape.LINEAR,C,0,0,100,100,null,null,false));
        must(f.node(0,0,LiteralPrefixShape.HEADING,H,1,1,99,20,"Start",null,false));
        must(!f.node(0,0,LiteralPrefixShape.BUTTON,B,1,25,101,50,"Menu",null,false));wiped(f);
        f=new LiteralPrefixShape.Frame(0,0,0,100);wiped(f);
        System.out.println("Literal prefix cleanup controls: "+checks);
    }
}
