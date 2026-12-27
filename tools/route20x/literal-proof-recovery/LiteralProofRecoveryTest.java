package nl.lokaal.aiknop;

public final class LiteralProofRecoveryTest {
    private static int checks;
    private static final Object OWNER=new Object(),REQUEST=new Object(),OTHER=new Object();
    private static void check(boolean actual,boolean expected,String name){
        checks++;if(actual!=expected)throw new AssertionError(name);
    }
    private static boolean eligible(boolean proven,boolean scope,boolean view,boolean stop,long start,long now,
            long windows,int contents,long badWindows,long badContents){
        return LiteralProofRecovery.eligible(proven,scope,view,stop,start,now,10,windows,20,contents,3,badWindows,4,badContents);
    }
    private static LiteralProofRecovery.Ticket ticket(){
        return new LiteralProofRecovery.Ticket(OWNER,REQUEST,1000,7,9,11,13,15,17,19,21,23,25);
    }
    public static void main(String[] args){
        for(int mask=0;mask<16;mask++)for(int dw=-1;dw<=4;dw++)for(int dc=-1;dc<=4;dc++)
            for(int uw=-1;uw<=1;uw++)for(int uc=-1;uc<=1;uc++)for(int age:new int[]{-1,0,1,35,499,500,501,10000}){
            boolean expected=mask==15&&dw>=0&&dc>=0&&dw<=2&&dc<=2&&dw+dc>=1&&dw+dc<=3&&uw==0&&uc==0&&age>=0&&age<=500;
            check(eligible((mask&1)!=0,(mask&2)!=0,(mask&4)!=0,(mask&8)!=0,1000,1000+age,10+dw,20+dc,3+uw,4+uc),expected,"eligible "+mask+"/"+dw+"/"+dc+"/"+uw+"/"+uc+"/"+age);
        }
        check(eligible(true,true,true,true,-1,0,11,20,3,4),false,"invalid age origin");
        check(eligible(true,true,true,true,0,Long.MAX_VALUE,11,20,3,4),false,"age overflow");
        check(eligible(true,true,true,true,0,0,Long.MAX_VALUE,20,3,4),false,"huge delta");
        check(LiteralProofRecovery.eligible(true,true,true,true,0,0,-1,0,20,20,3,3,4,4),false,"missing window snapshot");
        check(LiteralProofRecovery.eligible(true,true,true,true,0,0,10,11,-1,0,3,3,4,4),false,"missing content snapshot");
        check(LiteralProofRecovery.eligible(true,true,true,true,0,0,10,11,20,20,-1,-1,4,4),false,"missing unsafe window snapshot");
        check(LiteralProofRecovery.eligible(true,true,true,true,0,0,10,11,20,20,3,3,-1,-1),false,"missing unsafe content snapshot");
        for(int m=0;m<16384;m++){
            LiteralProofRecovery.Ticket t=ticket();
            boolean result=t.take((m&1)==0?OWNER:OTHER,(m&2)==0?REQUEST:OTHER,(m&4)==0?1240:1241,
                (m&8)==0?7:8,(m&16)==0?9:10,(m&32)==0?11:12,(m&64)==0?13:14,(m&128)==0?15:16,
                (m&256)==0?17:18,(m&512)==0?19:20,(m&1024)==0?21:22,(m&2048)==0?23:24,
                (m&4096)==0?25:26,(m&8192)==0,true);
            check(result,m==0,"ticket identity "+m);
            check(t.take(OWNER,REQUEST,1000,7,9,11,13,15,17,19,21,23,25,true,true),false,"consumed "+m);
        }
        check(ticket().take(OWNER,REQUEST,1000,7,9,11,13,15,17,19,21,23,25,true,false),false,"lost root");
        check(ticket().take(OWNER,REQUEST,999,7,9,11,13,15,17,19,21,23,25,true,true),false,"clock reversal");
        check(ticket().take(OWNER,REQUEST,Long.MAX_VALUE,7,9,11,13,15,17,19,21,23,25,true,true),false,"late callback");
        check(ticket().take(OWNER,REQUEST,1000,7,9,11,13,15,17,19,21,23,25,true,true),true,"immediate fresh");
        System.out.println("Literal terminal replacement controls: "+checks);
    }
}
