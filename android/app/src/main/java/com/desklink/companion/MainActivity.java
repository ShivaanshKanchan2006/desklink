package com.desklink.companion;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.widget.*;
import org.json.JSONArray;
import org.json.JSONObject;
import java.text.DateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private int BG=DeskTheme.INK, CARD=DeskTheme.SURFACE, PANEL=DeskTheme.ELEVATED, BORDER=DeskTheme.OUTLINE; private static final int TEXT=DeskTheme.TEXT, MUTED=DeskTheme.MUTED, MINT=DeskTheme.MINT, BLUE=DeskTheme.BLUE, VIOLET=DeskTheme.VIOLET, ORANGE=DeskTheme.ORANGE, RED=DeskTheme.RED;
    private final Handler handler=new Handler(Looper.getMainLooper());
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private final ExecutorService actionsWorker=Executors.newSingleThreadExecutor();private final Set<String> inFlight=new LinkedHashSet<>();
    private Connection connection; private JSONObject status;private JSONArray events=new JSONArray();private JSONObject windowsInbox=new JSONObject();private ControlPanel controlPanel;private String inboxSource="DeskLink",lastWindows="",lastForeground="";private volatile long lastDiscovery=0;private int misses=0,inboxLimit=35,windowsLimit=35;private boolean overview=true;
    private LinearLayout root,header,content,nav,metricBlock,activityBlock;private boolean landscape;private String inboxQuery="";private long readThrough;private long selectedAlert=-1;private TextView inboxNavLabel;private ScrollView scroll;private TextView connectionLabel,hostTitle,connectionProtocol;private View connectionDot,refreshButton;private boolean manualQueued=false,manualInFlight=false;private int manualResult=0;
    private String lastSettingsState;private String page="Home",error="",lastActions="",lastEvents="",filter="All";
    private boolean active=false,busy=false,online=false,pairing=false,editorOpen=false;
    private LinearLayout boundMetrics;private String metricSchema="";private final List<Runnable> metricUpdates=new ArrayList<>();private long metricTime=0;private final List<Double> cpuHistory=new ArrayList<>(),ramHistory=new ArrayList<>();private final java.util.Map<String,List<Double>> gpuHistory=new java.util.HashMap<>();private JSONArray historyPoints=new JSONArray(),processes=new JSONArray();private long extraAt=0;private int historyMinutes=0;private final Set<String> expandedSystem=new LinkedHashSet<>();private boolean asusBusy=false,asusError=false,asusExpandedInitialized=false;private long asusRevision=0;private String asusMessage="",asusPending="",shortcutQuery="";
    private final Runnable poll=new Runnable(){public void run(){if(active){refresh();handler.postDelayed(this,online?(page.equals("Home")||page.equals("System")?monitorInterval():5000):Math.min(15000,3000L+misses*2000L));}}};
    @Override public void onCreate(Bundle b){super.onCreate(b);connection=Connection.load(this);applyOrientation();readThrough=Connection.prefs(this).getLong("readThrough",0);if(getIntent().getBooleanExtra("inbox",false)){page="Inbox";if("Windows".equals(getIntent().getStringExtra("source")))inboxSource="Windows";else if("AI".equals(getIntent().getStringExtra("source")))inboxSource="AI";}setAwake();build();}
    private void applyOrientation(){String value=Connection.prefs(this).getString("orientation","Automatic");int mode=value.equals("Landscape")?android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE:value.equals("Portrait")?android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT:android.content.pm.ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED;if(getRequestedOrientation()!=mode)setRequestedOrientation(mode);}
    private long monitorInterval(){String mode=Connection.prefs(this).getString("monitoring","Balanced");return mode.equals("Eco")?6000:mode.equals("Live")?1500:2500;}
    private void setAwake(){if(Connection.prefs(this).getBoolean("keepAwake",true))getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);}
    @Override protected void onResume(){super.onResume();active=true;if(controlPanel!=null&&page.equals("Control"))controlPanel.activate();handler.removeCallbacks(poll);handler.post(poll);if(connection!=null&&Connection.prefs(this).getBoolean("alerts",false)&&!AlertService.running&&(Build.VERSION.SDK_INT<33||checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)==PackageManager.PERMISSION_GRANTED)){try{startForegroundService(new Intent(this,AlertService.class));}catch(Exception ignored){}}}
    @Override protected void onPause(){active=false;handler.removeCallbacks(poll);if(controlPanel!=null)controlPanel.pause();super.onPause();}
    @Override protected void onDestroy(){handler.removeCallbacksAndMessages(null);worker.shutdownNow();actionsWorker.shutdownNow();if(controlPanel!=null)controlPanel.close();super.onDestroy();}
    @Override public void onConfigurationChanged(Configuration c){super.onConfigurationChanged(c);if(controlPanel!=null)controlPanel.relayout();build();}
    @Override protected void onNewIntent(Intent intent){super.onNewIntent(intent);setIntent(intent);if(intent.getBooleanExtra("inbox",false)&&connection!=null){inboxSource=intent.getStringExtra("source")==null?"DeskLink":intent.getStringExtra("source");filter="All";inboxQuery="";selectedAlert=-1;showPage("Inbox");}}
    private int dp(float value){return Math.round(value*getResources().getDisplayMetrics().density);}
    private GradientDrawable bg(int color,int radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;}
    private GradientDrawable outlined(int color,int radius){GradientDrawable d=bg(color,radius);d.setStroke(dp(1),BORDER);return d;}
    private RippleDrawable ripple(int color,int radius){return new RippleDrawable(ColorStateList.valueOf(0x334adfb5),bg(color,radius),bg(Color.WHITE,radius));}
    private RippleDrawable cardRipple(int color,int radius){return new RippleDrawable(ColorStateList.valueOf(0x224adfb5),outlined(color,radius),bg(Color.WHITE,radius));}
    private LinearLayout glyph(String name,int color,int size,int boxSize){LinearLayout l=col();l.setGravity(Gravity.CENTER);l.setBackground(bg(PANEL,boxSize>=40?12:9));icon(l,name,color,size);l.setLayoutParams(new LinearLayout.LayoutParams(dp(boxSize),dp(boxSize)));return l;}
    private TextView quiet(String label,Runnable action){TextView t=button(label,BG,MINT,action);t.setTextSize(12);t.setPadding(dp(6),0,dp(6),0);return t;}
    private void updateText(TextView t,String value){if(t!=null&&!value.contentEquals(t.getText()))t.setText(value);}
    private LinearLayout col(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    private LinearLayout row(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    private TextView text(String v,float size,int color,boolean bold){TextView t=new TextView(this);t.setText(v);t.setTextSize(size);t.setTextColor(color);if(bold)t.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));t.setIncludeFontPadding(false);return t;}
    private void pad(View v,int i){v.setPadding(dp(i),dp(i),dp(i),dp(i));}
    private void space(LinearLayout l,int h){View s=new View(this);l.addView(s,new LinearLayout.LayoutParams(1,dp(h)));}
    private void add(LinearLayout l,View v){l.addView(v,new LinearLayout.LayoutParams(-1,-2));}
    private void weighted(LinearLayout l,View v,int gap){LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,-2,1);p.setMargins(0,0,dp(gap),0);l.addView(v,p);}
    private void icon(LinearLayout l,String i,int color,int size){l.addView(new LineIcon(this,i,color),new LinearLayout.LayoutParams(dp(size),dp(size)));}
    private TextView button(String label,int color,int textColor,Runnable action){TextView t=text(label,14,textColor,true);t.setGravity(Gravity.CENTER);t.setMinHeight(dp(48));pad(t,8);t.setBackground(ripple(color,12));t.setFocusable(true);t.setOnClickListener(v->action.run());return t;}
    private LinearLayout card(){LinearLayout l=col();pad(l,12);l.setBackground(outlined(CARD,16));return l;}
    private void section(LinearLayout l,String title,String sub){add(l,text(title,16,TEXT,true));if(!sub.isEmpty()){space(l,4);add(l,text(sub,12,MUTED,false));}space(l,8);}
    private void heading(LinearLayout l,String title,String right,Runnable action){
        LinearLayout r=row();r.setMinimumHeight(dp(48));weighted(r,text(title,15,TEXT,true),4);
        if(!right.isEmpty()){LinearLayout link=row();link.setMinimumHeight(dp(48));link.setPadding(dp(6),0,dp(3),0);link.setBackground(ripple(BG,9));link.addView(text(right,12,MINT,true));icon(link,"chevron",MINT,14);link.setFocusable(true);link.setContentDescription(right);link.setOnClickListener(v->action.run());r.addView(link);}
        add(l,r);
    }
    private void build(){
        DeskTheme theme=new DeskTheme(Connection.prefs(this).getBoolean("amoled",false));BG=theme.bg;CARD=theme.card;PANEL=theme.panel;BORDER=theme.border;getWindow().setStatusBarColor(BG);getWindow().setNavigationBarColor(BG);
        landscape=getResources().getConfiguration().orientation==Configuration.ORIENTATION_LANDSCAPE;
        root=landscape?row():col();root.setBackgroundColor(BG);setContentView(root);
        root.setOnApplyWindowInsetsListener((v,insets)->{if(Build.VERSION.SDK_INT>=30){android.graphics.Insets i=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());root.setPadding(i.left,i.top,i.right,i.bottom);}return insets;});root.requestApplyInsets();
        LinearLayout pane=landscape?col():root;nav=landscape?col():row();nav.setBackgroundColor(landscape?CARD:BG);
        if(landscape){nav.setPadding(dp(4),dp(4),dp(4),dp(4));root.addView(nav,new LinearLayout.LayoutParams(dp(72),-1));root.addView(pane,new LinearLayout.LayoutParams(0,-1,1));}
        header=col();header.setPadding(dp(landscape?10:16),dp(3),dp(landscape?10:16),dp(3));add(pane,header);
        scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.setClipToPadding(false);scroll.setVerticalScrollBarEnabled(false);pane.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));content=col();content.setPadding(dp(landscape?10:16),dp(2),dp(landscape?10:16),dp(landscape?8:16));scroll.addView(content);
        if(!landscape){View divider=new View(this);divider.setBackgroundColor(BORDER);root.addView(divider,new LinearLayout.LayoutParams(-1,dp(1)));nav.setPadding(dp(7),dp(7),dp(7),dp(8));add(root,nav);}
        renderNav();render(false);
    }
    private void renderNav(){nav.removeAllViews();inboxNavLabel=null;nav.setVisibility(connection==null?View.GONE:View.VISIBLE);String[] pages={"Home","System","Shortcuts","Control","Inbox"};String[] glyph={"home","system","shortcuts","control","inbox"};for(int i=0;i<pages.length;i++){String p=pages[i];boolean selected=page.equals(p);LinearLayout b=col();b.setGravity(Gravity.CENTER);b.setMinimumHeight(dp(landscape?44:54));b.setPadding(0,dp(4),0,dp(4));b.setBackground(selected?ripple(DeskTheme.SELECTED,12):ripple(landscape?CARD:BG,10));icon(b,glyph[i],selected?MINT:MUTED,20);space(b,3);TextView label=text(p,10,selected?MINT:MUTED,true);label.setGravity(Gravity.CENTER);add(b,label);if(p.equals("Inbox"))inboxNavLabel=label;b.setContentDescription(p);b.setSelected(selected);b.setFocusable(true);b.setOnClickListener(v->showPage(p));if(landscape){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,0,1);lp.bottomMargin=dp(3);nav.addView(b,lp);}else weighted(nav,b,i==pages.length-1?0:4);}updateInboxBadge();}
    private void showPage(String p){if(!page.equals(p)&&p.equals("Shortcuts"))shortcutQuery="";if(!page.equals(p)){handler.removeCallbacks(poll);if(active)handler.postDelayed(poll,250);}if(controlPanel!=null&&!p.equals("Control"))controlPanel.pause();if(p.equals("System"))extraAt=0;if(page.equals("System")&&!p.equals("System")&&historyMinutes!=0){historyMinutes=0;historyPoints=new JSONArray();applyHistory();metricTime=0;}page=p;renderNav();render(false);scroll.scrollTo(0,0);refresh();}
    private boolean hasV2(){return status!=null&&!status.optString("version").startsWith("0.1.");}
    private boolean hasV3(){return status!=null&&status.optJSONObject("features")!=null;}
    private boolean feature(String key){JSONObject f=status==null?null:status.optJSONObject("features");return f!=null&&f.optBoolean(key);}
    private void requestRefresh(){
        if(connection==null||pairing||manualInFlight||manualQueued)return;
        manualQueued=true;manualResult=0;updateRefreshButton();refresh();
    }
    private void updateRefreshButton(){
        if(refreshButton==null)return;
        boolean pending=manualQueued||manualInFlight;
        refreshButton.setEnabled(!pending&&connection!=null);
        refreshButton.setAlpha(pending?.55f:1f);
        refreshButton.setContentDescription(pending?"Refreshing laptop":manualResult==1?"Refresh laptop · Updated":manualResult==2?"Refresh laptop · Latest available readings":"Refresh laptop");
        int state=pending?3:manualResult;
        if(!Integer.valueOf(state).equals(refreshButton.getTag())){
            refreshButton.setTag(state);
            refreshButton.setBackground(ripple(state==1?DeskTheme.SELECTED:state==2?CARD:BG,12));
            if(refreshButton instanceof LinearLayout&&((LinearLayout)refreshButton).getChildAt(0) instanceof LineIcon){
                LineIcon icon=(LineIcon)((LinearLayout)refreshButton).getChildAt(0);
                icon.setImageResource(state==1?R.drawable.dl_check:state==2?R.drawable.dl_warning:R.drawable.dl_refresh);
                icon.setColorFilter(state==1?MINT:state==2?ORANGE:TEXT);
            }
        }
    }
    private void refresh(){
        if(connection==null||busy||pairing||!active)return;
        final boolean manual=manualQueued;manualQueued=false;manualInFlight=manual;updateRefreshButton();
        Connection stored=Connection.load(this);
        if(Connection.samePair(connection,stored)&&!connection.address.equals(stored.address))connection=stored;
        busy=true;Connection client=connection;long priorAsusRevision=asusRevision;boolean wantMetrics=manual||page.equals("System")||page.equals("Home")&&layoutOrder().contains("system");
        boolean wantEvents=page.equals("Inbox")||page.equals("Home");
        boolean wantWindows=page.equals("Inbox")&&inboxSource.equals("Windows");
        boolean useOverview=overview;boolean fetchExtra=page.equals("System")&&(manual||android.os.SystemClock.elapsedRealtime()-extraAt>12000||extraAt==0);int range=historyMinutes;boolean fetchProcesses=expandedSystem.contains("processes");if(fetchExtra)extraAt=android.os.SystemClock.elapsedRealtime();
        worker.execute(()->{
            JSONObject s=null,w=null;JSONArray e=null,h=null,proc=null;String msg="";Connection used=client;boolean supports=useOverview;
            try{
                try{if(supports)s=used.get("/api/overview?metrics="+(wantMetrics?1:0)+"&events="+(wantEvents?1:0)+"&windows="+(wantWindows?1:0)+(manual?"&fresh=1":""));}
                catch(Connection.HttpError ex){if(ex.status!=404)throw ex;supports=false;}
                if(s==null)s=used.get("/api/status");
            }catch(Exception ex){msg=Connection.error(ex);long now=android.os.SystemClock.elapsedRealtime();
                if(now-lastDiscovery>15000){lastDiscovery=now;try{Connection candidate=Discovery.reconnect(client);if(candidate!=null){s=candidate.get("/api/status");used=candidate;}}catch(Exception ignored){}}
            }
            if(s!=null){
                e=s.optJSONArray("events");w=s.optJSONObject("windows");
                if(fetchExtra){if(range>0)try{h=used.get("/api/history?minutes="+range).optJSONArray("points");}catch(Exception ignored){}JSONObject f=s.optJSONObject("features");if(fetchProcesses&&f!=null&&f.optBoolean("processes"))try{proc=used.get("/api/processes").optJSONArray("processes");}catch(Exception ignored){}}
                if(wantEvents&&e==null)try{e=used.get("/api/events").getJSONArray("events");}catch(Exception ignored){}
                if(wantWindows&&w==null&&s.optJSONObject("features")!=null)try{w=used.get("/api/windows-notifications");}catch(Exception ignored){}
            }
            JSONObject ss=s,ww=w;JSONArray ee=e,hh=h,pp=proc;String mm=msg;Connection verified=used;boolean use=supports;
            handler.post(()->{busy=false;manualInFlight=false;if(connection!=client||isDestroyed()){manualQueued=false;manualResult=0;updateRefreshButton();return;}boolean oldOnline=online;
                if(manual){JSONObject refreshStatus=ss==null?null:ss.optJSONObject("refresh");manualResult=ss!=null&&refreshStatus!=null&&refreshStatus.optBoolean("hardware_updated")?1:2;handler.postDelayed(()->{manualResult=0;updateRefreshButton();},2500);}
                if(manualQueued)handler.post(this::refresh);updateRefreshButton();
                if(ss!=null){
                    if(verified!=client){try{if(Connection.replace(this,client,verified))connection=verified;}catch(Exception ignored){}}
                    overview=use;JSONObject previous=metrics();if(!ss.has("metrics"))try{ss.put("metrics",previous);}catch(Exception ignored){}
                    if(priorAsusRevision!=asusRevision){JSONObject next=ss.optJSONObject("metrics");if(next!=null)try{for(String k:new String[]{"asus","gpus","gpu"})if(previous.has(k))next.put(k,previous.opt(k));}catch(Exception ignored){}}
                    status=ss;if(ee!=null)events=ee;if(ww!=null)windowsInbox=ww;else if(!feature("notifications"))windowsInbox=new JSONObject();
                    online=true;misses=0;error="";if(wantMetrics&&(!page.equals("System")||historyPoints.length()==0))sampleHistory();if(!feature("processes"))processes=new JSONArray();if(fetchExtra&&range==historyMinutes){if(hh!=null){historyPoints=hh;applyHistory();}processes=pp==null?new JSONArray():pp;}
                }else{online=false;misses=Math.min(6,misses+1);error=mm;windowsInbox=new JSONObject();}
                String a=actions().toString(),ev=events.toString(),win=windowsInbox.optString("state")+String.valueOf(windowsInbox.optJSONArray("items")),fg=status==null?"":status.optString("foreground");
                boolean aChanged=!a.equals(lastActions),eChanged=!ev.equals(lastEvents),wChanged=!win.equals(lastWindows),fgChanged=!fg.equals(lastForeground);
                lastActions=a;lastEvents=ev;lastWindows=win;lastForeground=fg;updateHeader();if(eChanged)updateInboxBadge();
                if(editorOpen)return;if(page.equals("Settings")){if(oldOnline!=online||lastSettingsState==null||!lastSettingsState.equals(ss==null?"":ss.optString("version")+ss.optString("name")+ss.optString("features"))) {lastSettingsState=ss==null?"":ss.optString("version")+ss.optString("name")+ss.optString("features");render(true);}return;}
                if(oldOnline!=online){render(true);return;}
                if(page.equals("Control")){if(controlPanel==null&&hasV3())render(true);else if(manual&&online&&controlPanel!=null)controlPanel.refreshVisible();return;}
                if(aChanged&&(page.equals("Home")||page.equals("Shortcuts"))||fgChanged&&page.equals("Home")){render(true);return;}
                if((page.equals("Home")||page.equals("System"))&&metricBlock!=null&&wantMetrics)renderMetrics(metricBlock,page.equals("System"));
                if(page.equals("Home")&&activityBlock!=null&&eChanged){activityBlock.removeAllViews();if(landscape)recentAlert(activityBlock);else showEvents(activityBlock,3);}
                if(page.equals("Inbox")&&(eChanged||wChanged))render(true);
            });
        });
    }
    private void sampleHistory(){long t=metrics().optLong("sample_time",0);if(t==0||t==metricTime)return;metricTime=t;addHistory(cpuHistory,metric("cpu").optDouble("usage"));addHistory(ramHistory,metric("memory").optDouble("usage"));for(int i=0;i<gpus().length();i++){JSONObject g=gpuAt(i);List<Double> series=gpuHistory.computeIfAbsent(g.optString("id"),k->new ArrayList<>());if(!Double.isFinite(num(g,"usage"))){if(historyMinutes==0)series.clear();}else addHistory(series,g.optDouble("usage"));}}
    private void addHistory(List<Double> history,double val){if(!Double.isFinite(val))return;history.add(val);if(history.size()>(historyMinutes==0?60:360))history.remove(0);}
    private void applyHistory(){cpuHistory.clear();ramHistory.clear();for(List<Double> l:gpuHistory.values())l.clear();for(int i=0;i<historyPoints.length();i++){JSONObject p=historyPoints.optJSONObject(i);if(p==null)continue;addHistory(cpuHistory,p.optDouble("cpu"));addHistory(ramHistory,p.optDouble("ram"));JSONObject gs=p.optJSONObject("gpus");if(gs!=null)for(java.util.Iterator<String> it=gs.keys();it.hasNext();){String key=it.next();addHistory(gpuHistory.computeIfAbsent(key,k->new ArrayList<>()),gs.optDouble(key));}}}
    private String laptopName(){String model=metric("device").optString("model","").trim();if(model.toUpperCase(Locale.ROOT).contains("FX507")||model.toUpperCase(Locale.ROOT).contains("TUF GAMING F15"))return "ASUS TUF Gaming F15";return model.isEmpty()?(status==null?"Laptop":status.optString("name","Laptop")):model;}
    private View iconButton(String type,String label,int color,Runnable action){LinearLayout v=col();v.setGravity(Gravity.CENTER);v.setBackground(ripple(PANEL,9));icon(v,type,color,20);v.setContentDescription(label);v.setFocusable(true);v.setOnClickListener(w->action.run());v.setLayoutParams(new LinearLayout.LayoutParams(dp(48),dp(48)));return v;}
    private void renderHeader(){
        header.removeAllViews();refreshButton=null;hostTitle=null;connectionLabel=null;connectionProtocol=null;connectionDot=null;
        LinearLayout top=row(),title=col();top.setMinimumHeight(dp(48));
        if(page.equals("Settings")&&connection!=null){top.addView(iconButton("back","Back to Home",TEXT,()->showPage("Home")));title.setPadding(dp(8),0,0,0);}
        if(page.equals("Home")){
            LinearLayout brand=row();connectionDot=new View(this);brand.addView(connectionDot,new LinearLayout.LayoutParams(dp(9),dp(9)));
            TextView name=text("DeskLink",landscape?19:22,TEXT,true);name.setPadding(dp(8),0,0,0);weighted(brand,name,0);add(title,brand);if(landscape){connectionLabel=text("",11,MUTED,false);add(title,connectionLabel);}
        }else{
            add(title,text(page,landscape?19:22,TEXT,true));
            if(connection!=null&&!page.equals("Settings")){space(title,3);connectionLabel=text("",12,MUTED,false);add(title,connectionLabel);}
        }
        weighted(top,title,2);
        if(page.equals("Home")&&connection!=null)top.addView(quiet("Customize",this::layoutEditor));
        if(page.equals("Shortcuts")&&hasV2()&&online)top.addView(quiet("+ New",()->editor(null)));
        else if(page.equals("Inbox")&&inboxSource.equals("DeskLink")&&hasV2()&&online)top.addView(quiet("Clear",this::clearInbox));
        if(connection!=null){refreshButton=iconButton("refresh","Refresh laptop",TEXT,this::requestRefresh);top.addView(refreshButton);updateRefreshButton();}
        if(!page.equals("Settings")){View settings=iconButton("settings","Settings",TEXT,()->showPage("Settings"));settings.setBackground(ripple(BG,12));top.addView(settings);}
        add(header,top);updateHeader();
    }
    private void homeDevice(){
        LinearLayout device=row();pad(device,12);device.setMinimumHeight(dp(68));device.setBackground(cardRipple(CARD,16));
        device.addView(glyph("laptop",MINT,22,44));
        LinearLayout info=col();info.setPadding(dp(12),0,dp(4),0);
        hostTitle=text("",15,TEXT,true);hostTitle.setMaxLines(2);add(info,hostTitle);space(info,3);
        LinearLayout state=row();state.setGravity(Gravity.START|Gravity.CENTER_VERTICAL);
        connectionProtocol=text("",11,MUTED,false);state.addView(connectionProtocol);
        connectionLabel=text("",12,MINT,false);state.addView(connectionLabel);add(info,state);weighted(device,info,0);
        icon(device,"chevron",MUTED,18);device.setFocusable(true);device.setOnClickListener(v->showPage("Settings"));
        add(content,device);space(content,4);updateHeader();
    }
    private void updateHeader(){
        if(connectionDot!=null){int color=online?MINT:MUTED;if(!Integer.valueOf(color).equals(connectionDot.getTag())){connectionDot.setBackground(bg(color,8));connectionDot.setTag(color);}}
        updateText(hostTitle,laptopName());
        if(connectionLabel==null)return;
        if(hostTitle!=null){updateText(connectionProtocol,online?"Verified TLS · ":"");updateText(connectionLabel,online?"Connected":"Reconnecting…");}
        else updateText(connectionLabel,laptopName()+" · "+(online?"Connected":"Reconnecting…"));
        connectionLabel.setTextColor(online?MINT:MUTED);
    }
    @Override public void onBackPressed(){if(connection!=null&&!page.equals("Home"))showPage("Home");else super.onBackPressed();}
    private void render(boolean preserve){int previous=preserve?scroll.getScrollY():0;content.removeAllViews();metricBlock=null;activityBlock=null;boundMetrics=null;metricUpdates.clear();renderHeader();if(connection==null){if(page.equals("Settings"))pairForm();else emptyPair();return;}
        if(!online&&!page.equals("Settings")){LinearLayout c=card();add(c,text("Laptop unavailable",14,ORANGE,true));space(c,5);add(c,text(error.isEmpty()?"Attempting to reconnect…":error,12,MUTED,false));space(c,8);add(c,button("Change address",PANEL,TEXT,()->changeAddress()));add(content,c);space(content,12);}
        switch(page){case "System":system();break;case "Shortcuts":shortcuts();break;case "Inbox":inbox();break;case "Control":control();break;case "Settings":settings();break;default:home();}
        scroll.post(()->scroll.scrollTo(0,previous));
    }
    private void emptyPair(){space(content,24);LinearLayout c=card();add(c,text("Your laptop, at a glance.",25,TEXT,true));space(c,10);add(c,text("Connect DeskLink on Windows to see live system metrics, use shortcuts and receive alerts.",15,MUTED,false));space(c,18);add(c,button("Connect laptop",MINT,BG,()->showPage("Settings")));add(content,c);}
    private EditText field(String hint,String initial,int inputType){EditText e=new EditText(this);e.setSingleLine();e.setTextSize(14);e.setTextColor(TEXT);e.setHintTextColor(MUTED);e.setHint(hint);e.setText(initial);e.setInputType(inputType);e.setSelectAllOnFocus(false);e.setPadding(dp(13),dp(12),dp(13),dp(12));e.setBackground(outlined(BG,10));return e;}
    private void labeledField(LinearLayout l,String label,View field){add(l,text(label,12,MUTED,true));space(l,6);add(l,field);space(l,13);}
    private void pairForm(){section(content,"Connect your laptop","Use the values displayed by the Windows host.");LinearLayout c=card();EditText ip=field("192.168.1.10:8765","",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI),token=field("Pairing key","",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD),pin=field("64-character fingerprint","",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        add(c,button("Find laptop on network",PANEL,MINT,()->discover(ip,pin)));space(c,8);add(c,button("Paste scanned pairing QR",PANEL,TEXT,()->{try{android.content.ClipboardManager cm=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);android.content.ClipData clip=cm.getPrimaryClip();if(clip==null||clip.getItemCount()==0)throw new IllegalArgumentException("Clipboard is empty");CharSequence raw=clip.getItemAt(0).getText();android.net.Uri uri=android.net.Uri.parse(raw==null?"":raw.toString().trim());if(!"desklink".equals(uri.getScheme())||!"pair".equals(uri.getHost()))throw new IllegalArgumentException("Not a DeskLink pairing QR");String address=uri.getQueryParameter("address"),fingerprint=uri.getQueryParameter("pin");if(address==null||fingerprint==null||!fingerprint.matches("[a-fA-F0-9]{64}")||address.length()>100)throw new IllegalArgumentException("Invalid pairing QR");ip.setText(address);pin.setText(fingerprint);new AlertDialog.Builder(this).setMessage("Compare the fingerprint with the laptop pairing information and enter the pairing key manually.").setPositiveButton("OK",null).show();}catch(Exception e){new AlertDialog.Builder(this).setMessage(Connection.error(e)).setPositiveButton("OK",null).show();}}));space(c,12);labeledField(c,"Laptop address",ip);labeledField(c,"Pairing key",token);labeledField(c,"Certificate fingerprint",pin);TextView progress=text("Verify the fingerprint directly on your laptop.",12,MUTED,false);add(c,progress);space(c,12);
        add(c,button("Verify & connect",MINT,BG,()->{if(pairing)return;Connection next;try{next=new Connection(ip.getText().toString(),token.getText().toString(),pin.getText().toString());}catch(Exception e){progress.setText(Connection.error(e));return;}connect(next,progress,true);}));add(content,c);space(content,12);add(content,text("Use the same Wi-Fi, hotspot or a compatible USB tethered network.",13,MUTED,false));}
    private void discover(EditText address,EditText pin){worker.execute(()->{try{List<Discovery.Host> devices=Discovery.find();handler.post(()->{if(isDestroyed())return;if(devices.isEmpty()){new AlertDialog.Builder(this).setMessage("No laptop detected. Check Wi-Fi, host, UDP 8766 firewall rule. Manual pairing still works.").setPositiveButton("OK",null).show();return;}String[] labels=new String[devices.size()];for(int i=0;i<labels.length;i++)labels[i]=devices.get(i).toString();new AlertDialog.Builder(this).setTitle("Available laptops").setItems(labels,(d,i)->{Discovery.Host h=devices.get(i);address.setText(h.address);pin.setText("");new AlertDialog.Builder(this).setTitle("Verify fingerprint").setMessage("Enter the actual fingerprint printed by your laptop (not supplied by network discovery). Discovered address: "+h.address).setPositiveButton("OK",null).show();}).show();});}catch(Exception e){handler.post(()->Toast.makeText(this,Connection.error(e),Toast.LENGTH_LONG).show());}});}
    private void control(){if(!hasV3()){section(content,"Remote control","Update the Windows host to version 0.3.0.");return;}if(controlPanel==null)controlPanel=new ControlPanel(this,new ControlPanel.Host(){public Connection connection(){return MainActivity.this.connection;}public boolean enabled(String key){return feature(key);}public boolean online(){return MainActivity.this.online;}});if(controlPanel.getParent() instanceof android.view.ViewGroup)((android.view.ViewGroup)controlPanel.getParent()).removeView(controlPanel);controlPanel.activate();add(content,controlPanel);}
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request==3401||request==3402){backupResult(request,result,data);return;}if(controlPanel!=null&&(request==ControlPanel.PICK_FILE||request==ControlPanel.SAVE_FILE))controlPanel.result(request,result,data);}
    private void connect(Connection next,TextView progress,boolean home){pairing=true;progress.setText("Verifying encrypted connection…");worker.execute(()->{try{JSONObject s=next.get("/api/status");JSONArray a=next.get("/api/events").getJSONArray("events");next.save(this);handler.post(()->{pairing=false;connection=next;status=s;events=a;online=true;error="";sampleHistory();showPage(home?"Home":"Settings");});}catch(Exception e){String msg=Connection.error(e);handler.post(()->{pairing=false;progress.setText("Unable to connect: "+msg);});}});}
    private JSONObject metrics(){JSONObject m=status==null?null:status.optJSONObject("metrics");return m==null?new JSONObject():m;}
    private JSONObject metric(String key){JSONObject o=metrics().optJSONObject(key);return o==null?new JSONObject():o;}
    private JSONArray gpus(){JSONArray a=metrics().optJSONArray("gpus");if(a!=null)return a;JSONObject g=metrics().optJSONObject("gpu");return g==null?new JSONArray():new JSONArray().put(g);}
    private double num(JSONObject o,String key){return o.has(key)&&!o.isNull(key)?o.optDouble(key):Double.NaN;}
    private String percent(JSONObject o,String k){return fmt(num(o,k),"%.0f%%");}
    private String fmt(double v,String f){return Double.isFinite(v)?String.format(Locale.US,f,v):"—";}
    private String temp(JSONObject o){return fmt(num(o,"temp"),"%.0f°C");}
    private String gb(double bytes){return fmt(bytes/(1024.0*1024.0*1024.0),"%.1f GB");}
    private String mib(double value){return fmt(value/1024,"%.1f GB");}
    private String speed(double b){return !Double.isFinite(b)?"—":b>=1048576?String.format(Locale.US,"%.1f MB/s",b/1048576):String.format(Locale.US,"%.0f KB/s",b/1024);}
    private String networkSummary(){
        double down=num(metric("network"),"down"),up=num(metric("network"),"up");
        if(Double.isFinite(down)&&Double.isFinite(up)&&down<1048576&&up<1048576)return String.format(Locale.US,"↓%.0f ↑%.0f KB/s",down/1024,up/1024);
        if(Double.isFinite(down)&&Double.isFinite(up)&&down>=1048576&&up>=1048576)return String.format(Locale.US,"↓%.1f ↑%.1f MB/s",down/1048576,up/1048576);
        return "↓ "+speed(down)+"\n↑ "+speed(up);
    }
    private String memoryPair(double used,double total){return Double.isFinite(used)&&Double.isFinite(total)?mib(used)+" / "+mib(total):Double.isFinite(used)?mib(used)+" used":Double.isFinite(total)?mib(total)+" capacity":"Unavailable";}
    private TextView bindText(LinearLayout parent,java.util.function.Supplier<String> value,float size,int color,boolean bold){
        TextView t=text(value.get(),size,color,bold);add(parent,t);metricUpdates.add(()->{String next=value.get();if(!next.contentEquals(t.getText()))t.setText(next);});return t;
    }
    private void bindBar(LinearLayout l,java.util.function.DoubleSupplier usage,int accent){
        ProgressBar b=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);b.setMax(100);b.setProgressTintList(ColorStateList.valueOf(accent));b.setProgressBackgroundTintList(ColorStateList.valueOf(BORDER));l.addView(b,new LinearLayout.LayoutParams(-1,dp(6)));
        metricUpdates.add(()->{double v=usage.getAsDouble();b.setProgress(Double.isFinite(v)?(int)Math.max(0,Math.min(100,v)):0);b.setAlpha(Double.isFinite(v)?1:.3f);});
    }
    private void metricTitle(LinearLayout c,String glyph,String title,int accent,java.util.function.Supplier<String> subtitle){
        LinearLayout r=row();icon(r,glyph,accent,18);TextView t=text("  "+title,14,TEXT,true);weighted(r,t,0);add(c,r);if(subtitle!=null){space(c,3);TextView sub=bindText(c,subtitle,11,MUTED,false);sub.setMaxLines(2);sub.setEllipsize(android.text.TextUtils.TruncateAt.END);}space(c,8);
    }
    private void chart(LinearLayout c,List<Double> history,int accent,int height){Sparkline chart=new Sparkline(this,history,accent);c.addView(chart,new LinearLayout.LayoutParams(-1,dp(height)));metricUpdates.add(chart::invalidate);}
    private String cpuName(){String n=metric("cpu").optString("name",metric("device").optString("cpu_name",""));java.util.regex.Matcher m=java.util.regex.Pattern.compile("(?i)(i[3579]|Ryzen [3579])").matcher(n);return m.find()?(m.group(1).toLowerCase(Locale.ROOT).startsWith("i")?"Intel Core "+m.group(1):"AMD "+m.group(1)):n.isEmpty()?"Processor":n;}
    private String compactMemory(double used,double total){
        if(Double.isFinite(used)&&Double.isFinite(total))return fmt(used/1024,"%.1f")+" / "+mib(total);
        return memoryPair(used,total);
    }
    private String compactRam(){
        double used=num(metric("memory"),"used"),total=num(metric("memory"),"total");
        return compactMemory(used/1048576,total/1048576);
    }
    private LinearLayout overviewCard(String name,String iconName,int accent,java.util.function.Supplier<String> value,java.util.function.Supplier<String> info,java.util.function.Supplier<String> detail,List<Double> history,boolean large){
        LinearLayout c=card(),title=row();icon(title,iconName,accent,16);
        TextView label=text(name,12,MUTED,true);label.setPadding(dp(7),0,0,0);weighted(title,label,0);add(c,title);space(c,8);
        TextView number=bindText(c,value,26,accent,true);number.setFontFeatureSettings("tnum");number.setSingleLine(true);number.setEllipsize(android.text.TextUtils.TruncateAt.END);
        space(c,5);
        TextView details=text(info.get()+"\n"+detail.get(),12,MUTED,false);details.setFontFeatureSettings("tnum");details.setMinLines(2);add(c,details);
        metricUpdates.add(()->updateText(details,info.get()+"\n"+detail.get()));space(c,7);chart(c,history,accent,large?30:24);return c;
    }
    private LinearLayout cpuCard(boolean detail){return overviewCard("CPU","system",BLUE,()->percent(metric("cpu"),"usage"),this::cpuName,()->"Temperature "+temp(metric("cpu")),cpuHistory,detail);}
    private LinearLayout ramCard(boolean detail){return overviewCard("RAM","ram",VIOLET,()->percent(metric("memory"),"usage"),this::compactRam,()->"Memory used",ramHistory,detail);}
    private void pairCards(LinearLayout l,View a,View b){LinearLayout r=row();r.setGravity(Gravity.TOP);LinearLayout.LayoutParams ap=new LinearLayout.LayoutParams(0,-1,1);ap.rightMargin=dp(8);r.addView(a,ap);r.addView(b,new LinearLayout.LayoutParams(0,-1,1));a.setMinimumHeight(dp(132));b.setMinimumHeight(dp(132));add(l,r);space(l,8);}
    private void infoRow(LinearLayout c,String label,String value){LinearLayout r=row();weighted(r,text(label,12,MUTED,false),8);TextView t=text(value,13,TEXT,true);t.setGravity(Gravity.END);r.addView(t,new LinearLayout.LayoutParams(0,-2,1.25f));add(c,r);space(c,7);}
    private void bindRow(LinearLayout c,String label,java.util.function.Supplier<String> value){LinearLayout r=row();weighted(r,text(label,12,MUTED,false),8);TextView t=text(value.get(),13,TEXT,true);t.setGravity(Gravity.END);r.addView(t,new LinearLayout.LayoutParams(0,-2,1.25f));add(c,r);space(c,7);metricUpdates.add(()->{String next=value.get();if(!next.contentEquals(t.getText()))t.setText(next);});}
    private JSONObject gpuAt(int index){JSONObject g=gpus().optJSONObject(index);return g==null?new JSONObject():g;}
    private String gpuName(JSONObject g){String n=g.optString("name","Graphics adapter");java.util.regex.Matcher m=java.util.regex.Pattern.compile("(?i)(RTX|GTX)\\s+[0-9]+(?:\\s+Ti)?").matcher(n);if(m.find())return m.group();if(n.contains("UHD"))return "Intel UHD";return n.replace("(R)","").replace("(TM)","").replace("Graphics","").trim();}
    private String gpuMemory(JSONObject g,boolean integrated){return integrated?memoryPair(num(g,"shared_used_mib"),num(g,"shared_total_mib")):memoryPair(num(g,"used_mib"),num(g,"total_mib"));}
    private double gpuMemoryUsage(JSONObject g,boolean integrated){return integrated?100*num(g,"shared_used_mib")/num(g,"shared_total_mib"):100*num(g,"used_mib")/num(g,"total_mib");}
    private List<Integer> gpuOrder(){List<Integer> ids=new ArrayList<>();for(int i=0;i<gpus().length();i++)ids.add(i);ids.sort((a,b)->Boolean.compare(!"discrete".equals(gpuAt(a).optString("kind")),!"discrete".equals(gpuAt(b).optString("kind"))));return ids;}
    private boolean disabledGpu(JSONObject g){return g.optString("source").toLowerCase(Locale.ROOT).contains("eco mode");}
    private LinearLayout compactGpu(int index){
        JSONObject g=gpuAt(index);boolean integrated="integrated".equals(g.optString("kind"));int accent=integrated?BLUE:MINT;
        return overviewCard(integrated?"iGPU":"discrete".equals(g.optString("kind"))?"dGPU":"GPU","gpu",accent,
            ()->disabledGpu(gpuAt(index))?"Eco":percent(gpuAt(index),"usage"),
            ()->gpuName(gpuAt(index))+(integrated||disabledGpu(gpuAt(index))?"":" · "+temp(gpuAt(index))),
            ()->disabledGpu(gpuAt(index))?"Disabled by firmware":(integrated?"Shared ":"VRAM ")+(integrated?compactMemory(num(gpuAt(index),"shared_used_mib"),num(gpuAt(index),"shared_total_mib")):compactMemory(num(gpuAt(index),"used_mib"),num(gpuAt(index),"total_mib"))),
            gpuHistory.computeIfAbsent(g.optString("id"),k->new ArrayList<>()),false);
    }
    private void collapsible(LinearLayout parent,String id,String title,String glyph,java.util.function.Supplier<String> summary,LinearLayout body){
        LinearLayout c=card(),r=row(),labels=col();icon(r,glyph,MINT,20);labels.setPadding(dp(9),0,0,0);add(labels,text(title,14,TEXT,true));if(summary!=null){space(labels,3);bindText(labels,summary,11,MUTED,false);}weighted(r,labels,6);TextView arrow=text(expandedSystem.contains(id)?"⌃":"⌄",20,MUTED,true);r.addView(arrow);r.setMinimumHeight(dp(48));r.setFocusable(true);r.setContentDescription(title+", expand or collapse");add(c,r);add(c,body);body.setVisibility(expandedSystem.contains(id)?View.VISIBLE:View.GONE);r.setOnClickListener(v->{boolean expanded=expandedSystem.add(id);if(!expanded)expandedSystem.remove(id);body.setVisibility(expanded?View.VISIBLE:View.GONE);arrow.setText(expanded?"⌃":"⌄");if(id.equals("processes")&&expanded){extraAt=0;refresh();}});add(parent,c);space(parent,7);
    }
    private void renderMetrics(LinearLayout l,boolean detail){
        StringBuilder schema=new StringBuilder().append(detail).append(online).append(feature("asus")).append(metric("asus").optBoolean("available")).append(metric("device").optString("manufacturer"));
        for(int i=0;i<gpus().length();i++){JSONObject a=gpuAt(i);schema.append('|').append(a.optString("id")).append(a.optString("name")).append(a.optString("kind"));}
        if(l==boundMetrics&&schema.toString().equals(metricSchema)){for(Runnable r:metricUpdates)r.run();return;}
        l.removeAllViews();metricUpdates.clear();boundMetrics=l;metricSchema=schema.toString();
        if(landscape&&!detail){compactReadings(l);for(Runnable r:metricUpdates)r.run();return;}
        LinearLayout hardware=l,controls=l;if(detail&&landscape){LinearLayout split=row();split.setGravity(Gravity.TOP);hardware=col();controls=col();weighted(split,hardware,10);weighted(split,controls,0);add(l,split);}LinearLayout cards=detail?hardware:col();
        pairCards(cards,cpuCard(detail),ramCard(detail));
        List<Integer> list=gpuOrder();
        if(!detail&&list.size()>0){for(int i=0;i<list.size();i+=2){View a=compactGpu(list.get(i));View b=i+1<list.size()?compactGpu(list.get(i+1)):new View(this);pairCards(cards,a,b);}}
        if(!detail){add(l,cards);cards.setOnClickListener(v->showPage("System"));}
        else {
            if(feature("asus")||metric("asus").optBoolean("available")||metric("device").optString("manufacturer").toUpperCase(Locale.ROOT).contains("ASUS"))asusPanel(controls);
            for(int index:list){
                JSONObject g=gpuAt(index);boolean integrated="integrated".equals(g.optString("kind"));int accent=integrated?BLUE:MINT;LinearLayout c=card(),r=row(),left=col(),right=col();icon(r,"gpu",accent,22);left.setPadding(dp(8),0,dp(8),0);add(left,text(gpuName(g),15,TEXT,true));bindText(left,()->(integrated?"Integrated GPU":"discrete".equals(g.optString("kind"))?"Dedicated GPU":"Graphics adapter")+" · "+temp(gpuAt(index)),11,MUTED,false);weighted(r,left,2);bindText(right,()->disabledGpu(gpuAt(index))?"Eco":percent(gpuAt(index),"usage"),26,accent,true);r.addView(right);add(c,r);space(c,8);bindRow(c,integrated?"Shared memory":"VRAM",()->gpuMemory(gpuAt(index),integrated));bindBar(c,()->gpuMemoryUsage(gpuAt(index),integrated),accent);space(c,5);chart(c,gpuHistory.computeIfAbsent(g.optString("id"),k->new ArrayList<>()),accent,23);
                LinearLayout more=col();space(more,7);bindRow(more,"Dedicated",()->memoryPair(num(gpuAt(index),"used_mib"),num(gpuAt(index),"total_mib")));bindRow(more,"Shared",()->memoryPair(num(gpuAt(index),"shared_used_mib"),num(gpuAt(index),"shared_total_mib")));bindText(more,()->gpuAt(index).optString("source","Sensor source unavailable"),11,MUTED,false);more.setVisibility(View.GONE);add(c,more);r.setOnClickListener(v->more.setVisibility(more.getVisibility()==View.VISIBLE?View.GONE:View.VISIBLE));r.setContentDescription(gpuName(g)+", show memory and sensor details");r.setFocusable(true);add(hardware,c);space(hardware,7);
            }
            if(list.isEmpty()){LinearLayout c=card();add(c,text("No graphics adapters detected",13,MUTED,false));add(l,c);space(l,7);}
        }
        LinearLayout c=card(),strip=row(),battery=row(),network=row();c.setPadding(dp(12),dp(8),dp(12),dp(8));c.setMinimumHeight(dp(48));
        icon(battery,"battery",ORANGE,17);LinearLayout bl=col();bl.setPadding(dp(5),0,0,0);
        bindText(bl,()->percent(metric("battery"),"percent")+(metric("battery").optBoolean("plugged")?" · AC":""),12,TEXT,true);weighted(battery,bl,0);weighted(strip,battery,5);
        if(!detail&&(feature("asus")||metric("asus").optBoolean("available")||metric("device").optString("manufacturer").toUpperCase(Locale.ROOT).contains("ASUS"))){
            LinearLayout mode=row(),ml=col();icon(mode,"gpu",MUTED,15);ml.setPadding(dp(4),0,0,0);bindText(ml,()->{String v=asusLabel("gpu_mode");return "Unavailable".equals(v)?"GPU —":v;},11,MUTED,false);weighted(mode,ml,0);weighted(strip,mode,5);
        }
        icon(network,"network",BLUE,15);LinearLayout nl=col();nl.setPadding(dp(4),0,0,0);bindText(nl,this::networkSummary,11,MUTED,false);weighted(network,nl,0);weighted(strip,network,0);
        add(c,strip);add(l,c);
        if(detail){space(l,7);LinearLayout drive=card();metricTitle(drive,"disk","System drive",BLUE,null);bindRow(drive,"Storage used",()->gb(num(metric("disk"),"used"))+" · "+percent(metric("disk"),"usage"));bindBar(drive,()->num(metric("disk"),"usage"),BLUE);add(l,drive);space(l,7);
            LinearLayout pc=col();for(int i=0;i<5;i++){final int n=i;bindText(pc,()->{JSONObject p=processes.optJSONObject(n);return p==null?(n==0?(feature("processes")?"Collecting process stats…":"Enable processes in Configure-DeskLink.cmd."):""):p.optString("name")+" · "+fmt(num(p,"cpu"),"%.1f%%")+" CPU · "+fmt(num(p,"memory")/1048576,"%.0f MB");},12,n==0?TEXT:MUTED,n==0);space(pc,5);}collapsible(l,"processes","Top processes","activity",()->feature("processes")?"CPU and memory":"Disabled",pc);
            LinearLayout diag=col();space(diag,6);bindRow(diag,"CPU temperature",()->metric("sensors").isNull("cpu_temp_source")?"Unavailable":metric("sensors").optString("cpu_temp_source","Unavailable"));bindRow(diag,"NVIDIA utility",()->metric("sensors").optBoolean("nvidia_smi")?"Detected":"Not detected");bindRow(diag,"NVIDIA readings",()->metric("sensors").optString("nvidia_status","Update host"));bindRow(diag,"ASUS firmware",()->metric("asus").optBoolean("available")?metric("asus").optString("source","Detected"):"Unavailable");bindRow(diag,"LibreHardwareMonitor",()->metric("sensors").optBoolean("lhm_connected")?"Connected":"Optional / disconnected");bindRow(diag,"ATKACPI",()->asusDiagnostic("atkacpi"));bindRow(diag,"WMI",()->asusDiagnostic("wmi"));bindText(diag,()->metric("asus").isNull("reason")?"":"Run Diagnose-ASUS.cmd on Windows for detailed sensor detection.",12,MUTED,false);collapsible(l,"sensors","Sensor diagnostics","temperature",()->Double.isFinite(num(metric("cpu"),"temp"))?"CPU temperature available":"CPU temperature unavailable",diag);
        }
        for(Runnable r:metricUpdates)r.run();
    }
    private String asusDiagnostic(String key){JSONObject d=metric("asus").optJSONObject("diagnostics");return d==null?"Host update required":d.optString(key,"Unavailable");}
    private String asusLabel(String key){JSONObject a=metric("asus");if(key.equals("operating_mode")&&(a.optInt("operating_mode_code",-1)==3&&!"Armoury Crate".equals(a.optString("operating_mode_source"))||"unreported".equals(a.optString("operating_mode_readback"))))return "Not reported";return a.isNull(key)?"Unavailable":a.optString(key,"Unavailable");}
    private boolean hasOperatingMode(String mode){JSONArray a=metric("asus").optJSONArray("operating_modes");if(a==null)return false;for(int i=0;i<a.length();i++)if(mode.equals(a.optString(i)))return true;return false;}
    private void asusModeButton(LinearLayout row,String kind,String mode,boolean handoff,int gap){
        String key=kind.equals("operating")?"operating_mode":"gpu_mode";
        TextView b=button(mode+(handoff?" ↗":""),PANEL,TEXT,()->asusChange(kind,mode));b.setTextSize(12);weighted(row,b,gap);
        metricUpdates.add(()->{
            boolean selected=!handoff&&mode.equals(asusLabel(key)),pending=asusBusy&&mode.equals(asusPending);
            boolean allowed=online&&feature("asus")&&!asusBusy&&(kind.equals("gpu")||hasOperatingMode(mode)&&(!mode.equals("Turbo")||metric("battery").optBoolean("plugged")));
            b.setText(pending?"Applying…":mode+(handoff?" ↗":""));
            int color=selected?DeskTheme.SELECTED:PANEL;Integer old=(Integer)b.getTag();if(old==null||old!=color){b.setBackground(ripple(color,12));b.setTag(color);}
            b.setTextColor(selected||pending?MINT:TEXT);b.setEnabled(allowed);b.setAlpha(allowed||selected||pending?1:.5f);
            b.setContentDescription(mode+(selected?", active":"")+(handoff?", opens Armoury Crate":""));
        });
    }
    private void asusPanel(LinearLayout parent){
        if(!asusExpandedInitialized&&metric("asus").optBoolean("available")){expandedSystem.add("asus");asusExpandedInitialized=true;}
        LinearLayout c=col();space(c,8);bindRow(c,"Operating mode",()->asusLabel("operating_mode"));bindText(c,()->{JSONObject a=metric("asus");return "Armoury Crate".equals(a.optString("operating_mode_source"))?"Armoury Crate service · "+a.optString("armoury_service_status","Connected"):a.optInt("operating_mode_code",-1)==3?"Firmware does not identify active mode (code 3)":"ASUS firmware";},11,MUTED,false);space(c,4);
        LinearLayout modes=row();String[] options={"Silent","Performance","Turbo"};for(int i=0;i<options.length;i++)asusModeButton(modes,"operating",options[i],false,i==2?0:5);add(c,modes);space(c,12);
        bindRow(c,"GPU mode",()->asusLabel("gpu_mode"));LinearLayout direct=row();asusModeButton(direct,"gpu","Standard",false,5);asusModeButton(direct,"gpu","Eco",false,0);add(c,direct);space(c,6);
        LinearLayout handoff=row();asusModeButton(handoff,"gpu","Ultimate",true,5);asusModeButton(handoff,"gpu","Optimized",true,0);add(c,handoff);space(c,10);
        bindRow(c,"CPU fan",()->fmt(num(metric("asus"),"cpu_fan_rpm"),"%.0f RPM"));bindRow(c,"GPU fan",()->fmt(num(metric("asus"),"gpu_fan_rpm"),"%.0f RPM"));
        TextView msg=text("",12,MUTED,false);add(c,msg);metricUpdates.add(()->{String next=asusMessage;if(next.isEmpty())next=!feature("asus")?"Enable ASUS controls in the Windows tray.":!metric("asus").optBoolean("available")?"Run Diagnose-ASUS.cmd on Windows.":"Turbo requires AC · ↗ Opens Armoury Crate";msg.setText(next);msg.setTextColor(asusError?ORANGE:asusBusy?MINT:MUTED);});space(c,7);
        TextView open=button("Open Armoury Crate",PANEL,MINT,()->asusChange("open",""));add(c,open);metricUpdates.add(()->open.setEnabled(online&&feature("asus")&&!asusBusy));
        collapsible(parent,"asus","ASUS controls","laptop",()->metric("asus").optBoolean("available")?asusLabel("operating_mode")+" · "+asusLabel("gpu_mode"):"Firmware interface unavailable",c);
    }
    private void asusChange(String kind,String value){
        if(!online||connection==null||asusBusy||!feature("asus"))return;
        if(kind.equals("gpu")&&value.equals("Eco")&&!value.equals(asusLabel("gpu_mode"))){
            new AlertDialog.Builder(this).setTitle("Switch to Eco?").setMessage("Eco disables the dedicated GPU. If an app or external display is using it, DeskLink opens Armoury Crate instead.").setNegativeButton("Cancel",null).setPositiveButton("Switch",(d,w)->sendAsus(kind,value)).show();
        }else sendAsus(kind,value);
    }
    private void sendAsus(String kind,String value){
        if(!online||connection==null||asusBusy||!feature("asus"))return;
        Connection c=connection;asusBusy=true;asusError=false;asusPending=value;asusMessage=kind.equals("open")?"Opening Armoury Crate…":"Applying "+value+"…";for(Runnable r:metricUpdates)r.run();
        actionsWorker.execute(()->{JSONObject response=null;String failure="";try{
            if(!Connection.samePair(c,Connection.load(this)))throw new java.io.IOException("Connection changed");
            response=c.post("/api/asus",new JSONObject().put("kind",kind).put("value",value).put("confirmed",true));
        }catch(Exception e){failure=e instanceof java.net.SocketTimeoutException?"Mode not confirmed. Check live readings before retrying.":Connection.error(e);}
            JSONObject result=response;String fail=failure;handler.post(()->{asusBusy=false;asusPending="";if(!Connection.samePair(c,connection)||isDestroyed())return;
                asusError=result==null||!result.optBoolean("ok");asusMessage=result==null?fail:result.optString("message","Mode not confirmed");
                JSONObject patch=result==null?null:result.optJSONObject("asus");if(patch!=null){asusRevision++;JSONObject m=metrics(),a=metric("asus");try{for(java.util.Iterator<String> it=patch.keys();it.hasNext();){String key=it.next();a.put(key,patch.opt(key));}m.put("asus",a);if(patch.optInt("eco",-1)==1){JSONArray all=gpus();for(int n=0;n<all.length();n++){JSONObject g=all.optJSONObject(n);if(g!=null&&"discrete".equals(g.optString("kind"))){for(String key:new String[]{"usage","temp","used_mib","shared_used_mib"})g.put(key,JSONObject.NULL);g.put("source","ASUS Eco mode (disabled)");}}}}catch(Exception ignored){}}
                for(Runnable r:metricUpdates)r.run();refresh();String shown=asusMessage;handler.postDelayed(()->{if(!asusBusy&&shown.equals(asusMessage)){asusMessage="";asusError=false;for(Runnable r:metricUpdates)r.run();}},asusError?18000:10000);
            });
        });
    }

    private List<String> layoutOrder(){String saved=Connection.prefs(this).getString("homeLayout","system,quick,context,alerts");List<String> order=new ArrayList<>();for(String id:saved.split(","))if(java.util.Arrays.asList("quick","context","system","alerts").contains(id)&&!order.contains(id))order.add(id);return order;}
    private String widgetName(String id){switch(id){case "quick":return "Quick access";case "context":return "Context shortcuts";case "system":return "System monitor";default:return "Recent alerts";}}
    private void home(){
        if(landscape){commandHome();return;}
        homeDevice();
        boolean desk=Connection.prefs(this).getBoolean("deskDisplay",false)&&getResources().getConfiguration().orientation==Configuration.ORIENTATION_LANDSCAPE;
        LinearLayout homeLeft=content,homeRight=content;if(desk){LinearLayout split=row();split.setGravity(Gravity.TOP);homeLeft=col();homeRight=col();weighted(split,homeLeft,12);weighted(split,homeRight,0);add(content,split);}
        for(String id:layoutOrder()){LinearLayout target=desk&&id.equals("system")?homeLeft:homeRight;
            switch(id){case "quick":heading(target,"Quick access · "+profile(),"All",()->showPage("Shortcuts"));showActions(target,homeShortcuts(),true);space(target,7);break;
                case "context":String fg=status==null?"":status.optString("foreground","");List<JSONObject> matches=new ArrayList<>();if(feature("context")&&!fg.isEmpty())for(JSONObject a:allActions())if(fg.equalsIgnoreCase(a.optString("context")))matches.add(a);if(!matches.isEmpty()){section(target,fg,"Shortcuts for the active application");showActions(target,matches,true);space(target,15);}break;
                case "system":heading(target,"System overview","Details",()->showPage("System"));metricBlock=col();add(target,metricBlock);renderMetrics(metricBlock,false);space(target,9);break;
                case "alerts":heading(target,"Recent alerts","Inbox",()->showPage("Inbox"));activityBlock=col();add(target,activityBlock);showEvents(activityBlock,3);space(target,12);break;
            }
        }
        if(layoutOrder().isEmpty())add(content,text("Add widgets using Customize.",14,MUTED,false));
    }
    private void commandHome(){
        LinearLayout split=row(),left=col(),right=col();split.setGravity(Gravity.TOP);
        List<String> order=layoutOrder();boolean quick=order.contains("quick")||order.contains("context"),stats=order.contains("system")||order.contains("alerts");
        if(quick){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,-2,1.65f);lp.rightMargin=dp(stats?10:0);split.addView(left,lp);}
        if(stats)split.addView(right,new LinearLayout.LayoutParams(0,-2,1));add(content,split);
        if(order.contains("quick")){
            LinearLayout links=row();weighted(links,text("Quick access",16,TEXT,true),3);
            links.addView(quiet(profile()+" ▾",()->new AlertDialog.Builder(this).setTitle("Shortcut profile").setItems(ShortcutProfiles.NAMES,(d,i)->{Connection.prefs(this).edit().putString("profile",ShortcutProfiles.NAMES[i]).apply();render(true);}).show()));
            links.addView(quiet("All",()->showPage("Shortcuts")));add(left,links);
            showActions(left,homeShortcuts(),true);
        }
        if(order.contains("context")){String fg=status==null?"":status.optString("foreground","");List<JSONObject> matches=new ArrayList<>();if(feature("context")&&!fg.isEmpty())for(JSONObject a:allActions())if(fg.equalsIgnoreCase(a.optString("context")))matches.add(a);if(!matches.isEmpty()){section(left,fg,"");showActions(left,matches,true);}}
        if(order.contains("system")){metricBlock=col();add(right,metricBlock);renderMetrics(metricBlock,false);}
        if(order.contains("alerts")){activityBlock=col();add(right,activityBlock);recentAlert(activityBlock);}
        if(!quick&&!stats)add(content,text("Add widgets using Customize.",14,MUTED,false));
    }
    private void compactReading(LinearLayout parent,String label,String glyph,int accent,java.util.function.Supplier<String> value,java.util.function.Supplier<String> sub,List<Double> history){
        LinearLayout c=card(),r=row(),copy=col(),graph=col();c.setPadding(dp(7),dp(4),dp(7),dp(4));icon(r,glyph,accent,17);copy.setPadding(dp(7),0,0,0);add(copy,text(label,11,MUTED,true));bindText(copy,value,20,accent,true);weighted(r,copy,6);TextView detail=bindText(graph,sub,10,MUTED,false);detail.setMaxLines(2);chart(graph,history,accent,12);r.addView(graph,new LinearLayout.LayoutParams(0,-2,1.65f));add(c,r);c.setOnClickListener(v->showPage("System"));c.setContentDescription(label+" details");c.setFocusable(true);add(parent,c);space(parent,4);
    }
    private void compactReadings(LinearLayout l){
        compactReading(l,"CPU","system",BLUE,()->percent(metric("cpu"),"usage"),()->temp(metric("cpu"))+" · "+cpuName(),cpuHistory);
        compactReading(l,"RAM","ram",VIOLET,()->percent(metric("memory"),"usage"),this::compactRam,ramHistory);
        for(int index:gpuOrder()){JSONObject g=gpuAt(index);boolean integrated="integrated".equals(g.optString("kind"));int accent=integrated?BLUE:MINT;compactReading(l,integrated?"iGPU":"dGPU","gpu",accent,()->disabledGpu(gpuAt(index))?"Eco":percent(gpuAt(index),"usage"),()->disabledGpu(gpuAt(index))?"Disabled":(integrated?"Shared ":temp(gpuAt(index))+" · ")+gpuMemory(gpuAt(index),integrated),gpuHistory.computeIfAbsent(g.optString("id"),k->new ArrayList<>()));}
        LinearLayout line=card(),r=row(),b=col(),n=col();line.setPadding(dp(8),dp(6),dp(8),dp(6));bindText(b,()->"Battery "+percent(metric("battery"),"percent")+(metric("battery").optBoolean("plugged")?" · AC":""),11,TEXT,true);bindText(b,()->asusLabel("gpu_mode"),10,MUTED,false);weighted(r,b,4);bindText(n,this::networkSummary,10,MUTED,false);weighted(r,n,0);add(line,r);add(l,line);space(l,4);
    }
    private void layoutEditor(){List<String> visible=layoutOrder();List<String> all=new ArrayList<>(visible);for(String id:new String[]{"quick","context","system","alerts"})if(!all.contains(id))all.add(id);Set<String> enabled=new LinkedHashSet<>(visible);LinearLayout box=col();pad(box,16);LinearLayout items=col();add(box,items);TextView detail=text("Choose widgets and use arrows to reorder your dashboard.",12,MUTED,false);add(box,detail);space(box,8);String[] density={"Automatic","2 columns","3 columns","4 columns","5 columns"};Spinner grid=spinner(density,Connection.prefs(this).getInt("gridDensity",0));labeledField(box,"Shortcut grid",grid);        final Runnable[] draw=new Runnable[1];draw[0]=()->{items.removeAllViews();for(String id:new ArrayList<>(all)){LinearLayout r=row();CheckBox check=new CheckBox(this);check.setText(widgetName(id));check.setTextColor(TEXT);check.setChecked(enabled.contains(id));check.setOnCheckedChangeListener((v,b)->{if(b)enabled.add(id);else enabled.remove(id);});weighted(r,check,4);r.addView(button("↑",PANEL,MINT,()->{int n=all.indexOf(id);if(n>0){java.util.Collections.swap(all,n,n-1);draw[0].run();}}));r.addView(button("↓",PANEL,MINT,()->{int n=all.indexOf(id);if(n<all.size()-1){java.util.Collections.swap(all,n,n+1);draw[0].run();}}));add(items,r);space(items,6);}};draw[0].run();new AlertDialog.Builder(this).setTitle("Customize dashboard").setView(box).setNegativeButton("Cancel",null).setPositiveButton("Apply",(d,w)->{List<String> chosen=new ArrayList<>();for(String id:all)if(enabled.contains(id))chosen.add(id);Connection.prefs(this).edit().putString("homeLayout",String.join(",",chosen)).putInt("gridDensity",grid.getSelectedItemPosition()).apply();render(true);}).show();}
    private void system(){section(content,"Live monitor",online?"":"Last known readings");LinearLayout ranges=row();for(int n:new int[]{0,5,30})weighted(ranges,button(n==0?"Live":n+" min",historyMinutes==n?DeskTheme.SELECTED:PANEL,historyMinutes==n?MINT:MUTED,()->{if(historyMinutes!=n){historyMinutes=n;extraAt=0;historyPoints=new JSONArray();applyHistory();metricTime=0;sampleHistory();render(true);refresh();}}),6);add(content,ranges);space(content,10);metricBlock=col();add(content,metricBlock);renderMetrics(metricBlock,true);}
    private JSONArray actions(){JSONArray a=status==null?null:status.optJSONArray("actions");return a==null?new JSONArray():a;}
    private List<JSONObject> allActions(){List<JSONObject> list=new ArrayList<>();JSONArray a=actions();for(int i=0;i<a.length();i++){JSONObject o=a.optJSONObject(i);if(o!=null)list.add(o);}return list;}
    private String profile(){return ShortcutProfiles.normalize(Connection.prefs(this).getString("profile","General"));}
    private Set<String> favorites(){return ShortcutProfiles.pins(profile(),Connection.prefs(this).getString("pins."+profile(),null),Connection.prefs(this).getStringSet("favorites",null));}
    private void savePins(Set<String> ids){Connection.prefs(this).edit().putString("pins."+profile(),String.join(",",ids)).apply();}
    private List<JSONObject> homeShortcuts(){java.util.Map<String,JSONObject> indexed=new java.util.LinkedHashMap<>();for(JSONObject a:allActions())indexed.put(a.optString("id"),a);List<JSONObject> out=new ArrayList<>();for(String id:favorites())if(indexed.containsKey(id))out.add(indexed.get(id));return out;}
    private void pin(JSONObject a){Set<String> p=favorites();String id=a.optString("id");if(p.contains(id))p.remove(id);else p.add(id);savePins(p);render(true);}
    private void reorderPins(){List<JSONObject> order=homeShortcuts();LinearLayout box=col();pad(box,12);Runnable[] draw=new Runnable[1];draw[0]=()->{box.removeAllViews();for(int i=0;i<order.size();i++){final int n=i;LinearLayout r=row();weighted(r,text(order.get(i).optString("name"),14,TEXT,true),8);r.addView(button("↑",PANEL,MINT,()->{if(n>0){java.util.Collections.swap(order,n,n-1);draw[0].run();}}));r.addView(button("↓",PANEL,MINT,()->{if(n<order.size()-1){java.util.Collections.swap(order,n,n+1);draw[0].run();}}));add(box,r);}};draw[0].run();ScrollView sc=new ScrollView(this);sc.addView(box);new AlertDialog.Builder(this).setTitle("Reorder pinned shortcuts").setView(sc).setNegativeButton("Cancel",null).setPositiveButton("Save",(d,w)->{List<String> ids=new ArrayList<>();for(JSONObject a:order)ids.add(a.optString("id"));savePins(ShortcutProfiles.reorder(favorites(),ids));render(true);}).show();}
    private void shortcuts(){
        if(!hasV2())add(content,text("Update the Windows host to create custom shortcuts.",12,ORANGE,false));
        LinearLayout pinsPane=content,catalogPane=content;if(landscape){LinearLayout split=row();split.setGravity(Gravity.TOP);pinsPane=col();catalogPane=col();weighted(split,pinsPane,10);weighted(split,catalogPane,0);add(content,split);}
        section(pinsPane,"Profile","Choose which shortcuts appear on Home.");
        LinearLayout profiles=row();for(String p:ShortcutProfiles.NAMES){boolean selected=p.equals(profile());TextView chip=button(p,selected?DeskTheme.SELECTED:PANEL,selected?MINT:MUTED,()->{if(!p.equals(profile())){Connection.prefs(this).edit().putString("profile",p).apply();render(true);}});chip.setTextSize(12);chip.setSelected(selected);weighted(profiles,chip,p.equals("Study")?0:5);}add(pinsPane,profiles);space(pinsPane,8);
        heading(pinsPane,"Pinned · "+profile(),"Reorder",this::reorderPins);showActions(pinsPane,homeShortcuts(),true);space(pinsPane,12);
        section(catalogPane,"All shortcuts","Available in every profile. Tap the star to pin.");
        EditText search=field("Search shortcuts",shortcutQuery,InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);add(catalogPane,search);space(catalogPane,10);LinearLayout catalog=col();add(catalogPane,catalog);drawCatalog(catalog);
        search.addTextChangedListener(new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int start,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){shortcutQuery=s.toString();drawCatalog(catalog);}public void afterTextChanged(android.text.Editable e){}});
    }
    private void drawCatalog(LinearLayout target){
        target.removeAllViews();Set<String> pins=favorites();int found=0;
        for(boolean custom:new boolean[]{true,false}){
            List<JSONObject> entries=new ArrayList<>();for(JSONObject a:allActions()){JSONObject editor=a.optJSONObject("editor");String type=editor==null?"System app":editor.optString("type","Custom");if(a.optBoolean("custom")==custom&&ShortcutProfiles.matches(shortcutQuery,a.optString("name"),type))entries.add(a);}
            if(entries.isEmpty())continue;section(target,custom?"Custom":"System & apps","");LinearLayout group=card();group.setPadding(dp(10),dp(3),dp(10),dp(3));
            for(int i=0;i<entries.size();i++){JSONObject a=entries.get(i);found++;boolean pinned=pins.contains(a.optString("id"));LinearLayout line=row();line.setMinimumHeight(dp(56));LinearLayout glyph=col();glyph.setGravity(Gravity.CENTER);glyph.setBackground(bg(PANEL,11));icon(glyph,actionIcon(a),actionColor(a),20);line.addView(glyph,new LinearLayout.LayoutParams(dp(38),dp(38)));LinearLayout label=col();label.setPadding(dp(10),0,0,0);TextView title=text(a.optString("name"),14,TEXT,true);title.setMaxLines(2);add(label,title);JSONObject e=a.optJSONObject("editor");if(e!=null)add(label,text(e.optString("type","Custom"),11,MUTED,false));weighted(line,label,4);label.setFocusable(true);label.setContentDescription("Run "+a.optString("name"));label.setOnClickListener(v->trigger(a,line));label.setOnLongClickListener(v->{actionMenu(a);return true;});glyph.setOnClickListener(v->trigger(a,line));
                if(custom&&online&&hasV2())line.addView(iconButton("edit","Edit "+a.optString("name"),MUTED,()->editor(a)));
                line.addView(iconButton("star",(pinned?"Unpin ":"Pin ")+a.optString("name"),pinned?MINT:MUTED,()->pin(a)));add(group,line);if(i<entries.size()-1){View rule=new View(this);rule.setBackgroundColor(BORDER);group.addView(rule,new LinearLayout.LayoutParams(-1,dp(1)));}}
            add(target,group);space(target,15);
        }
        if(found==0)add(target,text("No matching shortcuts.",13,MUTED,false));
    }

    private int columns(){
        int width=getResources().getConfiguration().screenWidthDp;
        if(landscape&&page.equals("Home"))return Math.max(2,Math.min(4,Connection.prefs(this).getInt("gridDensity",0)==0?(homeShortcuts().size()>6&&width>=650?4:3):Connection.prefs(this).getInt("gridDensity",0)+1));
        if(landscape&&page.equals("Shortcuts"))width/=2;
        return DeskTheme.shortcutColumns(width,Connection.prefs(this).getInt("gridDensity",0));
    }
    private void showActions(LinearLayout parent,List<JSONObject> list,boolean home){
        if(list.isEmpty()){LinearLayout c=card();add(c,text(home?"Pin shortcuts to keep them here.":"No shortcuts available.",13,MUTED,false));if(home){space(c,8);add(c,button("Browse shortcuts",PANEL,MINT,()->showPage("Shortcuts")));}add(parent,c);return;}
        int cols=columns();Set<String> pins=favorites();boolean horizontal=cols<=2;
        for(int i=0;i<list.size();i+=cols){
            LinearLayout r=row();r.setGravity(Gravity.TOP);
            for(int j=0;j<cols;j++){
                int index=i+j,gap=j==cols-1?0:8;if(index>=list.size()){weighted(r,new View(this),gap);continue;}
                JSONObject action=list.get(index);LinearLayout tile=horizontal?row():col();tile.setGravity(horizontal?Gravity.CENTER_VERTICAL:Gravity.CENTER);
                pad(tile,horizontal?9:7);tile.setMinimumHeight(dp(landscape&&page.equals("Home")?100:horizontal?52:84));tile.setBackground(cardRipple(CARD,13));
                LinearLayout badge=glyph(actionIcon(action),online?actionColor(action):MUTED,horizontal?18:22,horizontal?30:34);tile.addView(badge);
                TextView label=text(action.optString("name"),horizontal?12:11,TEXT,true);label.setMaxLines(2);label.setEllipsize(android.text.TextUtils.TruncateAt.END);
                if(horizontal){label.setPadding(dp(8),0,0,0);weighted(tile,label,0);}else{space(tile,5);label.setGravity(Gravity.CENTER);label.setMinLines(2);add(tile,label);}
                tile.setAlpha(online?1:.55f);tile.setContentDescription(action.optString("name")+(pins.contains(action.optString("id"))?", pinned":""));tile.setFocusable(true);
                tile.setOnClickListener(v->trigger(action,tile));tile.setOnLongClickListener(v->{actionMenu(action);return true;});weighted(r,tile,gap);
            }
            add(parent,r);space(parent,8);
        }
    }
    private String actionIcon(JSONObject a){switch(a.optString("id")){case "zen":return "leaf";case "taskmgr":return "activity";case "vscode":return "code";default:return a.optString("icon","app");}}
    private int actionColor(JSONObject a){switch(a.optString("id")){case "taskmgr":case "vscode":case "files":return BLUE;case "mute":case "volumeup":case "volumedown":return VIOLET;case "lock":return ORANGE;case "terminal":return MUTED;default:return MINT;}}
    private void actionMenu(JSONObject a){boolean pinned=favorites().contains(a.optString("id")),custom=a.optBoolean("custom")&&online&&hasV2();String[] options=custom?new String[]{pinned?"Remove from Home":"Pin to Home","Edit shortcut","Delete shortcut"}:new String[]{pinned?"Remove from Home":"Pin to Home"};new AlertDialog.Builder(this).setTitle(a.optString("name")).setItems(options,(d,w)->{if(w==0)pin(a);else if(w==1)editor(a);else delete(a);}).show();}
    private void trigger(JSONObject a,View tile){if(!online||connection==null||!tile.isEnabled())return;Runnable run=()->sendAction(a,tile,a.optBoolean("confirm"));if(a.optBoolean("confirm"))new AlertDialog.Builder(this).setTitle(a.optString("name")).setMessage("Perform this action on your laptop?").setNegativeButton("Cancel",null).setPositiveButton("Confirm",(d,w)->run.run()).show();else run.run();}
    private void sendAction(JSONObject a,View tile,boolean confirm){Connection c=connection;String id=a.optString("id");if(c==null||inFlight.size()>=4||!inFlight.add(id))return;tile.setEnabled(false);tile.animate().alpha(.65f).setDuration(100).start();actionsWorker.execute(()->{String failure=null;try{if(Connection.samePair(c,Connection.load(this)))c.post("/api/action",new JSONObject().put("id",id).put("confirmed",confirm));}catch(Exception e){failure=Connection.error(e);}String f=failure;handler.post(()->{inFlight.remove(id);tile.setEnabled(true);tile.animate().alpha(online?1f:.55f).setDuration(180).start();if(f!=null&&Connection.samePair(c,connection))Toast.makeText(this,f,Toast.LENGTH_LONG).show();});});}
    private void delete(JSONObject a){new AlertDialog.Builder(this).setTitle("Delete shortcut?").setMessage(a.optString("name")).setNegativeButton("Cancel",null).setPositiveButton("Delete",(d,w)->{Connection c=connection;worker.execute(()->{try{c.post("/api/shortcuts/delete",new JSONObject().put("id",a.getString("id")));handler.post(this::refresh);}catch(Exception e){handler.post(()->Toast.makeText(this,Connection.error(e),Toast.LENGTH_LONG).show());}});}).show();}
    private Spinner spinner(String[] labels,int chosen){Spinner s=new Spinner(this);ArrayAdapter<String> a=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,labels);a.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);s.setAdapter(a);s.setSelection(Math.max(0,chosen));s.setBackground(outlined(PANEL,10));s.setPadding(dp(9),dp(7),dp(9),dp(7));s.setMinimumHeight(dp(48));return s;}
    private int find(String[] values,String value){for(int i=0;i<values.length;i++)if(values[i].equals(value))return i;return 0;}
    private void editor(JSONObject existing){if(!online||connection==null||!hasV2())return;editorOpen=true;Connection c=connection;String[] types={"app","website","path","hotkey","command","macro"}, typeLabels={"Installed application","Website","Windows file / folder","Keyboard shortcut","Custom executable","Macro sequence"}, icons={"app","globe","folder","keyboard","terminal","code","bolt","star","volume","activity","lock"};JSONObject ed=existing==null?new JSONObject():existing.optJSONObject("editor");if(ed==null)ed=new JSONObject();String initialType=ed.optString("type","app");String initialApp=ed.optString("app_id",""),initialTarget=ed.optString("target",""),initialArgs=ed.optJSONArray("args")==null?"[]":ed.optJSONArray("args").toString();
        LinearLayout box=col();box.setPadding(dp(20),dp(8),dp(20),dp(10));ScrollView sc=new ScrollView(this);sc.addView(box);EditText name=field("Name",existing==null?"":existing.optString("name"),InputType.TYPE_CLASS_TEXT);labeledField(box,"Shortcut name",name);
        Spinner type=spinner(typeLabels,find(types,initialType));labeledField(box,"Action",type);final int[] selectedIcon={find(icons,existing==null?"app":existing.optString("icon"))};add(box,text("Icon",12,MUTED,true));space(box,5);LinearLayout options=col();List<View> choices=new ArrayList<>();for(int i=0;i<icons.length;i+=5){LinearLayout line=row();for(int j=i;j<i+5;j++){if(j>=icons.length){weighted(line,new View(this),5);continue;}final int index=j;LinearLayout choice=col();choice.setGravity(Gravity.CENTER);choice.setMinimumHeight(dp(44));icon(choice,icons[j],MINT,21);choice.setBackground(ripple(selectedIcon[0]==j?0xff17333a:PANEL,8));choice.setContentDescription(icons[j]+" icon");choice.setSelected(selectedIcon[0]==j);choice.setFocusable(true);choices.add(choice);choice.setOnClickListener(v->{selectedIcon[0]=index;for(int n=0;n<choices.size();n++){choices.get(n).setBackground(ripple(n==index?0xff17333a:PANEL,8));choices.get(n).setSelected(n==index);}});weighted(line,choice,5);}add(options,line);space(options,5);}add(box,options);space(box,9);
        LinearLayout dynamic=col();add(box,dynamic);EditText target=field("Target",initialTarget,InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);EditText args=field("[\"argument\"]",initialArgs,InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);Spinner app=spinner(new String[]{"Loading installed applications…"},0);List<String> appIds=new ArrayList<>();TextView helper=text("",12,MUTED,false);final List<String> macroIds=new ArrayList<>();JSONArray oldSteps=ed.optJSONArray("steps");if(oldSteps!=null)for(int i=0;i<oldSteps.length();i++)macroIds.add(oldSteps.optString(i));List<JSONObject> candidates=new ArrayList<>();for(JSONObject a:allActions()){JSONObject e=a.optJSONObject("editor");if(!a.optBoolean("confirm")&&(e==null||!e.optString("type").equals("macro")))candidates.add(a);}LinearLayout macroBox=col();TextView stepList=text("",13,TEXT,false);Runnable drawSteps=()->{StringBuilder b=new StringBuilder();for(int i=0;i<macroIds.size();i++){String id=macroIds.get(i),label=id;for(JSONObject a:candidates)if(a.optString("id").equals(id))label=a.optString("name");b.append(i+1).append(". ").append(label).append("\n");}stepList.setText(b.length()==0?"No steps yet":b.toString());};add(macroBox,stepList);add(macroBox,button("Add existing shortcut",PANEL,MINT,()->{if(macroIds.size()>=8)return;String[] names=new String[candidates.size()];for(int i=0;i<names.length;i++)names[i]=candidates.get(i).optString("name");new AlertDialog.Builder(this).setTitle("Choose step").setItems(names,(d,i)->{macroIds.add(candidates.get(i).optString("id"));drawSteps.run();}).show();}));space(macroBox,6);add(macroBox,button("Remove last step",PANEL,TEXT,()->{if(!macroIds.isEmpty()){macroIds.remove(macroIds.size()-1);drawSteps.run();}}));drawSteps.run();
        EditText context=field("Optional e.g. Code.exe",existing==null?"":existing.optString("context"),InputType.TYPE_CLASS_TEXT);if(hasV3()){labeledField(box,"Show when active app is (optional)",context);String current=status.optString("foreground","");if(!current.isEmpty()){add(box,button("Use active app: "+current,PANEL,MINT,()->context.setText(current)));space(box,8);}}
        CheckBox confirm=new CheckBox(this);confirm.setText("Confirm before each run");confirm.setTextColor(TEXT);confirm.setChecked(existing!=null&&existing.optBoolean("confirm"));add(box,confirm);CheckBox pinAfter=new CheckBox(this);pinAfter.setText("Pin to current profile");pinAfter.setTextColor(TEXT);pinAfter.setChecked(existing!=null&&favorites().contains(existing.optString("id")));add(box,pinAfter);space(box,9);TextView progress=text("",12,MUTED,false);add(box,progress);
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle(existing==null?"New shortcut":"Edit shortcut").setView(sc).setNegativeButton("Cancel",null).setPositiveButton("Save",null).create();dialog.setOnDismissListener(v->{editorOpen=false;Object request=progress.getTag();if(request instanceof String)cancelApproval(c,(String)request);});
        Runnable form=()->{dynamic.removeAllViews();String k=types[type.getSelectedItemPosition()];if(k.equals("app")){labeledField(dynamic,"Installed application",app);helper.setText("Choose a Windows Start menu application.");}else if(k.equals("macro")){add(dynamic,macroBox);helper.setText("Run 1–8 existing non-confirmation actions in order. Laptop approval required.");}else{target.setHint(k.equals("website")?"https://example.com":k.equals("hotkey")?"Ctrl+Shift+S":"C:\\Path\\To\\Item");labeledField(dynamic,k.equals("hotkey")?"Key combination":k.equals("website")?"URL":"Local Windows path",target);if(k.equals("command"))labeledField(dynamic,"Arguments (JSON string array)",args);helper.setText(k.equals("website")?"Opens in the laptop's default browser.":"New or changed targets require approval on the laptop.");}add(dynamic,helper);space(dynamic,9);};
        type.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> p,View v,int pos,long id){form.run();}public void onNothingSelected(AdapterView<?> p){}});dialog.show();form.run();
        worker.execute(()->{try{JSONArray a=c.get("/api/catalog").getJSONArray("apps");List<String> labels=new ArrayList<>(),ids=new ArrayList<>();int chosen=0;for(int i=0;i<a.length();i++){JSONObject v=a.getJSONObject(i);String id=v.getString("id");if(id.equals(initialApp))chosen=i;ids.add(id);labels.add(v.getString("name"));}int selection=chosen;handler.post(()->{appIds.clear();appIds.addAll(ids);ArrayAdapter<String> ad=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,labels.isEmpty()?new String[]{"No installed apps found"}:labels.toArray(new String[0]));ad.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);app.setAdapter(ad);app.setSelection(selection);});}catch(Exception e){handler.post(()->{if(dialog.isShowing())progress.setText("Application list unavailable. Other shortcut types still work.");});}});
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{try{String k=types[type.getSelectedItemPosition()];JSONObject payload=new JSONObject().put("name",name.getText().toString()).put("icon",icons[selectedIcon[0]]).put("type",k).put("confirm",confirm.isChecked());if(existing!=null)payload.put("id",existing.getString("id"));if(hasV3())payload.put("context",context.getText().toString().trim());if(k.equals("app")){if(appIds.isEmpty())throw new IllegalArgumentException("Choose an installed app");payload.put("app_id",appIds.get(app.getSelectedItemPosition()));}else if(k.equals("macro")){payload.put("steps",new JSONArray(macroIds));}else{payload.put("target",target.getText().toString().trim());if(k.equals("command"))payload.put("args",new JSONArray(args.getText().toString()));}final boolean pinRequested=pinAfter.isChecked();
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(false);
            progress.setText("Saving…");
            worker.execute(()->{
                try{
                    JSONObject response=c.post("/api/shortcuts/save",payload);
                    handler.post(()->handleSave(dialog,c,response,progress,System.currentTimeMillis(),pinRequested));
                }catch(Exception e){
                    handler.post(()->{if(dialog.isShowing()){progress.setText(Connection.error(e));dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);}});
                }
            });
        }catch(Exception e){progress.setText(Connection.error(e));dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);}});}

    private void handleSave(AlertDialog dialog,Connection c,JSONObject response,TextView progress,long start,boolean pinRequested){String state=response.optString("status");if(!dialog.isShowing()){if(state.equals("pending"))cancelApproval(c,response.optString("approval_id"));return;}if(state.equals("saved")){String id=response.optString("id");if(!id.isEmpty()){Set<String> pins=favorites();if(pinRequested)pins.add(id);else pins.remove(id);savePins(pins);}progress.setTag(null);dialog.dismiss();handler.postDelayed(this::refresh,300);return;}if(!state.equals("pending")||System.currentTimeMillis()-start>125000){Object old=progress.getTag();if(old instanceof String&&state.equals("pending"))cancelApproval(c,(String)old);progress.setTag(null);progress.setText("Shortcut not saved: "+(state.equals("pending")?"approval timed out":state));dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);return;}String id=response.optString("approval_id");progress.setTag(id);progress.setText("Approve the new shortcut on your laptop.");handler.postDelayed(()->{if(!dialog.isShowing())return;worker.execute(()->{try{JSONObject next=c.get("/api/approval/"+id);if(next.optString("status").equals("pending"))next.put("approval_id",id);handler.post(()->handleSave(dialog,c,next,progress,start,pinRequested));}catch(Exception e){handler.post(()->{if(dialog.isShowing()){progress.setTag(null);cancelApproval(c,id);progress.setText(Connection.error(e));dialog.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);}});}});},1200);}
    private void cancelApproval(Connection c,String id){if(id.isEmpty()||actionsWorker.isShutdown())return;actionsWorker.execute(()->{try{c.post("/api/approval/"+id+"/cancel",new JSONObject());}catch(Exception ignored){}});}
    private void inbox(){
        LinearLayout tabs=row();for(String f:new String[]{"DeskLink","AI","Windows"}){if(f.equals("Windows")&&!hasV3())continue;weighted(tabs,button(f,inboxSource.equals(f)?DeskTheme.SELECTED:CARD,inboxSource.equals(f)?MINT:MUTED,()->{inboxSource=f;inboxLimit=windowsLimit=35;selectedAlert=-1;render(true);refresh();}),5);}add(content,tabs);space(content,6);
        if(inboxSource.equals("Windows")&&hasV3()){windowsList();return;}
        LinearLayout filters=row();for(String f:new String[]{"All","Unread","Warnings","Errors","Completed"})weighted(filters,button(f,filter.equals(f)?DeskTheme.SELECTED:CARD,filter.equals(f)?MINT:MUTED,()->{filter=f;inboxLimit=35;render(true);}),4);if(landscape)add(content,filters);else{HorizontalScrollView hs=new HorizontalScrollView(this);hs.setHorizontalScrollBarEnabled(false);for(int i=0;i<filters.getChildCount();i++){View v=filters.getChildAt(i);v.setLayoutParams(new LinearLayout.LayoutParams(dp(94),-2));}hs.addView(filters);add(content,hs);}space(content,6);
        LinearLayout tools=row();EditText search=field("Search notifications",inboxQuery,InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);weighted(tools,search,5);tools.addView(quiet("Mark all read",()->{long newest=readThrough;for(int i=0;i<events.length();i++){JSONObject e=events.optJSONObject(i);if(e!=null)newest=Math.max(newest,e.optLong("id"));}readThrough=newest;Connection.prefs(this).edit().putLong("readThrough",readThrough).remove("readAlerts").apply();AlertService.clearAlerts(this);updateInboxBadge();render(true);}));add(content,tools);space(content,6);
        LinearLayout list=col();if(landscape){LinearLayout split=row(),detail=col();split.setGravity(Gravity.TOP);weighted(split,list,10);weighted(split,detail,0);add(content,split);drawAlertDetail(detail);}else add(content,list);showEvents(list,inboxLimit);search.addTextChangedListener(new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int a,int c,int f){}public void afterTextChanged(android.text.Editable e){}public void onTextChanged(CharSequence s,int a,int before,int count){inboxQuery=s.toString();list.removeAllViews();showEvents(list,inboxLimit);}});
    }
    private void updateInboxBadge(){if(inboxNavLabel==null)return;int count=0;for(int i=0;i<events.length();i++){JSONObject e=events.optJSONObject(i);if(e!=null&&unread(e))count++;}updateText(inboxNavLabel,count==0?"Inbox":"Inbox "+(count>99?"99+":count));}
    private void recentAlert(LinearLayout l){
        JSONObject e=events.optJSONObject(0);LinearLayout c=card(),r=row(),copy=col();c.setPadding(dp(8),dp(7),dp(8),dp(7));int color=e==null?MUTED:"warning".equals(e.optString("level"))?ORANGE:"error".equals(e.optString("level"))?RED:MINT;icon(r,"bell",color,16);copy.setPadding(dp(7),0,0,0);TextView t=text(e==null?"No recent alerts":e.optString("title"),12,TEXT,true);t.setSingleLine();t.setEllipsize(android.text.TextUtils.TruncateAt.END);add(copy,t);TextView sub=text(e==null?"Open inbox":e.optString("source")+" · "+DateFormat.getTimeInstance(DateFormat.SHORT).format(new Date(e.optLong("time")*1000)),10,MUTED,false);add(copy,sub);weighted(r,copy,0);icon(r,"chevron",MUTED,14);add(c,r);c.setFocusable(true);c.setOnClickListener(v->{inboxSource="DeskLink";filter="All";inboxQuery="";showPage("Inbox");});add(l,c);
    }
    private boolean aiEvent(JSONObject e){String s=e.optString("source").toLowerCase(Locale.ROOT);return s.contains("chatgpt")||s.contains("hermes")||s.equals("codex");}
    private boolean unread(JSONObject e){long id=e.optLong("id");return id>readThrough&&!Connection.prefs(this).getStringSet("readAlerts",java.util.Collections.emptySet()).contains(Long.toString(id));}
    private void markAlertRead(JSONObject e){Set<String> ids=new LinkedHashSet<>(Connection.prefs(this).getStringSet("readAlerts",java.util.Collections.emptySet()));ids.add(Long.toString(e.optLong("id")));while(ids.size()>200)ids.remove(ids.iterator().next());Connection.prefs(this).edit().putStringSet("readAlerts",ids).apply();updateInboxBadge();android.app.NotificationManager nm=getSystemService(android.app.NotificationManager.class);if(nm!=null)nm.cancel("alert:"+e.optLong("id"),201);}
    private String alertTimestamp(JSONObject e){return e.optString("source")+" · "+DateFormat.getDateTimeInstance().format(new Date(e.optLong("time")*1000));}
    private void drawAlertDetail(LinearLayout pane){LinearLayout c=card();JSONObject found=null;for(int i=0;i<events.length();i++){JSONObject e=events.optJSONObject(i);if(e!=null&&e.optLong("id")==selectedAlert){found=e;break;}}if(found==null){add(c,text("Select a notification",14,MUTED,true));}else{add(c,text(found.optString("title"),18,TEXT,true));space(c,7);add(c,text(alertTimestamp(found),11,MUTED,false));space(c,10);add(c,text(found.optString("message"),14,TEXT,false));if(found.optString("source").equals("System")){space(c,10);add(c,button("Open system monitor",PANEL,MINT,()->showPage("System")));}}add(pane,c);}
    private void alertDetail(JSONObject e){
        markAlertRead(e);
        if(landscape&&page.equals("Inbox")){selectedAlert=e.optLong("id");render(true);return;}
        new AlertDialog.Builder(this).setTitle(e.optString("title")).setMessage(alertTimestamp(e)+"\n\n"+e.optString("message")).setPositiveButton("Done",(d,w)->render(true)).setOnCancelListener(d->render(true)).show();
    }
    private void windowsList(){String state=windowsInbox.optString("state","loading");if(!online){add(content,text("Windows notifications are hidden while disconnected.",13,MUTED,false));return;}if(!state.equals("allowed")){LinearLayout c=card();add(c,text(state.equals("disabled")?"Windows mirror disabled":state.equals("not_installed")?"Notification bridge not installed":state.equals("stale")?"Notification mirror needs refresh":"Windows notification access unavailable",16,TEXT,true));space(c,6);add(c,text("Install the optional Windows Notification Bridge, grant notification access, and enable mirroring in the tray menu.",13,MUTED,false));add(content,c);return;}JSONArray a=windowsInbox.optJSONArray("items");if(a==null||a.length()==0){add(content,text("No active Windows notifications.",14,MUTED,false));return;}for(int i=0;i<a.length()&&i<windowsLimit;i++){JSONObject n=a.optJSONObject(i);if(n==null)continue;LinearLayout c=card();add(c,text(n.optString("app"),12,MINT,true));space(c,5);add(c,text(n.optString("title"),16,TEXT,true));space(c,5);add(c,text(n.optString("body"),13,MUTED,false));space(c,5);add(c,text(n.optString("time"),11,MUTED,false));add(content,c);space(content,8);}if(a.length()>windowsLimit)add(content,button("Show older notifications",PANEL,MINT,()->{windowsLimit+=35;render(true);}));}
    private void clearInbox(){new AlertDialog.Builder(this).setTitle("Clear notification history?").setMessage("Remove stored DeskLink alerts from the host and all connected phones?").setNegativeButton("Cancel",null).setPositiveButton("Clear",(d,w)->{Connection c=connection;worker.execute(()->{try{c.post("/api/events/clear",new JSONObject().put("confirmed",true));handler.post(()->{events=new JSONArray();selectedAlert=-1;Connection.prefs(this).edit().remove("readAlerts").apply();AlertService.clearAlerts(this);updateInboxBadge();render(true);refresh();});}catch(Exception e){handler.post(()->Toast.makeText(this,Connection.error(e),Toast.LENGTH_LONG).show());}});}).show();}
    private void showEvents(LinearLayout l,int limit){int shown=0;boolean more=false;String previousDay="";for(int i=0;i<events.length();i++){JSONObject e=events.optJSONObject(i);if(e==null||("Shortcuts".equals(e.optString("source"))&&"Shortcut sent".equals(e.optString("title"))))continue;String lev=e.optString("level");if(page.equals("Inbox")&&((inboxSource.equals("AI")&&!aiEvent(e))||(filter.equals("Warnings")&&!lev.equals("warning"))||(filter.equals("Errors")&&!lev.equals("error"))||(filter.equals("Completed")&&!lev.equals("success"))||(filter.equals("Unread")&&!unread(e))||!(e.optString("title")+" "+e.optString("message")+" "+e.optString("source")).toLowerCase(Locale.ROOT).contains(inboxQuery.toLowerCase(Locale.ROOT))))continue;if(shown>=limit){more=true;break;}String day=DateFormat.getDateInstance(DateFormat.MEDIUM).format(new Date(e.optLong("time")*1000));if(page.equals("Inbox")&&!day.equals(previousDay)){previousDay=day;add(l,text(day,12,MUTED,true));space(l,8);}LinearLayout c=card(),r=row(),copy=col(),top=row();int accent=lev.equals("error")?RED:lev.equals("warning")?ORANGE:MINT;r.addView(glyph(lev.equals("error")?"error":lev.equals("warning")?"warning":"bell",accent,19,32));copy.setPadding(dp(10),0,0,0);weighted(top,text((unread(e)?"●  ":"")+e.optString("source"),11,accent,true),5);top.addView(text(DateFormat.getTimeInstance(DateFormat.SHORT).format(new Date(e.optLong("time")*1000)),11,MUTED,false));add(copy,top);space(copy,3);add(copy,text(e.optString("title")+(e.optInt("count",1)>1?"  ×"+e.optInt("count"):""),14,TEXT,true));space(copy,3);add(copy,text(e.optString("message"),12,MUTED,false));weighted(r,copy,0);add(c,r);c.setFocusable(true);c.setClickable(true);c.setOnClickListener(v->alertDetail(e));add(l,c);space(l,5);shown++;}if(shown==0){LinearLayout c=card();add(c,text("You're all caught up.",14,MUTED,false));add(l,c);}if(more&&page.equals("Inbox"))add(l,button("Show older alerts",PANEL,MINT,()->{inboxLimit+=35;render(true);}));}
    private void changeAddress(){if(connection==null)return;LinearLayout box=col();pad(box,18);EditText address=field("Laptop address",connection.address.replace("https://",""),InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);labeledField(box,"New address",address);TextView progress=text("Your existing pairing key and certificate pin will be preserved.",12,MUTED,false);add(box,progress);AlertDialog d=new AlertDialog.Builder(this).setTitle("Change laptop address").setView(box).setNegativeButton("Cancel",null).setPositiveButton("Connect",null).create();d.show();d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{try{Connection previous=connection;Connection next=new Connection(address.getText().toString(),previous.token,previous.fingerprint);d.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(false);progress.setText("Verifying host…");worker.execute(()->{try{JSONObject s=next.get("/api/status");if(!Connection.replace(this,previous,next))throw new IllegalStateException("Pairing changed; retry.");handler.post(()->{if(!Connection.samePair(previous,connection))return;connection=next;status=s;online=true;error="";d.dismiss();refresh();render(true);});}catch(Exception e){handler.post(()->{progress.setText(Connection.error(e));d.getButton(AlertDialog.BUTTON_POSITIVE).setEnabled(true);});}});}catch(Exception e){progress.setText(Connection.error(e));}});}
    private void settings(){LinearLayout connectionPane=content,preferencePane=content;if(landscape){LinearLayout split=row();split.setGravity(Gravity.TOP);connectionPane=col();preferencePane=col();weighted(split,connectionPane,10);weighted(split,preferencePane,0);add(content,split);}section(connectionPane,"Connection","");LinearLayout c=card();infoRow(c,"Host",status==null?"Unknown":status.optString("name","Laptop"));infoRow(c,"Address",connection.address.replace("https://",""));infoRow(c,"Host version",status==null?"—":status.optString("version","—"));infoRow(c,"Connection",online?"Verified TLS":"Reconnecting");space(c,5);add(c,button("Change address",PANEL,MINT,()->changeAddress()));space(c,7);add(c,button("Forget laptop",0xff38272f,RED,()->new AlertDialog.Builder(this).setTitle("Forget laptop?").setMessage("This removes the saved connection from this phone.").setNegativeButton("Cancel",null).setPositiveButton("Forget",(d,w)->{stopService(new Intent(this,AlertService.class));Connection.forget(this);readThrough=0;selectedAlert=-1;if(controlPanel!=null){controlPanel.close();controlPanel=null;}connection=null;status=null;events=new JSONArray();windowsInbox=new JSONObject();online=false;cpuHistory.clear();ramHistory.clear();gpuHistory.clear();historyPoints=new JSONArray();processes=new JSONArray();metricTime=0;overview=true;lastActions=lastEvents=lastWindows=lastForeground="";showPage("Settings");}).show()));add(connectionPane,c);space(connectionPane,12);
        section(preferencePane,"Preferences","");LinearLayout prefs=card();Switch awake=new Switch(this);awake.setMinimumHeight(dp(48));awake.setText("Keep screen awake");awake.setTextColor(TEXT);awake.setChecked(Connection.prefs(this).getBoolean("keepAwake",true));awake.setOnCheckedChangeListener((v,b)->{Connection.prefs(this).edit().putBoolean("keepAwake",b).apply();setAwake();});add(prefs,awake);space(prefs,9);Switch alerts=new Switch(this);alerts.setMinimumHeight(dp(48));alerts.setText("Background alerts");alerts.setTextColor(TEXT);alerts.setChecked(Connection.prefs(this).getBoolean("alerts",false));alerts.setOnCheckedChangeListener((v,b)->{if(!b){stopService(new Intent(this,AlertService.class));Connection.prefs(this).edit().putBoolean("alerts",false).apply();AlertService.clearWindows(this);render(true);}else if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},12);else startAlerts();});add(prefs,alerts);space(prefs,6);add(prefs,text("Receive important laptop alerts when DeskLink is not open.",12,MUTED,false));String[] monitor={"Balanced","Eco","Live"};Spinner monitorMode=spinner(monitor,java.util.Arrays.asList(monitor).indexOf(Connection.prefs(this).getString("monitoring","Balanced")));monitorMode.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onNothingSelected(android.widget.AdapterView<?> a){}public void onItemSelected(android.widget.AdapterView<?> a,View v,int n,long id){Connection.prefs(MainActivity.this).edit().putString("monitoring",monitor[n]).apply();}});space(prefs,12);labeledField(prefs,"Monitoring mode",monitorMode);Switch oled=new Switch(this);oled.setMinimumHeight(dp(48));oled.setText("AMOLED black");oled.setTextColor(TEXT);oled.setChecked(Connection.prefs(this).getBoolean("amoled",false));oled.setOnCheckedChangeListener((v,b)->{Connection.prefs(this).edit().putBoolean("amoled",b).apply();if(controlPanel!=null){controlPanel.close();controlPanel=null;}build();});add(prefs,oled);String[] orientations={"Automatic","Portrait","Landscape"};Spinner orientation=spinner(orientations,find(orientations,Connection.prefs(this).getString("orientation","Automatic")));orientation.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener(){public void onNothingSelected(android.widget.AdapterView<?> v){}public void onItemSelected(android.widget.AdapterView<?> a,View v,int n,long id){String next=orientations[n];if(!next.equals(Connection.prefs(MainActivity.this).getString("orientation","Automatic"))){Connection.prefs(MainActivity.this).edit().putString("orientation",next).apply();applyOrientation();}}});space(prefs,8);labeledField(prefs,"Screen orientation",orientation);add(preferencePane,prefs);space(preferencePane,12);if(hasV3()){section(connectionPane,"Laptop permissions","");LinearLayout permissions=card();for(String k:new String[]{"input","clipboard","files","notifications","context","asus","media","processes"})infoRow(permissions,k.substring(0,1).toUpperCase(Locale.ROOT)+k.substring(1),feature(k)?"Enabled":"Off");add(permissions,text("Change permissions using Configure-DeskLink.cmd or the Windows tray.",12,MUTED,false));add(connectionPane,permissions);space(connectionPane,12);Switch mirror=new Switch(this);mirror.setMinimumHeight(dp(48));mirror.setText("Android alerts for Windows notifications");mirror.setTextColor(TEXT);mirror.setChecked(Connection.prefs(this).getBoolean("mirrorWindows",false));mirror.setEnabled(Connection.prefs(this).getBoolean("alerts",false));mirror.setOnCheckedChangeListener((v,on)->{Connection.prefs(this).edit().putBoolean("mirrorWindows",on).apply();if(!on)AlertService.clearWindows(this);});add(preferencePane,mirror);space(preferencePane,12);}section(preferencePane,"Backup & restore","Layout and profiles only");LinearLayout backups=card();add(backups,button("Export layout",PANEL,MINT,()->backupPicker(true)));space(backups,7);add(backups,button("Restore layout",PANEL,TEXT,()->backupPicker(false)));add(preferencePane,backups);space(preferencePane,12);add(preferencePane,text("DeskLink 0.10.1 · Local and encrypted",12,MUTED,false));}
    private void backupPicker(boolean export){Intent i=new Intent(export?Intent.ACTION_CREATE_DOCUMENT:Intent.ACTION_OPEN_DOCUMENT).setType("application/json").addCategory(Intent.CATEGORY_OPENABLE);if(export)i.putExtra(Intent.EXTRA_TITLE,"desklink-layout.json");startActivityForResult(i,export?3401:3402);}
    private JSONObject layoutBackup()throws Exception{android.content.SharedPreferences p=Connection.prefs(this);JSONObject j=new JSONObject().put("format","desklink-layout-v1").put("homeLayout",String.join(",",layoutOrder())).put("gridDensity",p.getInt("gridDensity",0)).put("profile",profile()).put("amoled",p.getBoolean("amoled",false)).put("deskDisplay",p.getBoolean("deskDisplay",false)).put("monitoring",p.getString("monitoring","Balanced"));for(String profile:new String[]{"General","Coding","Gaming","Study"})if(p.contains("pins."+profile))j.put("pins."+profile,p.getString("pins."+profile,""));if(!j.has("pins.General")&&p.contains("favorites"))j.put("pins.General",String.join(",",p.getStringSet("favorites",new LinkedHashSet<>())));return j;}
    private void backupResult(int request,int result,Intent data){if(result!=RESULT_OK||data==null||data.getData()==null)return;android.net.Uri uri=data.getData();worker.execute(()->{try{if(request==3401){try(java.io.OutputStream out=getContentResolver().openOutputStream(uri,"w")){if(out==null)throw new java.io.IOException("Cannot write file");out.write(layoutBackup().toString(2).getBytes(java.nio.charset.StandardCharsets.UTF_8));}handler.post(()->new AlertDialog.Builder(this).setMessage("Layout backup saved without pairing credentials or permissions.").setPositiveButton("OK",null).show());}else{JSONObject j;try(java.io.InputStream in=getContentResolver().openInputStream(uri);java.io.ByteArrayOutputStream out=new java.io.ByteArrayOutputStream()){if(in==null)throw new java.io.IOException("Cannot open backup");Connection.copy(in,out,65536,null);j=new JSONObject(out.toString("UTF-8"));}if(!j.optString("format").equals("desklink-layout-v1"))throw new IllegalArgumentException("Not a DeskLink layout backup");handler.post(()->new AlertDialog.Builder(this).setTitle("Restore layout?").setMessage("Replace dashboard layout, profiles and appearance. Pairing credentials and Windows permissions will not change.").setNegativeButton("Cancel",null).setPositiveButton("Restore",(d,w)->restoreLayout(j)).show());}}catch(Exception e){handler.post(()->new AlertDialog.Builder(this).setMessage(Connection.error(e)).setPositiveButton("OK",null).show());}});}
    private void restoreLayout(JSONObject j){android.content.SharedPreferences.Editor e=Connection.prefs(this).edit();String order=j.optString("homeLayout","system,quick,context,alerts");Set<String> validOrder=new LinkedHashSet<>();for(String id:order.split(","))if(java.util.Arrays.asList("system","quick","context","alerts").contains(id))validOrder.add(id);e.putString("homeLayout",String.join(",",validOrder)).putInt("gridDensity",Math.max(0,Math.min(4,j.optInt("gridDensity")))).putBoolean("amoled",j.optBoolean("amoled")).putBoolean("deskDisplay",j.optBoolean("deskDisplay"));String profile=j.optString("profile","General"),monitor=j.optString("monitoring","Balanced");if(java.util.Arrays.asList("General","Coding","Gaming","Study").contains(profile))e.putString("profile",profile);if(java.util.Arrays.asList("Balanced","Eco","Live").contains(monitor))e.putString("monitoring",monitor);for(String p:new String[]{"General","Coding","Gaming","Study"}){String key="pins."+p;if(j.has(key)){Set<String> ids=new LinkedHashSet<>();for(String id:j.optString(key).split(","))if(id.matches("[A-Za-z0-9_-]{1,64}")&&ids.size()<114)ids.add(id);e.putString(key,String.join(",",ids));}}e.apply();if(controlPanel!=null){controlPanel.close();controlPanel=null;}build();}
    private void startAlerts(){try{Connection.prefs(this).edit().putBoolean("alerts",true).apply();startForegroundService(new Intent(this,AlertService.class));render(true);}catch(Exception e){Connection.prefs(this).edit().putBoolean("alerts",false).apply();render(true);Toast.makeText(this,Connection.error(e),Toast.LENGTH_LONG).show();}}
    @Override public void onRequestPermissionsResult(int request,String[] p,int[] results){super.onRequestPermissionsResult(request,p,results);if(request==12){if(results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED)startAlerts();else render(true);}}
}
