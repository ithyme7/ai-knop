package nl.lokaal.aiknop;

final class LiteralPrefixShapeTest {
    private static int checks;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("shape control "+checks);}
    private static final int C=31+LiteralPrefixShape.PASSIVE,H=C+LiteralPrefixShape.LEAF+LiteralPrefixShape.HEADING_FLAG,
        B=31+LiteralPrefixShape.CLICK+LiteralPrefixShape.LEAF;
    private static LiteralPrefixShape.Frame shape(String title,String first,String second,int shift,int x,int flags,boolean forbidden){
        LiteralPrefixShape.Frame f=new LiteralPrefixShape.Frame(shift,shift,100+shift,100+shift);
        f.node(-1,3,LiteralPrefixShape.LINEAR,C,shift,shift,100+shift,100+shift,null,null,false);
        f.node(0,0,LiteralPrefixShape.HEADING,H,shift+1,shift+1,shift+99,shift+20,title,null,false);
        f.node(0,0,LiteralPrefixShape.BUTTON,flags,shift+1+x,shift+25,shift+99,shift+50,first,null,forbidden);
        f.node(0,0,LiteralPrefixShape.BUTTON,B,shift+1,shift+55,shift+99,shift+80,second,null,false);
        return f;
    }
    private static LiteralPrefixMemory.Fingerprint scene(LiteralPrefixMemory m,String title,String first,String second,int shift,int x){
        return shape(title,first,second,shift,x,B,false).finish(m,true);
    }
    public static void main(String[] args){
        LiteralPrefixMemory m=new LiteralPrefixMemory();
        LiteralPrefixMemory.Fingerprint base=scene(m,"Start","Menu","Anders",0,0);
        must(base!=null);must(base.equals(scene(m,"Start","Menu","Anders",0,0)));
        must(base.equals(scene(m,"Start","Menu","Anders",10,0)));
        must(!base.equals(scene(m,"Start","Anders","Menu",0,0)));
        must(!base.equals(scene(m,"Start","Menu","Anders",0,1)));
        must(!base.equals(scene(m,"Start!","Menu","Anders",0,0)));
        must(!base.equals(scene(m,"Start","menu","Anders",0,0)));
        must(!base.equals(scene(m,"Start","Menu","Anders!",0,0)));
        must(!base.equals(scene(new LiteralPrefixMemory(),"Start","Menu","Anders",0,0)));
        LiteralPrefixShape.Frame f=shape("Start","Menu","Anders",0,0,B,false);
        must(f.finish(m,true)!=null);must(f.finish(m,true)==null);
        must(!f.node(0,0,LiteralPrefixShape.BUTTON,B,1,1,2,2,"Other",null,false));
        must(shape("Start","Menu","Anders",0,0,B,true).finish(m,true)==null);
        must(shape("Start","Menu","Anders",0,0,B,false).finish(m,false)==null);
        // All 512 possible flag sets; exactly the safe plain button survives.
        for(int flags=0;flags<512;flags++)must((shape("Start","Menu","Anders",0,0,flags,false).finish(m,true)!=null)==(flags==B));
        for(String bad:new String[]{"Menu","menu","Ｍｅｎｕ","Menu ","","\u200bMenu","Menu\n",null,"x".repeat(97)}){
            must(scene(m,"Start","Menu",bad,0,0)==null);
        }
        // Incomplete/foreign/overlapping/clipped/ambiguous tree, not a local route.
        for(int variant=0;variant<9;variant++){
            f=new LiteralPrefixShape.Frame(0,0,100,100);
            f.node(-1,variant==0?4:3,LiteralPrefixShape.LINEAR,C,0,0,100,100,null,null,false);
            f.node(0,0,LiteralPrefixShape.HEADING,H,1,1,99,20,"Start",null,false);
            f.node(0,0,LiteralPrefixShape.BUTTON,B,1,25,99,50,"Menu",null,false);
            f.node(variant==1?1:0,0,variant==2?LiteralPrefixShape.HEADING:variant==3?0:LiteralPrefixShape.BUTTON,
                variant==2?H:B,variant==4?-1:1,variant==5?49:55,variant==6?101:99,80,"Other",variant==7?"Conflict":null,variant==8);
            must(f.finish(m,true)==null);
        }
        f=new LiteralPrefixShape.Frame(0,0,100,100);
        must(!f.node(-1,40,LiteralPrefixShape.FRAME,C,0,0,100,100,null,null,false));
        must(f.finish(m,true)==null);
        f=new LiteralPrefixShape.Frame(0,0,100,100);
        must(f.node(-1,2,LiteralPrefixShape.FRAME,C,0,0,100,100,null,null,false));
        must(f.node(0,0,LiteralPrefixShape.HEADING,H,1,1,99,20,"Start",null,false));
        must(f.node(0,1,LiteralPrefixShape.LINEAR,C,1,25,99,80,null,null,false));
        must(!f.node(2,0,LiteralPrefixShape.BUTTON,B,0,30,99,60,"Menu",null,false));must(f.finish(m,true)==null);
        f=new LiteralPrefixShape.Frame(0,0,100,100);
        must(f.node(-1,2,LiteralPrefixShape.FRAME,C,0,0,100,100,null,null,false));
        must(f.node(0,0,LiteralPrefixShape.HEADING,H,1,1,99,20,"Start",null,false));
        must(f.node(0,1,LiteralPrefixShape.LINEAR,C,1,25,99,80,null,null,false));
        must(f.node(2,0,LiteralPrefixShape.BUTTON,B,1,30,99,60,"Menu","Menu",false));
        must(f.finish(m,true)!=null);
        must(LiteralPrefixShape.role("android.widget.Button")==LiteralPrefixShape.BUTTON);
        must(LiteralPrefixShape.role("android.webkit.WebView")==0);
        must(LiteralPrefixShape.role("android.widget.EditText")==0);
        must(LiteralPrefixShape.role("android.widget.ImageButton")==0);
        must(LiteralPrefixShape.role(null)==0);
        System.out.println("Literal prefix shape controls: "+checks);
    }
}
