package nl.lokaal.aiknop;

public class TestInputPair {
    static int checks;
    static void ok(boolean b){if(!b)throw new AssertionError(checks);checks++;}
    static void rejected(Runnable fn){
        try{fn.run();throw new AssertionError(checks);}catch(IllegalStateException expected){checks++;}
    }
    public static void main(String[] args){
        for(int token:new int[]{0,1,872373,16777215}){
            String name=InputPair.label(token),cmd=InputPair.command(token);
            String v2="Actions To Perform: "+cmd+"\nNot In AutoInput: true\nNot In Tasker: true\nSeparator: ,\nCheck Millis: 1000";
            String v1="Type: Text\nValue: "+name+"\nAction : Click";
            ok(InputPair.accepts(v2,token,false));
            ok(InputPair.accepts(v1,token,true));
            ok(!InputPair.accepts(v1,token,false));ok(!InputPair.accepts(v2,token,true));
            ok(!InputPair.accepts(v2,token^1,false));ok(!InputPair.accepts(v1,token^1,true));
            for(String attack:new String[]{v2+"\n"+cmd,cmd+cmd,cmd+"\nback()",cmd+"\nswipe(1,2)",
                    cmd+"\u202e",cmd.replace(name,"%variable"),cmd.replace(name,"STOP"),
                    cmd.replace("text,","id,"),"click(point,0,0)",v2.replace("true","false")," ",null}){
                ok(!InputPair.accepts(attack,token,false));
            }
            ok(new LiveTargets("Tik op ‘"+name+"’.").includes(name));
        }
        for(int stopAt=-1;stopAt<6;stopAt++){
            InputPair p=new InputPair();
            int[] sides=new int[2];
            for(int j=0;j<InputPair.NATIVE+InputPair.SITE;j++){
                final int i=j;
                if(i%4==0){sides[0]=sides[1]=0;}
                int side=InputPair.route(i);sides[side]++;
                if(i%4==3)ok(sides[0]==2&&sides[1]==2);
                ok(p.active(i)&&!p.active(i-1));
                if(stopAt==0){p.stop();rejected(()->p.begin(i,0));break;}
                p.begin(i,100);rejected(()->p.begin(i,101));
                if(stopAt==1){p.stop();rejected(()->p.send(i,200));break;}
                p.send(i,200);rejected(()->p.send(i,201));
                if(stopAt==2){p.stop();rejected(()->p.returned(i,203));break;}
                p.returned(i,203);ok(p.take(i)==null);
                if(stopAt==3){p.stop();rejected(()->p.effect(i,210));break;}
                rejected(()->p.effect(i,4000001000L));
                p.effect(i,210);rejected(()->p.effect(i,211));
                if(stopAt==4){p.stop();rejected(()->p.frame(i,230));break;}
                if(side==0)p.frame(i,220);else p.checked(i,220);
                ok(p.take(i)==null);
                if(stopAt==5){p.stop();ok(p.take(i)==null);break;}
                if(side==1)p.frame(i,240);else p.checked(i,240);
                long[] r=p.take(i);
                ok(r[0]==i&&r[1]==(i>=44?1:0)&&r[2]==side&&r[3]==100&&r[4]==3&&r[5]==10&&
                   r[6]==(side==0?20:40)&&r[7]==(side==1?20:40));
                ok(p.take(i)==null);
            }
            ok(!p.active(p.index));
        }
        System.out.println("InputPair • "+checks+" checks, ABBA, stale, STOP, double effect, rejected unrelated actions");
    }
}
