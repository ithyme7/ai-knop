package nl.lokaal.aiknop;

import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.widget.Toast;
import java.util.*;
import java.util.concurrent.*;

/** The list stays in the app process. A component can only be opened if
 * Android still lists it as a launcher when the person presses Start. */
final class PhoneApps {
    private static final Handler ui=new Handler(Looper.getMainLooper());
    private static final ExecutorService worker=Executors.newSingleThreadExecutor();
    private static List<Phone.Entry> recent;
    private static long queried;
    interface Callback {void done(Phone.Matches result);}
    interface ListCallback {void done(List<Phone.Entry> list);}
    static Future<?> all(Context context,ListCallback cb){return available(context,null,cb);}
    static Future<?> available(Context context,String pkg,ListCallback cb){
        Context c=context.getApplicationContext();
        return worker.submit(()->{
            ArrayList<Phone.Entry> choices=new ArrayList<>();
            try{
                Set<String> seen=new HashSet<>();
                for(Phone.Entry item:read(c,pkg)){
                    if(!item.pkg.equals(c.getPackageName())&&Controls.allowed(item.pkg)&&!Live.blocked(item.pkg,item.label)
                         &&seen.add(item.pkg))choices.add(item);
                }
            }catch(RuntimeException ignored){}
            if(!Thread.currentThread().isInterrupted())ui.post(()->cb.done(choices));
        });
    }
    private static Intent launcher(String pkg){
        Intent i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        if(pkg!=null)i.setPackage(pkg);
        return i;
    }
    private static boolean usable(ActivityInfo a){
        return a!=null&&a.exported&&a.enabled&&a.applicationInfo!=null&&a.applicationInfo.enabled
             &&!"nl.lokaal.aiknop.SideVoice".equals(a.name)
             &&Assistant.clean(a.packageName,200)&&Assistant.clean(a.name,350);
    }
    private static String label(PackageManager pm,PackageItemInfo item){
        try{
            CharSequence s=item.loadLabel(pm);
            return s==null?"":s.toString();
        }catch(RuntimeException ignored){return "";}
    }
    private static List<Phone.Entry> read(Context c,String pkg){
        if(pkg==null&&recent!=null&&SystemClock.elapsedRealtime()-queried<45000)return recent;
        PackageManager pm=c.getPackageManager();
        ArrayList<Phone.Entry> list=new ArrayList<>();
        HashSet<String> seen=new HashSet<>();
        for(ResolveInfo r:pm.queryIntentActivities(launcher(pkg),0)){
            if(Thread.currentThread().isInterrupted())return Collections.emptyList();
            ActivityInfo a=r.activityInfo;
            if(!usable(a)||(pkg!=null&&!pkg.equals(a.packageName))||!seen.add(a.packageName+"/"+a.name))continue;
            String app=label(pm,a.applicationInfo),display=label(pm,a);
            list.add(new Phone.Entry(display,app,a.packageName,a.name));
        }
        Collections.sort(list,Comparator.comparing((Phone.Entry a)->a.labelKey).thenComparing(a->a.pkg));
        if(pkg==null){recent=list;queried=SystemClock.elapsedRealtime();}
        return list;
    }
    static Future<?> find(Context context,String name,Callback cb){
        Context c=context.getApplicationContext();
        return worker.submit(()->{
            Phone.Matches result;
            try{
                String key=Phone.key(name),pkg=Aliases.packages.get(key);
                result=Phone.match(name,read(c,pkg));
                if(result.all.isEmpty()&&pkg!=null&&!Aliases.pinned.contains(key))result=Phone.match(name,read(c,null));
            }catch(RuntimeException e){result=new Phone.Matches();}
            if(!Thread.currentThread().isInterrupted()){
                Phone.Matches matches=result;
                ui.post(()->cb.done(matches));
            }
        });
    }
    static boolean start(Context c,Phone.Entry item){
        if(item==null)return false;
        try{
            for(ResolveInfo r:c.getPackageManager().queryIntentActivities(launcher(item.pkg),0)){
                ActivityInfo a=r.activityInfo;
                if(!usable(a)||!item.pkg.equals(a.packageName)||!item.activity.equals(a.name))continue;
                Intent i=Intent.makeMainActivity(new ComponentName(a.packageName,a.name))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_NO_ANIMATION|Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
                c.startActivity(i);
                return true;
            }
        }catch(RuntimeException ignored){}
        return false;
    }
    // Used by standalone speech and text when the accessibility bar is off.
    static void offer(Activity owner,String name,boolean closeWhenDone){
        Runnable finish=()->{if(closeWhenDone&&!owner.isFinishing())owner.finish();};
        AlertDialog loading=new AlertDialog.Builder(owner).setTitle("App zoeken").setMessage(name)
            .setNegativeButton("STOP",(d,i)->finish.run()).setOnCancelListener(d->finish.run()).show();
        Future<?> task=find(owner,name,matches->{
            if(!loading.isShowing()||owner.isFinishing()||owner.isDestroyed())return;
            loading.dismiss();
            AlertDialog.Builder b=new AlertDialog.Builder(owner).setNegativeButton("STOP",(d,i)->finish.run())
                .setOnCancelListener(d->finish.run());
            if(matches.one()){
                Phone.Entry item=matches.all.get(0);
                b.setTitle(item.label+" openen?").setMessage(item.pkg).setPositiveButton("Start",(d,i)->{
                    if(!start(owner,item))Toast.makeText(owner,"App niet beschikbaar",Toast.LENGTH_SHORT).show();
                    finish.run();
                });
            }else if(!matches.all.isEmpty()){
                String[] labels=new String[Math.min(10,matches.all.size())];
                for(int i=0;i<labels.length;i++){
                    Phone.Entry item=matches.all.get(i);
                    labels[i]=item.label+"\n"+item.pkg;
                }
                b.setTitle("Kies een app om te openen").setItems(labels,(d,i)->{
                    if(!start(owner,matches.all.get(i)))Toast.makeText(owner,"App niet beschikbaar",Toast.LENGTH_SHORT).show();
                    finish.run();
                });
            }else b.setTitle("App niet gevonden").setMessage("Kies in Termux AI → o en typ apps.");
            AlertDialog dialog=b.show();
            if(dialog.getButton(DialogInterface.BUTTON_POSITIVE)!=null)
                dialog.getButton(DialogInterface.BUTTON_POSITIVE).setFilterTouchesWhenObscured(true);
            if(dialog.getListView()!=null)dialog.getListView().setFilterTouchesWhenObscured(true);
        });
        loading.setOnDismissListener(d->task.cancel(true));
    }
}
