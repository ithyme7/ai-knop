package nl.lokaal.aiknop;

/** Only the exact previously checked signed Atlas install on the owned
 * API35 AVD. Not a general application resolver or permission grant. */
final class LiteralPrefixStudyScope implements LiveAgent.PrefixIdentity {
    final LiteralStudyScope scope;
    private final Object token=new Object();
    LiteralPrefixStudyScope(Controls service){scope=new LiteralStudyScope(service);}
    public Object current(){return scope.exactTarget()?token:null;}
}
