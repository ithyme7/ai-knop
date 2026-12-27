package nl.lokaal.aiknop;

/** Finite synthetic fixtures only. Exact package AND visible app label. */
final class LiteralFixtureNames {
    private LiteralFixtureNames(){}
    static int fixture(String pkg){return StudyInstallIdentity.fixture(pkg);}
    static boolean matches(String pkg,String label){
        int n=fixture(pkg);
        return n==1?"Routeproef Atlas".equals(label):n==2&&"Routeproef Kompas".equals(label);
    }
    static boolean selected(String current,String pkg,String label,String named){
        return current!=null&&current.equals(pkg)&&matches(pkg,label)&&label.equals(named);
    }
    /** Distinct local identities. Never used as authorization. */
    static final class Tokens {
        private final Object atlas=new Object(),kompas=new Object();
        Object forFixture(String pkg,boolean installationVerified){
            if(!installationVerified)return null;
            int n=fixture(pkg);
            return n==1?atlas:n==2?kompas:null;
        }
    }
}
