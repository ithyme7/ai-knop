package nl.lokaal.aiknop;
public class TestUpdates {
 public static void main(String[] args){
  String self="nl.lokaal.aiknop";String[] sig={"abc"},p={"one","two"};
  assert UpdatePolicy.accepts(self,self,27,28,28,sig,sig,p,p);
  assert !UpdatePolicy.accepts(self,"com.other",27,28,28,sig,sig,p,p);
  assert !UpdatePolicy.accepts(self,self,28,28,28,sig,sig,p,p);
  assert !UpdatePolicy.accepts(self,self,27,26,26,sig,sig,p,p);
  assert !UpdatePolicy.accepts(self,self,27,28,29,sig,sig,p,p);
  assert !UpdatePolicy.accepts(self,self,27,28,28,sig,new String[]{"other"},p,p);
  assert !UpdatePolicy.accepts(self,self,27,28,28,sig,null,p,p);
  assert !UpdatePolicy.accepts(self,self,27,28,28,sig,sig,p,new String[]{"one","three"});
  System.out.println("OK updater package, signer, new permission, version check");
 }
}
