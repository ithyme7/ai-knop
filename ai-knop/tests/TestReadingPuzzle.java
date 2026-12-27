package nl.lokaal.aiknop;
import java.util.*;

public final class TestReadingPuzzle {
    public static void main(String[] args) {
        Random random=new Random(582943);
        for(int i=0;i<4096;i++){
            ReadingPuzzle p=new ReadingPuzzle(random);
            Set<Integer> ids=new HashSet<>(),values=new HashSet<>();
            int better=0,eligible=0;
            boolean found=false,boundary=false;
            assert p.rows.length==p.pages*4&&p.pages>=3&&p.pages<=6;
            assert GoalInput.allowed(p.goal);
            for(int[] row:p.rows){
                assert ids.add(row[0])&&values.add(row[1]);
                if(row[2]==p.limit)boundary=true;
                if(p.atLeast?row[2]<p.limit:row[2]>p.limit)continue;
                eligible++;
                if(row[0]==p.answer[0]&&row[1]==p.answer[1])found=true;
                if(p.maximum?row[1]>p.answer[1]:row[1]<p.answer[1])better++;
            }
            assert found&&boundary&&better==p.rank-1&&eligible==p.answer[2];
            String raw=p.answer[0]+", "+p.answer[1]+", "+p.answer[2];
            assert ReadingPuzzle.format(raw)&&Arrays.equals(ReadingPuzzle.numbers(raw),p.answer);
            assert !ReadingPuzzle.format("mogelijk "+raw)&&!ReadingPuzzle.format(raw+" 1");
            assert ReadingPuzzle.numbers(raw+" 1").length==0;
            assert ReadingPuzzle.numbers(null).length==0;
        }
        TaskLease lease=new TaskLease(10000);
        assert !lease.owns("test");
        assert lease.accept(1,"step","test",1,true)&&lease.owns("test")&&!lease.owns("ander");
        assert lease.accept(2,"stop","",0,false)&&!lease.owns("test");
        System.out.println("4096 generated sheets, distinct identities, rank, threshold, answer shape and lease OK");
    }
}
