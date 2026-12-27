package nl.lokaal.aiknop;

/** In-memory, study-only install identity. Never persist package paths or user identifiers.
 * If a bound fixture's install identity becomes unknown/different, disable its learned
 * key until process restart, rather than allowing a stale witness to be revived. */
final class StudyInstallIdentity {
    static int fixture(String pkg){
        if("nl.routeproef.atlas".equals(pkg))return 1;
        if("nl.routeproef.kompas".equals(pkg))return 2;
        return 0;
    }
    static final class Stamp {
        final long serial,first,last,version;
        final int uid;
        final String source;
        Stamp(long serial,int uid,long first,long last,long version,String source){
            this.serial=serial;this.uid=uid;this.first=first;this.last=last;
            this.version=version;this.source=source;
        }
        boolean valid(){
            return serial>=0&&serial<Long.MAX_VALUE&&uid>0&&first>0&&last>=first&&
                version>0&&source!=null&&!source.isEmpty()&&source.length()<=1024;
        }
        boolean same(Stamp s){
            return s!=null&&valid()&&s.valid()&&serial==s.serial&&uid==s.uid&&
                first==s.first&&last==s.last&&version==s.version&&source.equals(s.source);
        }
    }
    private final Stamp[] stamps=new Stamp[2];
    private final boolean[] revoked=new boolean[2];
    boolean accept(int code,Stamp candidate){
        if(code<1||code>2)return false;
        int i=code-1;
        if(revoked[i])return false;
        if(candidate==null||!candidate.valid()||stamps[i]!=null&&!stamps[i].same(candidate)){
            if(stamps[i]!=null)revoked[i]=true;
            return false;
        }
        if(stamps[i]==null)stamps[i]=candidate;
        return true;
    }
}
