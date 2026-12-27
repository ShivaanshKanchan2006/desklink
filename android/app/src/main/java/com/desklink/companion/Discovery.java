package com.desklink.companion;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.*;
import org.json.JSONObject;

final class Discovery {
    static final class Host {final String name,address,pin;Host(String n,String a,String p){name=n;address=a;pin=p;}public String toString(){return name+"  ·  "+address;}}
    static List<Host> find() throws Exception {
        byte[] random=new byte[16];new SecureRandom().nextBytes(random);StringBuilder b=new StringBuilder();for(byte v:random)b.append(String.format(Locale.ROOT,"%02x",v&255));String nonce=b.toString();
        byte[] request=new JSONObject().put("type","desklink-discover-v1").put("nonce",nonce).toString().getBytes(StandardCharsets.UTF_8);Map<String,Host> hosts=new LinkedHashMap<>();
        try(DatagramSocket socket=new DatagramSocket()){
            socket.setBroadcast(true);Set<InetAddress> targets=new LinkedHashSet<>();targets.add(InetAddress.getByName("255.255.255.255"));
            Enumeration<NetworkInterface> interfaces=NetworkInterface.getNetworkInterfaces();while(interfaces!=null&&interfaces.hasMoreElements()){NetworkInterface n=interfaces.nextElement();if(!n.isUp()||n.isLoopback())continue;for(InterfaceAddress addr:n.getInterfaceAddresses())if(addr.getBroadcast()!=null)targets.add(addr.getBroadcast());}
            for(InetAddress target:targets)try{socket.send(new DatagramPacket(request,request.length,target,8766));}catch(Exception ignored){}
            long end=android.os.SystemClock.elapsedRealtime()+1350;byte[] data=new byte[1024];
            while(android.os.SystemClock.elapsedRealtime()<end){socket.setSoTimeout((int)Math.max(1,end-android.os.SystemClock.elapsedRealtime()));DatagramPacket packet=new DatagramPacket(data,data.length);try{socket.receive(packet);}catch(SocketTimeoutException e){break;}
                try{JSONObject j=new JSONObject(new String(packet.getData(),0,packet.getLength(),StandardCharsets.UTF_8));if(!"desklink-host-v1".equals(j.optString("type"))||!nonce.equals(j.optString("nonce")))continue;String pin=j.optString("pin");int port=j.optInt("port");if(!pin.matches("[0-9a-f]{64}")||port<1||port>65535||!(packet.getAddress() instanceof Inet4Address))continue;String address=packet.getAddress().getHostAddress()+":"+port;if(hosts.size()<32)hosts.put(address,new Host(j.optString("name","DeskLink"),address,pin));}catch(Exception ignored){}
            }
        }return new ArrayList<>(hosts.values());
    }
    static Connection reconnect(Connection old) throws Exception {int attempts=0;for(Host h:find())if(h.pin.equals(old.fingerprint)&&!old.address.equals("https://"+h.address)&&attempts++<3){try{Connection next=new Connection(h.address,old.token,old.fingerprint);next.get("/api/status");return next;}catch(Exception ignored){}}return null;}
}
