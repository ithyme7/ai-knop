package nl.lokaal.aiknop;
import java.io.*;
public final class TestBrief {
    static void require(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args)throws Exception{
        String last=" Einde van de opdracht. Verwijder niets.";
        String large="森".repeat(Brief.MAX-last.length())+last;
        String old="🌿".repeat(50000);
        require(Brief.LIMIT+Brief.OFFSET<2*1024*1024);
        require(Brief.OFFSET>MediaPlan.OFFSET+3*MediaPlan.MAX_BYTES);
        require(Brief.external(large,"")&&!Brief.external("Lees dit",""));
        require(!Brief.external("a".repeat(1200),"")&&Brief.external("a".repeat(1201),""));
        require(GoalInput.allowed(large)&&!GoalInput.consequence(large));
        require(!GoalInput.allowed(large+"x"));
        require(!GoalInput.allowed("a ".repeat(48000)+"mijn pincode 4321"));
        require(GoalInput.allowed(old));
        require(GoalInput.planFirst(large));
        require(!Goal.draft("taak live bevestig de betaling"));
        require(Goal.draft("taak live "+large));
        boolean fail=false;
        try{Brief.encode(12,"a".repeat(100001),"");}
        catch(IllegalArgumentException ex){fail=true;}
        require(fail);
        try(DataOutputStream out=new DataOutputStream(System.out)){
            for(String[] pair:new String[][]{{"X".repeat(1201),""},{large,""},{old,""},{large,old},{large,large}}){
                byte[] blob=Brief.encode(17,pair[0],pair[1]);
                require(blob.length<=Brief.LIMIT);
                out.writeInt(blob.length);out.writeInt((int)Brief.checksum(blob));out.write(blob);
            }
        }
    }
}
