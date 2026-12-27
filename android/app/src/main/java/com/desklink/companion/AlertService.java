package com.desklink.companion;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.IBinder;
import android.os.SystemClock;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.HashSet;
import java.util.Set;
import java.util.Collections;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

public class AlertService extends Service {
    static final String STATUS="desklink_connection", ALERTS="desklink_alerts", WINDOWS="desklink_windows", AI="desklink_ai";
    private long lastDiscovery=0;private int failures=0;private boolean bundled=true;
    private ScheduledExecutorService executor;
    private NotificationManager manager;
    private Boolean online=null;private volatile boolean destroyed=false;
    static volatile boolean running=false;
    @Override public void onCreate(){super.onCreate();running=true;manager=getSystemService(NotificationManager.class);
        manager.createNotificationChannel(new NotificationChannel(STATUS,"Laptop connection",NotificationManager.IMPORTANCE_LOW));
        manager.createNotificationChannel(new NotificationChannel(ALERTS,"Laptop alerts",NotificationManager.IMPORTANCE_DEFAULT));
        manager.createNotificationChannel(new NotificationChannel(AI,"AI task and response alerts",NotificationManager.IMPORTANCE_DEFAULT));
        NotificationChannel windows=new NotificationChannel(WINDOWS,"Windows notification mirror",NotificationManager.IMPORTANCE_LOW);windows.setLockscreenVisibility(Notification.VISIBILITY_PRIVATE);manager.createNotificationChannel(windows);
        for(android.service.notification.StatusBarNotification n:manager.getActiveNotifications())if(ALERTS.equals(n.getNotification().getChannelId())&&"Shortcut sent".contentEquals(String.valueOf(n.getNotification().extras.getCharSequence(Notification.EXTRA_TITLE))))manager.cancel(n.getTag(),n.getId());
    }
    private PendingIntent openApp(){return openApp("DeskLink");}
    private PendingIntent openApp(String source){return PendingIntent.getActivity(this,source.equals("Windows")?1:source.equals("AI")?2:0,new Intent(this,MainActivity.class).putExtra("inbox",true).putExtra("source",source).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP|Intent.FLAG_ACTIVITY_SINGLE_TOP),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);}
    private Notification status(String message){return new Notification.Builder(this,STATUS).setSmallIcon(R.drawable.ic_notification).setContentTitle("DeskLink").setContentText(message).setContentIntent(openApp()).setOngoing(true).setOnlyAlertOnce(true).build();}
    @Override public int onStartCommand(Intent intent,int flags,int id){
        if(executor==null){startForeground(100,status("Connecting to laptop…"));executor=Executors.newSingleThreadScheduledExecutor();executor.execute(this::poll);}return START_NOT_STICKY;
    }
    private boolean permitted(){return Build.VERSION.SDK_INT<33||checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)==PackageManager.PERMISSION_GRANTED;}
    private boolean current(Connection c){return !destroyed&&running&&Connection.prefs(this).getBoolean("alerts",false)&&Connection.samePair(c,Connection.load(this));}
    private void poll(){
        try{
            Connection c=Connection.load(this);if(c==null){stopSelf();return;}
            SharedPreferences prefs=Connection.prefs(this);long last=prefs.getLong("lastEvent",-1),max=last;
            boolean wantWindows=prefs.getBoolean("mirrorWindows",false);
            JSONObject response=null,snapshot=null;
            if(bundled)try{response=c.get("/api/alerts?after="+last+"&windows="+(wantWindows?1:0));}catch(Connection.HttpError e){if(e.status!=404)throw e;bundled=false;}
            if(response==null)response=c.get("/api/events");
            JSONArray a=response.getJSONArray("events");
            if(wantWindows){snapshot=response.optJSONObject("windows");if(snapshot==null)try{snapshot=c.get("/api/windows-notifications");}catch(Exception ignored){}}
            // Serialize with forget/re-pair so late responses cannot repopulate the notification shade.
            synchronized(Connection.class){
                if(!current(c))return;
                for(int i=a.length()-1;i>=0;i--){JSONObject e=a.optJSONObject(i);if(e==null)continue;long eid=e.optLong("id");max=Math.max(max,eid);
                    if(last>=0&&eid>last&&permitted()&&!("Shortcuts".equals(e.optString("source"))&&"Shortcut sent".equals(e.optString("title")))){
                        String source=e.optString("source");boolean ai=source.equalsIgnoreCase("Hermes")||source.equalsIgnoreCase("ChatGPT")||source.equalsIgnoreCase("Codex");Notification n=new Notification.Builder(this,ai?AI:ALERTS).setSmallIcon(R.drawable.ic_notification).setContentTitle(e.optString("title")).setSubText(source).setContentText(e.optString("message")).setStyle(new Notification.BigTextStyle().bigText(e.optString("message"))).setVisibility(Notification.VISIBILITY_PRIVATE).setContentIntent(openApp(ai?"AI":"DeskLink")).setAutoCancel(true).setGroup(ai?"desklink.ai":"desklink.alerts").build();
                        manager.notify("alert:"+eid,201,n);
                    }
                }
                if(last>=0&&max>last&&permitted()){summary("desklink.alerts",ALERTS,202,"Laptop alerts");summary("desklink.ai",AI,204,"AI task alerts");}
                prefs.edit().putLong("lastEvent",Math.max(0,max)).apply();
                if(!prefs.getBoolean("mirrorWindows",false))clearWindows(this);else if(snapshot!=null)mirror(snapshot);
                if(online==null||!online){online=true;manager.notify(100,status("Connected · receiving alerts"));}
            }
            failures=0;
        }catch(Exception e){
            failures=Math.min(6,failures+1);
            if(!destroyed&&running&&(online==null||online)){online=false;manager.notify(100,status("Laptop unavailable · reconnecting"));clearWindows(this);}
            long now=SystemClock.elapsedRealtime();if(now-lastDiscovery>20000){lastDiscovery=now;try{Connection old=Connection.load(this);if(old!=null&&current(old)){Connection next=Discovery.reconnect(old);if(next!=null&&current(old))Connection.replace(this,old,next);}}catch(Exception ignored){}}
        }finally{
            if(!destroyed&&running&&executor!=null&&!executor.isShutdown())try{executor.schedule(this::poll,failures==0?5:Math.min(30,5+5L*failures),TimeUnit.SECONDS);}catch(java.util.concurrent.RejectedExecutionException ignored){}
        }
    }
    private void summary(String group,String channel,int id,String title){
        // Only create a summary when this group still contains posted children.
        int count=0;for(android.service.notification.StatusBarNotification n:manager.getActiveNotifications())if(group.equals(n.getNotification().getGroup())&&n.getId()!=id)count++;
        if(count==0){manager.cancel(id);return;}
        for(android.service.notification.StatusBarNotification n:manager.getActiveNotifications())if(n.getId()==id&&String.valueOf(n.getNotification().extras.getCharSequence(Notification.EXTRA_TEXT)).equals(count+" notifications"))return;
        manager.notify(id,new Notification.Builder(this,channel).setSmallIcon(R.drawable.ic_notification).setContentTitle(title).setContentText(count+" notifications").setVisibility(Notification.VISIBILITY_PRIVATE).setGroup(group).setGroupSummary(true).setOnlyAlertOnce(true).setContentIntent(openApp(channel.equals(WINDOWS)?"Windows":channel.equals(AI)?"AI":"DeskLink")).build());
    }
    private void mirror(JSONObject snapshot)throws Exception{
        SharedPreferences prefs=Connection.prefs(this);Set<String> known=new HashSet<>(prefs.getStringSet("windowsIds",Collections.emptySet()));
        String state=snapshot.optString("state");Set<String> now=new HashSet<>();JSONArray a=snapshot.optJSONArray("items");boolean baseline=prefs.getBoolean("windowsBaseline",false);
        if(state.equals("allowed")&&a!=null)for(int i=0;i<a.length();i++){JSONObject item=a.optJSONObject(i);if(item==null)continue;String id=item.optString("id");if(id.isEmpty())continue;now.add(id);
            if(baseline&&!known.contains(id)&&permitted()){Notification n=new Notification.Builder(this,WINDOWS).setSmallIcon(R.drawable.ic_notification).setContentTitle(item.optString("app")+" · "+item.optString("title")).setContentText(item.optString("body")).setStyle(new Notification.BigTextStyle().bigText(item.optString("body"))).setVisibility(Notification.VISIBILITY_PRIVATE).setGroup("desklink.windows").setContentIntent(openApp("Windows")).setAutoCancel(true).build();manager.notify("windows:"+id,200,n);}
        }
        for(String id:known)if(!now.contains(id))manager.cancel("windows:"+id,200);
        prefs.edit().putStringSet("windowsIds",now).putBoolean("windowsBaseline",state.equals("allowed")).apply();
        if(permitted())summary("desklink.windows",WINDOWS,203,"Windows notifications");
    }
    static void clearWindows(Context ctx){
        NotificationManager manager=ctx.getSystemService(NotificationManager.class);
        if(manager!=null){for(android.service.notification.StatusBarNotification n:manager.getActiveNotifications())if(n.getTag()!=null&&n.getTag().startsWith("windows:"))manager.cancel(n.getTag(),n.getId());manager.cancel(203);}
        Connection.prefs(ctx).edit().remove("windowsIds").remove("windowsBaseline").apply();
    }
    static void clearAlerts(Context ctx){NotificationManager m=ctx.getSystemService(NotificationManager.class);if(m!=null){for(android.service.notification.StatusBarNotification n:m.getActiveNotifications())if(ALERTS.equals(n.getNotification().getChannelId())||AI.equals(n.getNotification().getChannelId())||n.getTag()!=null&&n.getTag().startsWith("alert:"))m.cancel(n.getTag(),n.getId());m.cancel(202);m.cancel(204);}}
    static void clearCopied(Context ctx){
        clearWindows(ctx);NotificationManager m=ctx.getSystemService(NotificationManager.class);
        if(m!=null)for(android.service.notification.StatusBarNotification n:m.getActiveNotifications())if(n.getId()!=100)m.cancel(n.getTag(),n.getId());
    }
    @Override public void onDestroy(){destroyed=true;running=false;if(executor!=null)executor.shutdownNow();super.onDestroy();}
    @Override public IBinder onBind(Intent intent){return null;}
}
