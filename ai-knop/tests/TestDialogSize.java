package nl.lokaal.aiknop;
public class TestDialogSize {
    static int checks;
    static void ok(boolean b){if(!b)throw new AssertionError(checks);checks++;}
    public static void main(String[] args){
        for(int i=-100;i<101;i++){
            int f=DialogSize.font(i),r=DialogSize.rows(i);
            ok(f>=14&&f<=22);
            ok(r==0||r>=2&&r<=12);
        }
        for(int h:new int[]{320,640,780,915,1040})
            for(int ime:new int[]{0,245,350,460})
                for(int rows:new int[]{-1,0,2,5,12,10000000})
                    for(int drag:new int[]{-400,0,50,195,1200}){
                        int limit=Math.max(0,h-ime-56);
                        int size=DialogSize.fit(22,220,rows,29,14,drag,limit);
                        ok(size>=0&&size<=limit);
                        if(limit>=65)ok(size>=65);
                        if(limit>=195&&drag==195)ok(size==195);
                        if(limit>=263&&drag==0&&rows==0)ok(size==263);
                    }
        for(String q:new String[]{"Hoe werkt een koelkast?","wat is 40 plus 13","hoi","leg uit wat dit betekent","Waarom is gras groen?"})
            ok(DialogSize.conversation(q,false));
        for(String q:new String[]{"open Instagram","STOP","kijk mee","tik op Zoeken","waar zit de knop","zoek op YouTube naar ijs","live, zoek een route","selecteer alles","swipe omhoog","wat zie je op mijn scherm?"})
            ok(!DialogSize.conversation(q,true));
        ok(DialogSize.conversation("Maak het wat groter",true));
        String task="zoek in Chrome naar sterren en open het eerste resultaat";
        for(String prefix:new String[]{"Neem over, ","neem het over en ","neem mijn scherm over: ","Bedien "})
            ok(task.equals(DialogSize.controlGoal(prefix+task)));
        for(String q:new String[]{"Hoe neem ik het over?","neem over","Bediening aan","Schrijf 'neem over' in Notes"})
            ok(DialogSize.controlGoal(q)==null);
        System.out.println("OK "+checks+" reply sizes and routing decisions");
    }
}
