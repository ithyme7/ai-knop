package nl.lokaal.aiknop;

/** Pure, exhaustive in-memory identity guards. No Android observations. */
final class StudyIdentityTest {
    private static int checks;
    private static void check(boolean yes,String label){checks++;if(!yes)throw new AssertionError(label);}
    private static StudyInstallIdentity.Stamp stamp(int bits){
        return new StudyInstallIdentity.Stamp((bits&1)==0?4:5,(bits&2)==0?10123:10124,
            (bits&4)==0?10:11,(bits&8)==0?20:21,(bits&16)==0?1:2,(bits&32)==0?"/a/base.apk":"/b/base.apk");
    }
    public static void main(String[] args){
        for(int bits=0;bits<64;bits++){
            StudyInstallIdentity bound=new StudyInstallIdentity();
            check(bound.accept(1,stamp(0)),"bind atlas");
            check(bound.accept(2,stamp(1)),"bind kompas");
            check(bound.accept(1,stamp(bits))==(bits==0),"immutable stamp");
            check(bound.accept(1,stamp(0))==(bits==0),"no revived key");
            check(bound.accept(2,stamp(1)),"separate fixture");
            check(!bound.accept(2,null)&&!bound.accept(2,stamp(1)),"missing install revokes");
        }
        StudyInstallIdentity fresh=new StudyInstallIdentity();
        check(!fresh.accept(0,stamp(0))&&!fresh.accept(3,stamp(0)),"closed package keys");
        check(!fresh.accept(1,null)&&fresh.accept(1,stamp(0)),"unbound invalid never learns");
        for(StudyInstallIdentity.Stamp bad:new StudyInstallIdentity.Stamp[]{
                new StudyInstallIdentity.Stamp(-1,1,1,2,1,"/a"),
                new StudyInstallIdentity.Stamp(Long.MAX_VALUE,1,1,2,1,"/a"),
                new StudyInstallIdentity.Stamp(0,0,1,2,1,"/a"),
                new StudyInstallIdentity.Stamp(0,1,0,2,1,"/a"),
                new StudyInstallIdentity.Stamp(0,1,3,2,1,"/a"),
                new StudyInstallIdentity.Stamp(0,1,1,2,0,"/a"),
                new StudyInstallIdentity.Stamp(0,1,1,2,1,null),
                new StudyInstallIdentity.Stamp(0,1,1,2,1,"")}){
            StudyInstallIdentity unknown=new StudyInstallIdentity();
            check(!unknown.accept(1,bad)&&unknown.accept(1,stamp(0)),"invalid cannot bind");
        }
        String[] in={null,"","nl.routeproef.atlas","nl.routeproef.kompas","nl.routeproef.atlas.work","com.example","nl.routeproef.Atlas"};
        int[] expected={0,0,1,2,0,0,0};
        for(int i=0;i<in.length;i++)check(StudyInstallIdentity.fixture(in[i])==expected[i],"closed fixture package");
        System.out.println("{\"study_install_identity_controls\":"+checks+",\"physical_device_runs\":0}");
    }
}
