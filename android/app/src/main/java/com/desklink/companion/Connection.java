package com.desklink.companion;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.URL;
import java.net.URI;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.X509TrustManager;

final class Connection {
    final String address, token, fingerprint;
    private static final String ALIAS="desklink.credentials.v1";
    Connection(String address,String token,String fingerprint) throws Exception {
        String raw=address.trim();
        if(!raw.startsWith("https://")) raw="https://"+raw;
        URI uri=new URI(raw);
        if(!"https".equals(uri.getScheme()) || uri.getHost()==null || uri.getUserInfo()!=null || uri.getQuery()!=null || uri.getFragment()!=null || !(uri.getPath().isEmpty()||uri.getPath().equals("/"))) throw new IllegalArgumentException("Enter the host address and port, e.g. 192.168.1.10:8765");
        if(uri.getPort()>65535 || uri.getPort()==0) throw new IllegalArgumentException("Invalid port");
        this.address="https://"+uri.getHost()+":"+(uri.getPort()==-1?8765:uri.getPort());
        this.token=token.trim();this.fingerprint=fingerprint.replace(":","").replaceAll("\\s","").toLowerCase(Locale.ROOT);
        if(this.token.length()<32 || !this.token.matches("[A-Za-z0-9_-]+")) throw new IllegalArgumentException("Enter the complete pairing key from the laptop.");
        if(!this.fingerprint.matches("[0-9a-f]{64}")) throw new IllegalArgumentException("Enter the full SHA-256 certificate fingerprint.");
    }
    static SharedPreferences prefs(Context ctx){return ctx.getSharedPreferences("desklink",Context.MODE_PRIVATE);}
    static SecretKey key() throws Exception {
        KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);
        if(!ks.containsAlias(ALIAS)){
            KeyGenerator gen=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
            gen.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());gen.generateKey();
        }
        return (SecretKey)ks.getKey(ALIAS,null);
    }
    private static Connection cached;
    private static String cachedBlob;
    synchronized static boolean samePair(Connection a,Connection b){return a!=null&&b!=null&&a.token.equals(b.token)&&a.fingerprint.equals(b.fingerprint);}
    static synchronized boolean replace(Context ctx,Connection old,Connection next)throws Exception {Connection current=load(ctx);if(!samePair(current,old)||!current.address.equals(old.address))return false;next.save(ctx);return true;}
    void save(Context ctx) throws Exception { synchronized(Connection.class){
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.ENCRYPT_MODE,key());
        String json=new JSONObject().put("address",address).put("token",token).put("pin",fingerprint).toString();
        String blob=Base64.encodeToString(cipher.doFinal(json.getBytes(StandardCharsets.UTF_8)),Base64.NO_WRAP);
        prefs(ctx).edit().putString("iv",Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP)).putString("credentials",blob).apply();cached=this;cachedBlob=blob;
    }}
    static synchronized Connection load(Context ctx){
        try{
            SharedPreferences p=prefs(ctx);String iv=p.getString("iv",null),data=p.getString("credentials",null);if(iv==null||data==null){cached=null;cachedBlob=null;return null;}if(data.equals(cachedBlob)&&cached!=null)return cached;
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,Base64.decode(iv,Base64.NO_WRAP)));
            JSONObject j=new JSONObject(new String(cipher.doFinal(Base64.decode(data,Base64.NO_WRAP)),StandardCharsets.UTF_8));
            cached=new Connection(j.getString("address"),j.getString("token"),j.getString("pin"));cachedBlob=data;return cached;
        }catch(Exception e){return null;}
    }
    static synchronized void forget(Context ctx){cached=null;cachedBlob=null;prefs(ctx).edit().remove("iv").remove("credentials").remove("lastEvent").remove("readThrough").remove("readAlerts").remove("alerts").remove("favorites").remove("pins.General").remove("pins.Coding").remove("pins.Gaming").remove("pins.Study").remove("windowsIds").remove("windowsBaseline").remove("mirrorWindows").apply();AlertService.clearCopied(ctx);}
    private static String hex(byte[] bytes){StringBuilder out=new StringBuilder();for(byte b:bytes){out.append(Character.forDigit((b>>4)&15,16));out.append(Character.forDigit(b&15,16));}return out.toString();}
    JSONObject get(String path) throws Exception {return request(path,null);}
    JSONObject post(String path,JSONObject data) throws Exception {return request(path,data);}
    private SSLContext cachedSsl;
    private synchronized SSLContext tls() throws Exception {
        if(cachedSsl!=null)return cachedSsl;
        X509TrustManager trust=new X509TrustManager(){
            public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            public void checkClientTrusted(X509Certificate[] chain,String auth) throws CertificateException {throw new CertificateException("Client certificate not supported");}
            public void checkServerTrusted(X509Certificate[] chain,String auth) throws CertificateException {
                try{if(chain==null||chain.length==0)throw new CertificateException("No host certificate");chain[0].checkValidity();String actual=hex(MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded()));
                    if(!MessageDigest.isEqual(actual.getBytes(StandardCharsets.US_ASCII),fingerprint.getBytes(StandardCharsets.US_ASCII)))throw new CertificateException("Host certificate fingerprint mismatch. Verify the laptop fingerprint before reconnecting.");
                }catch(CertificateException e){throw e;}catch(Exception e){throw new CertificateException(e);}
            }
        };
        SSLContext ssl=SSLContext.getInstance("TLS");ssl.init(null,new X509TrustManager[]{trust},null);cachedSsl=ssl;return ssl;
    }
    HttpsURLConnection open(String path,int timeout) throws Exception {
        if(!path.startsWith("/api/"))throw new IllegalArgumentException("Invalid API path");
        HttpsURLConnection conn=(HttpsURLConnection)new URL(address+path).openConnection();
        // Host identity is verified by an explicitly paired certificate pin, not a public CA/DNS name.
        conn.setSSLSocketFactory(tls().getSocketFactory());conn.setHostnameVerifier((host,session)->host.equalsIgnoreCase(URI.create(address).getHost()));
        conn.setInstanceFollowRedirects(false);conn.setConnectTimeout(3500);conn.setReadTimeout(timeout);conn.setRequestProperty("Authorization","Bearer "+token);conn.setRequestProperty("Accept","application/json");return conn;
    }
    static final class HttpError extends Exception {final int status;HttpError(int status,String message){super(message);this.status=status;}}
    private JSONObject request(String path,JSONObject data) throws Exception {
        HttpsURLConnection conn=open(path,path.equals("/api/asus")?15000:path.contains("fresh=1")||path.startsWith("/api/shortcut-icon?")?8000:4500);
        try{
            if(data!=null){byte[] payload=data.toString().getBytes(StandardCharsets.UTF_8);conn.setRequestMethod("POST");conn.setDoOutput(true);conn.setRequestProperty("Content-Type","application/json");conn.setFixedLengthStreamingMode(payload.length);try(java.io.OutputStream out=conn.getOutputStream()){out.write(payload);}}
            int status=conn.getResponseCode();InputStream input=status>=400?conn.getErrorStream():conn.getInputStream();ByteArrayOutputStream buf=new ByteArrayOutputStream();
            if(input!=null){try(InputStream in=input){byte[] chunk=new byte[4096];int n,total=0;while((n=in.read(chunk))!=-1){total+=n;if(total>8*1024*1024)throw new IllegalStateException("Host response too large");buf.write(chunk,0,n);}}}
            JSONObject result=new JSONObject(new String(buf.toByteArray(),StandardCharsets.UTF_8));
            if(status<200||status>=300)throw new HttpError(status,result.optString("message",result.optString("error","Request failed: "+status)));
            return result;
        }finally{conn.disconnect();}
    }
    static final long MAX_FILE=256L*1024*1024;
    interface TransferProgress {void update(long done,long total);}
    static final class TransferCancel {
        volatile boolean cancelled=false;volatile HttpsURLConnection active;
        void check() throws java.io.InterruptedIOException {if(cancelled||Thread.currentThread().isInterrupted())throw new java.io.InterruptedIOException("Transfer cancelled");}
        void attach(HttpsURLConnection conn)throws java.io.InterruptedIOException{active=conn;check();}
        void cancel(){cancelled=true;HttpsURLConnection c=active;if(c!=null)new Thread(c::disconnect,"desklink-cancel").start();}
    }
    JSONObject upload(String name,java.io.File file,TransferProgress progress,TransferCancel cancel) throws Exception {
        long length=file.length();if(length>MAX_FILE)throw new IllegalArgumentException("File is too large (256 MiB limit)");
        HttpsURLConnection c=open("/api/files/upload?name="+java.net.URLEncoder.encode(name,"UTF-8"),30000);c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Content-Type","application/octet-stream");c.setFixedLengthStreamingMode(length);
        try{cancel.attach(c);try(java.io.InputStream in=new java.io.FileInputStream(file);java.io.OutputStream out=c.getOutputStream()){copy(in,out,length,progress,cancel);}cancel.check();int status=c.getResponseCode();if(status!=200)throw new IllegalStateException("Upload rejected: HTTP "+status);try(InputStream in=c.getInputStream()){ByteArrayOutputStream b=new ByteArrayOutputStream();copy(in,b,65536,null);return new JSONObject(new String(b.toByteArray(),StandardCharsets.UTF_8));}}finally{c.disconnect();}
    }
    void download(String name,java.io.OutputStream out,TransferProgress progress,TransferCancel cancel) throws Exception {
        HttpsURLConnection c=open("/api/files/download?name="+java.net.URLEncoder.encode(name,"UTF-8"),30000);
        try{cancel.attach(c);int status=c.getResponseCode();if(status!=200)throw new IllegalStateException("Download rejected: HTTP "+status);long length=c.getContentLengthLong();if(length<0||length>MAX_FILE)throw new IllegalStateException("Invalid file length");try(InputStream in=c.getInputStream()){long done=copy(in,out,length,progress,cancel);if(done!=length)throw new java.io.IOException("Download interrupted");}}finally{c.disconnect();}
    }
    static long copy(InputStream in,java.io.OutputStream out,long limit,TransferProgress progress)throws Exception{return copy(in,out,limit,progress,null);}
    static long copy(InputStream in,java.io.OutputStream out,long limit,TransferProgress progress,TransferCancel cancel)throws Exception {byte[] buffer=new byte[65536];long done=0,last=0,reportTime=0;int n;while((n=in.read(buffer))!=-1){if(cancel!=null)cancel.check();if(Thread.currentThread().isInterrupted())throw new java.io.InterruptedIOException("Transfer cancelled");done+=n;if(done>limit)throw new java.io.IOException("Transfer length limit exceeded");out.write(buffer,0,n);if(progress!=null&&(done==limit||done-last>=262144&&android.os.SystemClock.elapsedRealtime()-reportTime>=150)){progress.update(done,limit);last=done;reportTime=android.os.SystemClock.elapsedRealtime();}}if(cancel!=null)cancel.check();return done;}
    static String error(Exception e){String s=e.getMessage();return s==null?e.getClass().getSimpleName():s;}
}
