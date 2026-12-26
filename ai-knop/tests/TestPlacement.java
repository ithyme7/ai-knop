package nl.lokaal.aiknop;
class TestPlacement {
 public static void main(String[] args){
  int checks=0;
  for(int size:new int[]{108,162,216})for(int width:new int[]{90,720,1080,2400})for(int x:new int[]{-1,0,90,600,2300,9999}){
   int result=Placement.limit(x,width,size);
   if(result<0 || result>Math.max(0,width-size) || x>=0 && x<=width-size && result!=x)throw new AssertionError();
   checks++;
  }
  if(!Placement.message(false,false,null).startsWith("Nog") ||
     !Placement.message(true,true,null).startsWith("Knop actief") ||
     !Placement.message(true,false,"test").contains("test") ||
     !Placement.message(true,false,null).startsWith("Knop uit"))throw new AssertionError();
  System.out.println(checks+" positions, 4 states OK");
 }
}
