package nl.lokaal.aiknop;

/** Only fixed synthetic labels. Host equivalence and actual Android runtime. */
public final class LiteralPrefixUnicodeTest {
    private static int checks;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("unicode control "+checks);}
    private static String actual(String label)throws Exception{
        return (String)KEY.invoke(null,label);
    }
    private static final java.lang.reflect.Method KEY;
    static{
        try{
            KEY=LiteralPrefixShape.Frame.class.getDeclaredMethod("key",String.class);
            KEY.setAccessible(true);
        }catch(ReflectiveOperationException e){throw new AssertionError(e);}
    }
    private static final int C=31+LiteralPrefixShape.PASSIVE,H=C+LiteralPrefixShape.LEAF+LiteralPrefixShape.HEADING_FLAG,
        B=31+LiteralPrefixShape.CLICK+LiteralPrefixShape.LEAF;
    private static LiteralPrefixMemory.Fingerprint scene(LiteralPrefixMemory m,String a,String b){
        LiteralPrefixShape.Frame f=new LiteralPrefixShape.Frame(0,0,100,100);
        must(f.node(-1,3,LiteralPrefixShape.FRAME,C,0,0,100,100,null,null,false));
        must(f.node(0,0,LiteralPrefixShape.HEADING,H,1,1,99,20,"Start",null,false));
        must(f.node(0,0,LiteralPrefixShape.BUTTON,B,1,25,99,50,a,null,false));
        f.node(0,0,LiteralPrefixShape.BUTTON,B,1,55,99,80,b,null,false);
        return f.finish(m,true);
    }
    private static void fixed()throws Exception{
        must(actual("Menu").equals("menu"));
        must(actual("Ｍｅｎｕ").equals("menu"));
        int[] space={9,10,11,12,13,32,0x85,0xa0,0x1680,0x2000,0x2001,0x2002,0x2003,0x2004,0x2005,
            0x2006,0x2007,0x2008,0x2009,0x200a,0x2028,0x2029,0x202f,0x205f,0x3000};
        for(int cp:space){
            String s=Character.toString((char)cp);
            must(actual("Meer"+s+s+"OPTIES").equals("meer opties"));
            must(actual(s+"Menu"+s).equals("menu"));
        }
        for(int cp:new int[]{0x180e,0x200b,0x2060,0xfeff}){
            String s=Character.toString((char)cp);
            must(!actual("Meer"+s+"opties").equals("meer opties"));
        }
        LiteralPrefixMemory m=new LiteralPrefixMemory();
        LiteralPrefixMemory.Fingerprint f=scene(m,"Menu","Anders");
        must(f!=null);must(f.equals(scene(m,"Menu","Anders")));
        must(scene(m,"Menu","Ｍｅｎｕ")==null);
        for(int cp:new int[]{0x20,0xa0,0x1680,0x2003,0x2028,0x202f,0x205f,0x3000}){
            String s=Character.toString((char)cp);
            must(scene(m,"Meer opties","Meer"+s+"opties")==null);
            LiteralPrefixMemory.Fingerprint p=scene(m,"Meer"+s+"opties","Anders");
            must(p!=null);
            must((cp==0x20)==p.equals(scene(m,"Meer opties","Anders")));
        }
    }
    private static void equivalence()throws Exception{
        java.util.regex.Pattern ref=java.util.regex.Pattern.compile("(?U)\\s+");
        for(int cp=0;cp<=0xffff;cp++){
            if(cp>=0xd800&&cp<=0xdfff)continue;
            String s="A"+(char)cp+" B";
            String expected=ref.matcher(java.text.Normalizer.normalize(s,java.text.Normalizer.Form.NFKC)
                .toLowerCase(java.util.Locale.ROOT)).replaceAll(" ").trim();
            must(actual(s).equals(expected));
        }
        java.util.Random random=new java.util.Random(106);
        for(int i=0;i<3000;i++){
            StringBuilder s=new StringBuilder();
            for(int j=0;j<20;j++){
                int c=random.nextInt(0x10000);
                if(c>=0xd800&&c<=0xdfff)c=32;
                s.append((char)c);
            }
            String label=s.toString();
            String expected=ref.matcher(java.text.Normalizer.normalize(label,java.text.Normalizer.Form.NFKC)
                .toLowerCase(java.util.Locale.ROOT)).replaceAll(" ").trim();
            must(actual(label).equals(expected));
        }
    }
    public static void main(String[] args)throws Exception{
        if(args.length!=1||!(args[0].equals("host")||args[0].equals("android")))throw new IllegalArgumentException("closed test mode");
        fixed();
        if(args[0].equals("host"))equivalence();
        else{
            // Confirm or falsify the diagnosis on the actual runtime; no
            // message/stack trace, only a finite categorical result.
            try{
                must("a b".equals("a  b".replaceAll("(?U)\\s+"," ")));
                System.out.println("desktop_regex_accepted");
            }catch(java.util.regex.PatternSyntaxException e){System.out.println("desktop_regex_pattern_syntax_exception");}
            catch(IllegalArgumentException e){System.out.println("desktop_regex_illegal_argument");}
        }
        System.out.println("Literal prefix Unicode controls: "+checks);
    }
}
