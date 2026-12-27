package nl.lokaal.aiknop;
final class CatalogOverlapTest {
    private static int checks;
    private static boolean bit(int n,int i){return (n&(1<<i))!=0;}
    private static void expect(boolean a,boolean b){checks++;if(a!=b)throw new AssertionError("gate "+checks);}
    public static void main(String[] args){
        for(int i=0;i<128;i++)expect(CatalogOverlapGate.start(bit(i,0),bit(i,1),bit(i,2),bit(i,3),
            bit(i,4),bit(i,5),bit(i,6)),i==63);
        for(int i=0;i<16;i++)expect(CatalogOverlapGate.cancel(bit(i,0),bit(i,1),bit(i,2),bit(i,3)),
            bit(i,0)&&(!bit(i,1)||!bit(i,2)||bit(i,3)));
        System.out.println("{\"catalog_overlap_controls\":"+checks+"}");
    }
}
