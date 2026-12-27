"""Hybrid GPU and thermal telemetry. Every unavailable value stays null."""
from __future__ import annotations
import collections, csv, ctypes, json, logging, math, os, re, shutil, subprocess, time, uuid
from pathlib import Path
from asus import AsusReader
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler

LOG=logging.getLogger('desklink.hardware')
MIB=1024*1024
WIN=os.name=='nt'
LUID_RE=re.compile(r'luid_0x([a-f0-9]+)_0x([a-f0-9]+)',re.I)
ENGINE_RE=re.compile(r'phys_(\d+)_eng_(\d+)',re.I)

def number(value):
    try:
        n=float(str(value).strip().replace(',','.'))
        return n if math.isfinite(n) and n>=0 else None
    except (TypeError,ValueError):return None

def luid_key(high,low):return '%08x:%08x'%(int(high)&0xffffffff,int(low)&0xffffffff)
def extract_luid(s):
    m=LUID_RE.search(str(s));return luid_key(int(m[1],16),int(m[2],16)) if m else None

def engine_load(rows):
    """Sum processes sharing one engine; take the busiest engine for each adapter."""
    engines=collections.defaultdict(float)
    for row in rows:
        name=str(row.get('Name',''));luid=extract_luid(name);eng=ENGINE_RE.search(name);util=number(row.get('UtilizationPercentage'))
        if luid and eng and util is not None:engines[(luid,eng[1],eng[2])]+=util
    output={}
    for (luid,_,_),value in engines.items():output[luid]=max(output.get(luid,0),min(100,value))
    return output

def adapter_memory(rows):
    out={}
    for row in rows:
        key=extract_luid(row.get('Name',''))
        if not key:continue
        # Adapter instances are usually one per LUID. Multiple physical instances are summed.
        d=out.setdefault(key,{'used_mib':None,'shared_used_mib':None})
        for src,dst in [('DedicatedUsage','used_mib'),('SharedUsage','shared_used_mib')]:
            value=number(row.get(src))
            if value is not None:d[dst]=(d[dst] or 0)+value/MIB
    return out

def dxgi_adapters():
    if not WIN:return []
    from ctypes import wintypes as w
    class GUID(ctypes.Structure):_fields_=[('data',ctypes.c_ubyte*16)]
    class LUID(ctypes.Structure):_fields_=[('LowPart',w.DWORD),('HighPart',w.LONG)]
    class DESC(ctypes.Structure):
        _fields_=[('Description',w.WCHAR*128),('VendorId',w.UINT),('DeviceId',w.UINT),('SubSysId',w.UINT),('Revision',w.UINT),('DedicatedVideoMemory',ctypes.c_size_t),('DedicatedSystemMemory',ctypes.c_size_t),('SharedSystemMemory',ctypes.c_size_t),('AdapterLuid',LUID),('Flags',w.UINT)]
    def method(ptr,idx,result,*params):
        vtable=ctypes.cast(ptr,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(result,ctypes.c_void_p,*params)(vtable[idx])
    dll=ctypes.WinDLL('dxgi.dll');create=dll.CreateDXGIFactory1;create.argtypes=[ctypes.POINTER(GUID),ctypes.POINTER(ctypes.c_void_p)];create.restype=ctypes.c_long
    iid=GUID.from_buffer_copy(uuid.UUID('770aae78-f26f-4dba-a829-253c83d1b387').bytes_le);factory=ctypes.c_void_p()
    if create(ctypes.byref(iid),ctypes.byref(factory))<0:return []
    results=[]
    try:
        enum=method(factory,12,ctypes.c_long,w.UINT,ctypes.POINTER(ctypes.c_void_p))
        for index in range(32):
            adapter=ctypes.c_void_p();hr=enum(factory,index,ctypes.byref(adapter))
            if hr<0:break
            try:
                desc=DESC();get=method(adapter,10,ctypes.c_long,ctypes.POINTER(DESC))
                if get(adapter,ctypes.byref(desc))<0 or desc.Flags&2:continue
                if not desc.Description.strip():continue
                key=luid_key(desc.AdapterLuid.HighPart,desc.AdapterLuid.LowPart)
                vendor={0x8086:'Intel',0x10de:'NVIDIA',0x1002:'AMD'}.get(desc.VendorId,'Other')
                # DXGI does not expose an exact UMA flag here; categorize typical Intel integrated devices by name.
                name=desc.Description;low=name.lower();integrated=(vendor=='Intel' and 'arc' not in low) or (vendor=='AMD' and ('radeon(tm) graphics' in low or 'radeon graphics' in low))
                results.append({'id':key,'name':name,'vendor':vendor,'kind':'integrated' if integrated else ('discrete' if vendor=='NVIDIA' or desc.DedicatedVideoMemory>=2*1024**3 else 'unknown'), 'usage':None,'temp':None,'used_mib':None,'total_mib':desc.DedicatedVideoMemory/MIB,'shared_used_mib':None,'shared_total_mib':desc.SharedSystemMemory/MIB,'source':'DXGI'})
            finally:method(adapter,2,w.ULONG)(adapter)
    finally:method(factory,2,w.ULONG)(factory)
    return results

def inventory_adapter(item):
    """Physical PCI display device, even if the driver is disabled."""
    name=str(item.get('Name') or '').strip()
    pnp=str(item.get('PNPDeviceID') or '').upper()
    if not name or not pnp.startswith('PCI\\'):return None
    vendor=next((v for pci,v in [('VEN_10DE','NVIDIA'),('VEN_8086','Intel'),('VEN_1002','AMD')] if pci in pnp),None)
    if vendor is None:return None
    # Do not expose the full PnP instance ID to the paired client.
    import hashlib
    key='inventory-'+hashlib.sha256(pnp.encode()).hexdigest()[:16]
    kind='integrated' if vendor=='Intel' and 'arc' not in name.lower() else 'discrete' if vendor=='NVIDIA' else 'unknown'
    status=item.get('ConfigManagerErrorCode')
    source='Windows inventory (disabled)' if status==22 else 'Installed display driver (no live counters)' if item.get('driver_only') else 'Windows inventory (no live counters)'
    return {'id':key,'name':name,'vendor':vendor,'kind':kind,'source':source,'usage':None,'temp':None,'used_mib':None,'total_mib':None,'shared_used_mib':None,'shared_total_mib':None}

def merge_inventory(adapters, rows, previous=()):
    """Supplement DXGI rather than treating one visible GPU as complete inventory."""
    def norm(name):return re.sub(r'[^a-z0-9]','',name.lower().replace('(r)','').replace('(tm)',''))
    def found(a):
        return any(x.get('id')==a.get('id') or x.get('vendor')==a.get('vendor') and norm(x.get('name',''))==norm(a.get('name','')) for x in adapters)
    for row in rows:
        a=inventory_adapter(row)
        if a and not found(a):
            prior=[x for x in previous if x.get('vendor')==a.get('vendor') and norm(x.get('name',''))==norm(a.get('name',''))]
            if len(prior)==1:
                for key in ('total_mib','shared_total_mib'):
                    a[key]=prior[0].get(key)
            adapters.append(a)
    # Retain previously observed discrete identity if Windows hides it now.
    # Keep only the known capacity; clear every live metric.
    for old in previous:
        if old.get('kind')=='discrete' and not found(old):
            a=dict(old);a.update(usage=None,temp=None,used_mib=None,shared_used_mib=None,source='Previously detected GPU (not currently enumerated)');adapters.append(a)
    return adapters

def nvidia_path():
    found=shutil.which('nvidia-smi') or shutil.which('nvidia-smi.exe')
    if found:return found
    if not WIN:return None
    windir=Path(os.environ.get('SystemRoot','C:/Windows'));pf=Path(os.environ.get('ProgramFiles','C:/Program Files'))
    for p in (windir/'System32/nvidia-smi.exe',pf/'NVIDIA Corporation/NVSMI/nvidia-smi.exe'):
        if p.is_file():return str(p)
    try:
        for p in (windir/'System32/DriverStore/FileRepository').glob('nv*/*nvidia-smi.exe'):
            if p.is_file():return str(p)
    except OSError:pass
    return None

def parse_nvidia(output):
    result=[]
    for row in csv.reader(output.splitlines(),skipinitialspace=True):
        if len(row)!=5:continue
        name=row[0].strip()
        if not name or name.startswith('NVIDIA-SMI'):continue
        result.append({'name':name,'usage':number(row[1]),'temp':number(row[2]),'used_mib':number(row[3]),'total_mib':number(row[4]),'vendor':'NVIDIA','kind':'discrete','source':'NVIDIA SMI'})
    return result

def merge_nvidia(adapters,nvidia):
    used=set()
    for n in nvidia:
        candidates=[a for a in adapters if a.get('vendor')=='NVIDIA' and a['id'] not in used]
        exact=[a for a in candidates if a['name'].casefold()==n['name'].casefold()]
        match=exact[0] if len(exact)==1 else candidates[0] if len(candidates)==1 else None
        if match is None:
            if candidates:continue # don't misattribute a sensor to an ambiguous adapter
            match={'id':'nvidia-'+str(len(adapters)), 'name':n['name'],'vendor':'NVIDIA','kind':'discrete','shared_used_mib':None,'shared_total_mib':None};adapters.append(match)
        used.add(match['id']);applied=False
        for key in ('usage','temp','used_mib','total_mib'):
            if n.get(key) is not None:match[key]=n[key];applied=True
        if applied:match['source']='NVIDIA SMI'+(' + Windows' if match.get('shared_used_mib') is not None else '')
    return adapters

def read_lhm_tree(tree):
    """Extract typed sensor values from the current LHM local HTTP JSON tree."""
    result=[]
    def walk(node):
        if not isinstance(node,dict):return
        sid=str(node.get('SensorId',''));typ=str(node.get('Type',''));name=str(node.get('Text',''))
        if sid and typ:
            raw=node.get('Value');v=number(raw)
            if v is None:
                # LHM usually includes a localised unit, e.g. '52.0 °C' or '42,1 %'.
                m=re.match(r'^\s*([0-9]+(?:[.,][0-9]+)?)\s*(.*)$',str(raw));v=number(m[1]) if m else None
                unit=m[2].strip().lower() if m else ''
            else:unit=''
            if v is not None:result.append({'id':sid,'type':typ,'name':name,'value':v,'unit':unit})
        for child in node.get('Children',[]) or []:walk(child)
    walk(tree);return result

def temperature(sensors,prefixes,cpu=False):
    choices=[s for s in sensors if s['type'].casefold()=='temperature' and any(s['id'].lower().startswith(p) for p in prefixes) and 0<s['value']<150 and '°f' not in s.get('unit','').lower()]
    if not choices:return None
    prefer=['cpu package','core (tctl/tdie)','cpu die','core max'] if cpu else ['gpu core','gpu temperature']
    for name in prefer:
        for s in choices:
            if s['name'].lower()==name:return s['value']
    if cpu:
        cores=[s['value'] for s in choices if 'core' in s['name'].lower() and not 'distance' in s['name'].lower()]
        return max(cores) if cores else None
    return None

def lhm_memory(sensors,prefix):
    result={}
    for s in sensors:
        if not s['id'].lower().startswith(prefix):continue
        name=s['name'].lower();typ=s['type'].lower();unit=s.get('unit','').lower()
        if typ not in ('data','smalldata'):continue
        if 'memory' not in name or ('used' not in name and 'total' not in name):continue
        if 'shared' in name:continue
        value=s['value']
        if unit in ('gb','gib') or (not unit and typ=='data'):value*=1024
        elif unit in ('kb','kib'):value/=1024
        elif unit not in ('','mb','mib'):continue
        key='used_mib' if 'used' in name else 'total_mib'
        result.setdefault(key,value)
    return result

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None

class HardwareReader:
    def __init__(self,config):
        self.asus=AsusReader();self.device_info={};self.config=config;self.wmi=None;self.locator=None;self.com=None;self.adapters=[];self.last_enum=-60;self.last_eco=None;self.transition_until=0;self.nvidia=nvidia_path() if config.get('gpu_monitor',True) and config.get('nvidia_poll',True) else None
        self.lhm_port=int(config.get('lhm_port',8085));self.opener=build_opener(ProxyHandler({}),NoRedirect());self.last_lhm=-60;self.lhm_cache=([],None);self.last_nvidia=-60;self.nvidia_cache=[];self.last_nvidia_probe=time.monotonic();self.nvidia_status="Not sampled"
    def init_wmi(self):
        if not WIN:return
        try:
            import pythoncom,win32com.client
            self.com=pythoncom;pythoncom.CoInitialize();self.locator=win32com.client.Dispatch('WbemScripting.SWbemLocator');self.asus=AsusReader(self.locator);self.wmi=self.locator.ConnectServer('.','root\\cimv2')
        except Exception as e:LOG.debug('Windows counter initialization: %s',e)
        try:
            cpus=self.query('cimv2','SELECT Name FROM Win32_Processor',['Name'])
            systems=self.query('cimv2','SELECT Manufacturer,Model FROM Win32_ComputerSystem',['Manufacturer','Model'])
            if cpus:self.device_info['cpu_name']=str(cpus[0].get('Name') or '').strip()[:100]
            if systems:
                self.device_info['manufacturer']=str(systems[0].get('Manufacturer') or '')[:100]
                self.device_info['model']=str(systems[0].get('Model') or '')[:100]
        except Exception:LOG.debug('Device identity unavailable',exc_info=True)
    def query(self,ns,query,fields):
        try:
            if ns=='cimv2':svc=self.wmi
            else:svc=self.locator.ConnectServer('.','root\\'+ns) if self.locator else None
            if svc is None:return []
            return [{f:item.Properties_.Item(f).Value for f in fields} for item in svc.ExecQuery(query)]
        except Exception as e:LOG.debug('Sensor query %s: %s',ns,e);return []
    def lhm(self):
        # Current LHM exposes JSON on localhost; do not use LAN endpoints or proxies.
        try:
            with self.opener.open(f'http://127.0.0.1:{self.lhm_port}/data.json',timeout=.8) as resp:
                data=resp.read(2_000_001)
                if len(data)>2_000_000:return [],None
            sensors=read_lhm_tree(json.loads(data));
            if sensors:return sensors,'LibreHardwareMonitor HTTP'
        except Exception:pass
        for ns in ('LibreHardwareMonitor','OpenHardwareMonitor'):
            data=self.query(ns,'SELECT Identifier,Name,SensorType,Value FROM Sensor',['Identifier','Name','SensorType','Value'])
            out=[]
            for s in data:
                v=number(s['Value'])
                if v is not None:out.append({'id':str(s['Identifier']),'type':str(s['SensorType']),'name':str(s['Name']),'value':v,'unit':''})
            if out:return out,ns+' WMI'
        return [],None
    def sample(self,active=True):
        now=time.monotonic()
        asus=self.asus.snapshot() if self.config.get('asus_sensors',True) else {'available':False,'reason':'ASUS sensors disabled in host configuration'}
        eco_changed=asus.get('eco')!=self.last_eco
        if eco_changed:
            self.transition_until=now+24 if asus.get('eco')==0 else 0
            self.nvidia_cache=[];self.last_nvidia=-60
            for key in ('gpu_temp','gpu_fan'):self.asus.last_unsupported.pop(key,None)
        if not self.config.get('gpu_monitor',True):adapters=[]
        else:
            if now-self.last_enum>60 or eco_changed or (now<self.transition_until and now-self.last_enum>=4 and not any(a.get('kind')=='discrete' and a.get('source')=='DXGI' for a in self.adapters)):
                old_adapters=self.adapters;self.last_eco=asus.get('eco')
                self.last_enum=time.monotonic()
                try:self.adapters=dxgi_adapters()
                except Exception as e:LOG.debug('DXGI enumeration failed: %s',e)
                if WIN:
                    rows=self.query('cimv2','SELECT Name,PNPDeviceID,ConfigManagerErrorCode FROM Win32_VideoController',['Name','PNPDeviceID','ConfigManagerErrorCode'])
                    # VideoController and DXGI can both omit disabled devices.
                    rows+=self.query('cimv2',"SELECT Name,PNPDeviceID,ConfigManagerErrorCode FROM Win32_PnPEntity WHERE PNPClass='Display'",['Name','PNPDeviceID','ConfigManagerErrorCode'])
                    # Retain old identities only if confirmed Eco or no live enumeration for this device.
                    self.adapters=merge_inventory(self.adapters,rows,old_adapters)
                    if not any(a.get('vendor')=='NVIDIA' for a in self.adapters):
                        installed=self.query('cimv2',"SELECT DeviceName,DeviceID FROM Win32_PnPSignedDriver WHERE DeviceClass='DISPLAY'",['DeviceName','DeviceID'])
                        self.adapters=merge_inventory(self.adapters,[{'Name':r.get('DeviceName'),'PNPDeviceID':r.get('DeviceID'),'driver_only':True} for r in installed])
                elif asus.get('eco')==1:
                    self.adapters=merge_inventory(self.adapters,[],old_adapters)
            adapters=[dict(x) for x in self.adapters]
            if asus.get('eco')==1 and not any(a.get('kind')=='discrete' for a in adapters):
                adapters.append({'id':'eco-hidden-dgpu','name':'Discrete graphics','kind':'discrete','source':'ASUS Eco mode (disabled)'})
            eng=engine_load(self.query('cimv2','SELECT Name,UtilizationPercentage FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine',['Name','UtilizationPercentage']))
            mem=adapter_memory(self.query('cimv2','SELECT Name,DedicatedUsage,SharedUsage FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory',['Name','DedicatedUsage','SharedUsage']))
            for a in adapters:
                if a.get('kind')=='discrete' and asus.get('eco')==1:
                    a.update(usage=None,temp=None,used_mib=None,shared_used_mib=None,source='ASUS Eco mode (disabled)');continue
                k=a['id'];a['usage']=eng.get(k)
                if k in mem:a.update(mem[k]);a['source']='Windows GPU counters'
                elif k in eng:a['source']='Windows GPU counters'
            if not self.nvidia and self.config.get('nvidia_poll',True) and now-self.last_nvidia_probe>120:
                self.last_nvidia_probe=now;self.nvidia=nvidia_path()
            nvidia_active=any(a.get('vendor')=='NVIDIA' and (a.get('usage') or 0)>0 for a in adapters)
            on_ac=False
            if WIN and not asus.get('available') and not nvidia_active:
                try:
                    import psutil
                    battery=psutil.sensors_battery();on_ac=battery is None or bool(battery.power_plugged)
                except Exception:pass
            allow_nvidia=asus.get('eco')!=1 and (nvidia_active or self.config.get('nvidia_idle_poll',False) or on_ac)
            if not allow_nvidia:self.nvidia_cache=[];self.nvidia_status='Eco mode / GPU disabled' if asus.get('eco')==1 else 'Idle polling skipped'
            if self.nvidia and allow_nvidia and now-self.last_nvidia>=(8 if active else 30):
                self.last_nvidia=now
                try:
                    p=subprocess.run([self.nvidia,'--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],capture_output=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),text=True,check=True)
                    self.nvidia_cache=parse_nvidia(p.stdout);self.nvidia_status="Readings available" if self.nvidia_cache else "No live GPU readings"
                except (OSError,subprocess.SubprocessError) as ex:
                    self.nvidia_cache=[];self.nvidia_status='No live GPU readings';LOG.debug('NVIDIA SMI: %s',ex)
            if self.nvidia_cache and asus.get('eco')!=1:
                # Keep current Windows usage where available, use cached vendor thermal and memory readings.
                cached=[dict(n) for n in self.nvidia_cache]
                if now-self.last_nvidia>5:
                    for n in cached:
                        matching=[a for a in adapters if a.get('vendor')=='NVIDIA' and a['name'].casefold()==n['name'].casefold()]
                        if len(matching)==1:
                            if matching[0].get('usage') is not None:n['usage']=None
                            if matching[0].get('used_mib') is not None:n['used_mib']=None
                adapters=merge_nvidia(adapters,cached)
                for a in adapters:
                    if a.get('vendor')=='NVIDIA' and not any(x['id']==a['id'] for x in self.adapters):
                        self.adapters.append(dict(a,usage=None,temp=None,used_mib=None,shared_used_mib=None,source='Previously detected NVIDIA GPU'))
                if now-self.last_nvidia>5:
                    for a in adapters:
                        if 'NVIDIA SMI' in a.get('source',''):a['source']=a['source'].replace('NVIDIA SMI','NVIDIA SMI (cached)')
        discrete=[a for a in adapters if a.get('kind')=='discrete']
        if len(discrete)==1 and asus.get('gpu_temp') is not None:
            discrete[0]['temp']=asus['gpu_temp'];discrete[0]['source']+=' + ASUS'
        need_lhm=asus.get('cpu_temp') is None or any(a.get('kind')=='discrete' and a.get('temp') is None for a in adapters) and asus.get('eco')!=1
        if not need_lhm:self.lhm_cache=([],None)
        if WIN and need_lhm and now-self.last_lhm>=(4 if self.lhm_cache[1] else 30):
            self.last_lhm=now;self.lhm_cache=self.lhm()
        sensors,source=self.lhm_cache
        cpu=asus.get('cpu_temp');cpu_source=(asus.get('source') or 'ASUS firmware') if cpu is not None else source
        if cpu is None:cpu=temperature(sensors,('/intelcpu/','/amdcpu/','/cpu/'),True)
        for vendor,prefix in [('Intel','/intelgpu/'),('NVIDIA','/nvidiagpu/'),('AMD','/atigpu/')]:
            matches=[a for a in adapters if a.get('vendor')==vendor]
            if len(matches)!=1:continue
            a=matches[0]
            if a.get('kind')=='discrete' and asus.get('eco')==1:continue
            v=temperature(sensors,(prefix,))
            if v is not None and a.get('temp') is None:a['temp']=v;a['source']+=' + LHM'
            # Prefer per-adapter OS/NVIDIA counters; use LHM core load when unavailable.
            if a.get('usage') is None:
                match=[s for s in sensors if s['id'].lower().startswith(prefix) and s['type'].lower()=='load' and s['name'].lower() in ('gpu core','gpu total')]
                if match and match[0]['value']<=100:a['usage']=match[0]['value'];a['source']+=' + LHM'
            if a.get('kind')=='discrete':
                for key,value in lhm_memory(sensors,prefix).items():
                    if a.get(key) is None or (key=='total_mib' and a.get(key)==0):
                        a[key]=value
                        if 'LHM' not in a['source']:a['source']+=' + LHM'
        return {'device':dict(self.device_info),'gpus':adapters,'cpu_temp':cpu,'cpu_temp_source':cpu_source if cpu is not None else None,'asus':asus,'lhm_connected':bool(source),'nvidia_smi':bool(self.nvidia),'nvidia_status':self.nvidia_status if self.nvidia else 'Utility not detected or disabled','sample_time':int(time.time())}
    def run(self,state):
        self.init_wmi()
        try:
            while not state.stop.is_set():
                try:
                    with state.lock:
                        revision=state.hardware_revision
                        state.hardware_wake.clear()
                    data=self.sample(state.dashboard_active())
                    with state.lock:
                        if revision==state.hardware_revision:
                            state.hardware=data;state.hardware_generation+=1
                except Exception:LOG.exception('Hardware sensor sampling failed')
                # Wake promptly on dashboard activity, but avoid expensive idle WMI polls.
                for _ in range(4 if state.dashboard_active() else 15):
                    if state.stop.is_set() or state.hardware_wake.wait(1):break
                    if state.dashboard_active() and _>=3:break
        finally:
            self.asus.close();self.wmi=None;self.locator=None
            if self.com:self.com.CoUninitialize()
