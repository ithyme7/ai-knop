package nl.lokaal.aiknop;

/** Pure categorical scanner identity checks. An adapter still has to
 * independently supply the eligibility of actual Android nodes. */
final class RouteHeadingIdentityTest {
    private static int checks;
    private static void check(boolean ok,String label){checks++;if(!ok)throw new AssertionError(label);}
    private static RouteHeadingIdentity.Frame<String> good(String title){
        RouteHeadingIdentity.Frame<String> frame=new RouteHeadingIdentity.Frame<>();
        frame.see(title,null,true,true,"native-source");return frame;
    }
    public static void main(String[] args){
        // Exhaustively distinguish initial proof, active ordinary training,
        // warmed replay, model-sharing, vision, permission and absent lease.
        for(int mask=0;mask<128;mask++){
            boolean requested=(mask&1)!=0,tried=(mask&2)!=0,lease=(mask&4)!=0,permitted=(mask&8)!=0,
                vision=(mask&16)!=0,shared=(mask&32)!=0,training=(mask&64)!=0;
            boolean expected=requested&&permitted&&!vision&&(shared?lease&&training:(!tried||lease));
            check(RouteHeadingIdentity.captureAllowed(requested,tried,lease,permitted,vision,shared,training)==expected,
                "same owned training lease only after structural model share");
        }
        for(int code=1;code<=16;code++){
            String title=StructuralRows.label(code);
            RouteHeadingIdentity.Frame<String> frame=good(title);
            RouteHeadingIdentity.Proof<String> proof=frame.prove();
            check(proof!=null&&proof.code==code&&"native-source".equals(proof.source),"unique structural heading");
            for(String desc:new String[]{null,"",title,title.toLowerCase(java.util.Locale.ROOT)," "+title,title+" "}) {
                frame=new RouteHeadingIdentity.Frame<>();frame.see(title,desc,true,true,"node");
                check((frame.prove()!=null)==(desc==null||desc.isEmpty()||desc.equals(title)),"exact description");
            }
            // Duplicate title mentions invalidate both orderings, regardless
            // of whether the other node is a heading, text or a control.
            for(String duplicate:new String[]{title,title.toLowerCase(java.util.Locale.ROOT)," "+title,title+" "})
                for(int mask=0;mask<8;mask++){
                    boolean first=(mask&1)!=0,asDesc=(mask&2)!=0,heading=(mask&4)!=0;
                    frame=new RouteHeadingIdentity.Frame<>();
                    if(first)frame.see(asDesc?null:duplicate,asDesc?duplicate:null,heading,false,null);
                    frame.see(title,title,true,true,"node");
                    if(!first)frame.see(asDesc?null:duplicate,asDesc?duplicate:null,heading,false,null);
                    check(frame.prove()==null,"related duplicate");
                }
            frame=good(title);String other=StructuralRows.label(code==16?1:code+1);
            frame.see(other,null,false,false,null);
            check(frame.prove()!=null,"unrelated structural button is not a second title");
            frame=good(title);frame.see(other,null,true,true,"other");
            check(frame.prove()==null,"two headings");
            frame=good(title);frame.see("Andere tekst",null,true,true,"unknown");
            check(frame.prove()==null,"unknown additional heading");
            frame=good(title);frame.reject();check(frame.prove()==null,"foreign or unsupported tree");
            frame=good(title);frame.see(new String(new char[101]),null,false,false,null);
            check(frame.prove()==null,"oversized label cannot hide duplicate");
            for(int mask=0;mask<8;mask++){
                boolean heading=(mask&1)!=0,eligible=(mask&2)!=0,source=(mask&4)!=0;
                frame=new RouteHeadingIdentity.Frame<>();frame.see(title,null,heading,eligible,source?"node":null);
                check((frame.prove()!=null)==(mask==7),"native eligibility proof");
            }
            for(String bad:new String[]{" "+title,title+" ",title.toLowerCase(java.util.Locale.ROOT)}){
                frame=new RouteHeadingIdentity.Frame<>();frame.see(bad,null,true,true,"node");
                check((frame.prove()!=null)==bad.equals(title),"no normalizing a candidate heading");
            }
        }
        check(!RouteHeadingIdentity.exact(0,"",""),"invalid code");
        check(!RouteHeadingIdentity.exact(17,"",""),"out of range code");
        System.out.println("{\"route_heading_identity_controls\":"+checks+"}");
    }
}
