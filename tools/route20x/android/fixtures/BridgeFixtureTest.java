package nl.lokaal.aiknop;

final class BridgeFixtureTest {
    private static final String GOAL="open Bibliotheek";
    private static final Phone.Entry APP=new Phone.Entry("fixture");
    private static final RouteKernel.Scope SCOPE=new RouteKernel.Scope(1,1,1);
    private static final RouteKernel.Scope OTHER=new RouteKernel.Scope(1,2,1);
    private static int checked;
    private static void yes(boolean condition){if(!condition)throw new AssertionError("case "+checked);checked++;}
    private static LiveScreen start(){return new LiveScreen("first","Menu","Help");}
    private static LiveScreen middle(){return new LiveScreen("second","Meer opties","Info");}
    private static LiveScreen destination(){return new LiveScreen("third","Bibliotheek","Help");}
    private static LiveScreen heading(){LiveScreen s=new LiveScreen("final");s.title="Bibliotheek";s.nonMenu=true;return s;}
    private static final class Fixture {
        final RouteKernelBridge b=new RouteKernelBridge();
        RouteKernel.Scope scope=SCOPE;
        boolean allowed=true;
        int accepted;
        int begin(LiveScreen s){return b.begin(GOAL,APP,s,(a,screen)->scope,()->allowed);}
        boolean train(boolean proof){
            LiveScreen s=start(),m=middle(),d=destination(),end=heading();
            yes(begin(s)==RouteKernelBridge.TRAIN);Object lease=b.lease();
            yes(b.ordinaryAccepted(lease,start(),1));
            yes(b.observed(lease,m)==RouteKernelBridge.TRAIN);
            yes(b.ordinaryAccepted(lease,middle(),1));
            yes(b.observed(lease,d)==RouteKernelBridge.TRAIN);
            yes(b.ordinaryAccepted(lease,destination(),1));
            yes(b.observed(lease,end)==RouteKernelBridge.VERIFY);
            return b.publishOnVerifiedFinish(lease,end,proof);
        }
        RouteKernelBridge.Proposal propose(LiveScreen start){
            yes(begin(start)==RouteKernelBridge.REPLAY);
            RouteKernelBridge.Proposal p=b.prepare(b.lease(),GOAL,start);
            yes(p!=null&&p.decision.verified&&p.decision.index==1&&p.decision.markerIndex==2);return p;
        }
        boolean dispatch(RouteKernelBridge.Proposal p,LiveScreen screen){
            return b.dispatch(p,screen,h->{accepted++;return "nav".equals(h.option.type);});
        }
    }
    public static void main(String[] args){
        Fixture f=new Fixture();yes(f.train(true));
        LiveScreen s=start(),m=middle(),d=destination(),end=heading();
        RouteKernelBridge.Proposal p=f.propose(s);Object lease=f.b.lease();
        yes(f.dispatch(p,start())&&f.accepted==1);
        yes(!f.dispatch(p,start())&&f.accepted==1);
        yes(f.b.observed(lease,m)==RouteKernelBridge.REPLAY);
        p=f.b.prepare(lease,GOAL,m);yes(p!=null&&f.dispatch(p,middle()));
        yes(f.b.observed(lease,d)==RouteKernelBridge.REPLAY);
        p=f.b.prepare(lease,GOAL,d);yes(p!=null&&f.dispatch(p,destination()));
        yes(f.b.observed(lease,end)==RouteKernelBridge.VERIFY&&f.accepted==3);
        yes(!f.b.publishOnVerifiedFinish(lease,end,true)&&f.b.mode()==RouteKernelBridge.OFF);
        // No independently verified completion -> no replay witness.
        Fixture noProof=new Fixture();yes(!noProof.train(false));yes(noProof.begin(start())==RouteKernelBridge.TRAIN);noProof.b.stop();
        // Reject stale callback and mismatched scope before touching anything.
        p=f.propose(start());f.scope=OTHER;yes(!f.dispatch(p,start())&&f.accepted==3);
        yes(f.begin(start())==RouteKernelBridge.TRAIN);f.b.stop();f.scope=SCOPE;
        p=f.propose(start());f.allowed=false;yes(!f.dispatch(p,start())&&f.accepted==3);f.allowed=true;
        p=f.propose(start());f.b.stop();yes(!f.dispatch(p,start())&&f.accepted==3);
        p=f.propose(start());f.b.invalidate(false);yes(!f.dispatch(p,start())&&f.accepted==3);
        yes(f.begin(start())==RouteKernelBridge.OFF);
        f.b.invalidate(true);yes(f.begin(start())==RouteKernelBridge.TRAIN);f.b.stop();
        // Unknown/duplicate controls, content, mask and absent provenance.
        yes(f.begin(new LiveScreen("duplicate","Menu","Menu"))==RouteKernelBridge.OFF);
        yes(f.begin(new LiveScreen("unknown","Menu","Home"))==RouteKernelBridge.OFF);
        LiveScreen masked=start();masked.masks.add(1);yes(f.begin(masked)==RouteKernelBridge.OFF);
        LiveScreen content=start();content.nonMenu=true;yes(f.begin(content)==RouteKernelBridge.OFF);
        f.scope=null;yes(f.begin(start())==RouteKernelBridge.OFF);f.scope=SCOPE;
        yes(f.begin(start())==RouteKernelBridge.TRAIN);
        Object previous=f.b.lease();yes(f.begin(start())==RouteKernelBridge.TRAIN);
        yes(!f.b.ordinaryAccepted(previous,start(),1));f.b.stop();
        yes(f.begin(start())==RouteKernelBridge.TRAIN);lease=f.b.lease();
        yes(f.b.ordinaryAccepted(lease,start(),1));
        yes(f.b.observed(lease,heading())==RouteKernelBridge.OFF); // wrong causal action
        System.out.println(checked+" bridge fixture assertions passed (synthetic, no Android execution)");
    }
}
