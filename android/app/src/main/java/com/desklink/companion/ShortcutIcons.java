package com.desklink.companion;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Base64;
import android.util.LruCache;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.ImageView;
import org.json.JSONObject;
import java.io.*;
import java.lang.ref.WeakReference;
import java.net.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.*;
import java.util.regex.*;
import javax.net.ssl.HttpsURLConnection;

/** Lazy, bounded icon retrieval. Windows receives only saved action IDs.
 * Website requests use ordinary HTTPS (never the paired connection or credentials). */
final class ShortcutIcons {
    private static final int LIMIT=256*1024, SIZE=128;
    private final ExecutorService pool=new ThreadPoolExecutor(2,2,15,TimeUnit.SECONDS,new ArrayBlockingQueue<>(32),new ThreadPoolExecutor.AbortPolicy());
    private final LruCache<String,Bitmap> memory=new LruCache<String,Bitmap>(2*1024*1024){@Override protected int sizeOf(String key,Bitmap value){return value.getByteCount();}};
    private final Map<String,List<WeakReference<ImageView>>> waiting=new HashMap<>();
    private final LruCache<String,Long> failed=new LruCache<>(128);
    private boolean closed;
    static boolean automatic(JSONObject action){
        JSONObject editor=action.optJSONObject("editor");if(editor==null)return false;
        String type=editor.optString("type"),icon=action.optString("icon","app");if(!type.equals("app")&&!type.equals("website"))return false;
        return action.optBoolean("auto_icon",icon.equals("app")||icon.equals("globe"));
    }
    View view(Context context,Connection connection,JSONObject action,String glyph,int accent,int size){
        String id=action.optString("id");
        View fallback=LauncherIcon.create(context,action,glyph,accent,size);
        if(!automatic(action)&&!id.equals("vscode"))return fallback;
        JSONObject editor=action.optJSONObject("editor");
        boolean site=editor!=null&&editor.optString("type").equals("website");
        URI origin=site?origin(editor.optString("target")):null;
        if((site&&origin==null)||(!site&&connection==null))return fallback;
        String key=hash(site?"site:"+origin:"app:"+connection.fingerprint+":"+id+":"+(editor==null?"":editor.toString()));
        if(key==null)return fallback;
        FrameLayout frame=new FrameLayout(context);frame.addView(fallback,new FrameLayout.LayoutParams(-1,-1));
        ImageView image=new ImageView(context);image.setScaleType(ImageView.ScaleType.FIT_CENTER);image.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);image.setPadding(1,1,1,1);frame.addView(image,new FrameLayout.LayoutParams(-1,-1));
        Bitmap cached=memory.get(key);if(cached!=null){image.setImageBitmap(cached);fallback.setVisibility(View.GONE);return frame;}
        image.setVisibility(View.GONE);
        Long retry=failed.get(key);if(closed||retry!=null&&android.os.SystemClock.elapsedRealtime()<retry)return frame;
        List<WeakReference<ImageView>> watchers=waiting.get(key);if(watchers!=null){if(watchers.size()<24)watchers.add(new WeakReference<>(image));return frame;}
        watchers=new ArrayList<>();watchers.add(new WeakReference<>(image));waiting.put(key,watchers);
        Context app=context.getApplicationContext();
        try{pool.execute(()->{Bitmap bitmap=null;try{
            File dir=new File(app.getCacheDir(),"shortcut-icons-v1"),file=new File(dir,key+".png");
            if(file.isFile()&&file.length()<=LIMIT&&System.currentTimeMillis()-file.lastModified()<7L*24*60*60*1000)bitmap=decode(readFile(file));
            if(bitmap==null){byte[] bytes;
                if(site)bytes=website(origin);
                else {String raw=connection.get("/api/shortcut-icon?id="+URLEncoder.encode(id,"UTF-8")).optString("png","");bytes=raw.length()<=LIMIT*2?Base64.decode(raw,Base64.DEFAULT):null;}
                bitmap=decode(bytes);if(bitmap!=null)persist(dir,file,bitmap);
            }
        }catch(Exception ignored){}
        Bitmap result=bitmap;new android.os.Handler(android.os.Looper.getMainLooper()).post(()->{List<WeakReference<ImageView>> list=waiting.remove(key);if(closed)return;if(result==null){failed.put(key,android.os.SystemClock.elapsedRealtime()+300000);return;}memory.put(key,result);if(list!=null)for(WeakReference<ImageView> ref:list){ImageView target=ref.get();if(target!=null){target.setImageBitmap(result);target.setVisibility(View.VISIBLE);if(target.getParent() instanceof FrameLayout)((FrameLayout)target.getParent()).getChildAt(0).setVisibility(View.GONE);}}});});}
        catch(RejectedExecutionException e){waiting.remove(key);}
        return frame;
    }
    void close(){closed=true;pool.shutdownNow();waiting.clear();memory.evictAll();}
    private static String hash(String value){try{byte[] digest=MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));StringBuilder s=new StringBuilder();for(byte b:digest)s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();}catch(Exception e){return null;}}
    private static URI origin(String target){try{URI u=new URI(target);if(!("https".equalsIgnoreCase(u.getScheme())||"http".equalsIgnoreCase(u.getScheme()))||u.getHost()==null||u.getUserInfo()!=null)return null;return new URI("https",null,u.getHost().toLowerCase(Locale.ROOT),u.getPort()==80?-1:u.getPort(),"/",null,null);}catch(Exception e){return null;}}
    private static boolean sameOrigin(URI a,URI b){return "https".equalsIgnoreCase(b.getScheme())&&b.getHost()!=null&&a.getHost().equalsIgnoreCase(b.getHost())&&(a.getPort()==-1?443:a.getPort())==(b.getPort()==-1?443:b.getPort())&&b.getUserInfo()==null;}
    private static byte[] read(InputStream in,int max)throws IOException{try(InputStream stream=in;ByteArrayOutputStream out=new ByteArrayOutputStream()){byte[] buf=new byte[4096];int n,total=0;while((n=stream.read(buf))!=-1){total+=n;if(total>max)throw new IOException("Icon response too large");out.write(buf,0,n);}return out.toByteArray();}}
    private static byte[] readFile(File file)throws IOException{return read(new FileInputStream(file),LIMIT);}
    private static byte[] fetch(URI start,URI site,int max)throws Exception{URI url=start;for(int i=0;i<3;i++){
        if(!sameOrigin(site,url))return null;
        HttpsURLConnection c=(HttpsURLConnection)url.toURL().openConnection();try{c.setConnectTimeout(2500);c.setReadTimeout(3000);c.setInstanceFollowRedirects(false);c.setUseCaches(false);c.setRequestProperty("Accept","image/*,text/html;q=0.5");int code=c.getResponseCode();if(code>=300&&code<400){String location=c.getHeaderField("Location");if(location==null)return null;url=url.resolve(location);continue;}if(code!=200||c.getContentLength()>max)return null;return read(c.getInputStream(),max);}finally{c.disconnect();}
    }return null;}
    private static final Pattern LINK=Pattern.compile("<link\\b[^>]{0,2048}>",Pattern.CASE_INSENSITIVE);
    private static final Pattern ATTR=Pattern.compile("([a-zA-Z:_-]+)\\s*=\\s*(?:\"([^\"]*)\"|'([^']*)'|([^\\s>]+))");
    private static byte[] website(URI site){
        // Prefer explicitly advertised icons (PNG/WebP etc.), then /favicon.ico.
        try{byte[] page=fetch(site,site,128*1024);if(page!=null){Matcher links=LINK.matcher(new String(page,StandardCharsets.UTF_8));int tries=0;while(links.find()&&tries<4){Map<String,String> attrs=new HashMap<>();Matcher a=ATTR.matcher(links.group());while(a.find())attrs.put(a.group(1).toLowerCase(Locale.ROOT),a.group(2)!=null?a.group(2):a.group(3)!=null?a.group(3):a.group(4));String rel=attrs.getOrDefault("rel","").toLowerCase(Locale.ROOT),href=attrs.get("href");if(href==null||!(rel.matches(".*\\bicon\\b.*")||rel.contains("apple-touch-icon")))continue;URI icon=site.resolve(href.replace("&amp;","&"));if(!sameOrigin(site,icon)||icon.getPath().toLowerCase(Locale.ROOT).endsWith(".svg"))continue;tries++;try{byte[] data=fetch(icon,site,LIMIT);Bitmap test=decode(data);if(test!=null){test.recycle();return data;}}catch(Exception ignored){}}}}catch(Exception ignored){}
        try{return fetch(site.resolve("/favicon.ico"),site,LIMIT);}catch(Exception e){return null;}
    }
    private static Bitmap decode(byte[] data){if(data==null||data.length<8||data.length>LIMIT)return null;try{
        BitmapFactory.Options bounds=new BitmapFactory.Options();bounds.inJustDecodeBounds=true;BitmapFactory.decodeByteArray(data,0,data.length,bounds);
        Bitmap bitmap=null;if(bounds.outWidth>0&&bounds.outHeight>0&&bounds.outWidth<=4096&&bounds.outHeight<=4096){BitmapFactory.Options opt=new BitmapFactory.Options();opt.inSampleSize=1;while(Math.max(bounds.outWidth,bounds.outHeight)/opt.inSampleSize>SIZE*2)opt.inSampleSize*=2;bitmap=BitmapFactory.decodeByteArray(data,0,data.length,opt);}
        else bitmap=ico(data);
        if(bitmap!=null&&Math.max(bitmap.getWidth(),bitmap.getHeight())>SIZE){float scale=(float)SIZE/Math.max(bitmap.getWidth(),bitmap.getHeight());Bitmap scaled=Bitmap.createScaledBitmap(bitmap,Math.max(1,Math.round(bitmap.getWidth()*scale)),Math.max(1,Math.round(bitmap.getHeight()*scale)),true);if(scaled!=bitmap)bitmap.recycle();bitmap=scaled;}
        return bitmap;
    }catch(Exception e){return null;}}
    private static Bitmap ico(byte[] data){
        if(data.length<22||data[0]!=0||data[1]!=0||data[2]!=1||data[3]!=0)return null;ByteBuffer b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);int count=Math.min(b.getShort(4)&65535,32),best=-1,bestSize=0;
        for(int i=0;i<count&&6+16*(i+1)<=data.length;i++){int p=6+i*16,w=data[p]&255,h=data[p+1]&255;if(w==0)w=256;if(h==0)h=256;int n=b.getInt(p+8),o=b.getInt(p+12);if(n<8||o<0||o>data.length-n)continue;int size=Math.min(w,h);if(size>bestSize){best=p;bestSize=size;}}
        if(best<0)return null;int n=b.getInt(best+8),o=b.getInt(best+12);if(data[o]==(byte)0x89&&data[o+1]==80)return decode(Arrays.copyOfRange(data,o,o+n));
        if(n<40||b.getInt(o)<40)return null;int header=b.getInt(o),w=b.getInt(o+4),h=b.getInt(o+8)/2,depth=b.getShort(o+14)&65535;
        if(w<1||h<1||w>256||h>256||depth!=32||b.getInt(o+16)!=0||header>n||w*h*4>n-header)return null;
        int[] pixels=new int[w*h];int base=o+header;boolean alpha=false;for(int y=0;y<h;y++)for(int x=0;x<w;x++){int color=b.getInt(base+((h-1-y)*w+x)*4);pixels[y*w+x]=color;if((color>>>24)!=0)alpha=true;}
        if(!alpha){int mask=base+w*h*4,stride=((w+31)/32)*4;for(int y=0;y<h;y++)for(int x=0;x<w;x++){boolean transparent=mask+stride*h<=o+n&&(data[mask+(h-1-y)*stride+x/8]&(128>>(x%8)))!=0;if(!transparent)pixels[y*w+x]|=0xff000000;}}
        return Bitmap.createBitmap(pixels,w,h,Bitmap.Config.ARGB_8888);
    }
    private static synchronized void persist(File dir,File file,Bitmap image){try{if(!dir.isDirectory()&&!dir.mkdirs())return;try(FileOutputStream out=new FileOutputStream(file)){image.compress(Bitmap.CompressFormat.PNG,100,out);}File[] files=dir.listFiles();if(files==null)return;Arrays.sort(files,Comparator.comparingLong(File::lastModified));long bytes=0;for(File f:files)bytes+=f.length();for(int i=0;i<files.length&&(files.length-i>120||bytes>8*1024*1024);i++){long n=files[i].length();if(files[i].delete())bytes-=n;}}catch(IOException ignored){}}
}
