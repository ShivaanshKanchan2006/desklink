"""Optional ASUS firmware integration via the installed ASUS System Control Interface.
No Armoury Crate process automation, driver installation or elevation.
"""
from __future__ import annotations
import logging, os, struct, threading, time
from shortcuts import catalog
from armoury import service_state, select_mode

LOG=logging.getLogger('desklink.asus')
WINDOWS=os.name=='nt'
IDS={'operating_mode':0x00120075,'eco':0x00090020,'mux':0x00090016,
     'external_display':0x00090030,'cpu_temp':0x00120094,'gpu_temp':0x00120097,
     'cpu_fan':0x00110013,'gpu_fan':0x00110014}
MODES={0:'Performance',1:'Turbo',2:'Silent'}
READABLE_MODES=frozenset((*MODES,3))

def operating_state(code):
    # Code 3 is not a documented selectable operating mode. Keep raw code
    # for diagnostics; only a recognized readback receives an active label.
    return {'operating_mode':MODES.get(code),'operating_mode_code':code,
            'operating_mode_source':'ASUS firmware',
            'operating_mode_readback':'confirmed' if code in MODES else 'unreported',
            'operating_modes':list(MODES.values()) if code in READABLE_MODES else []}

def gpu_state(eco,mux):
    return {**({'gpu_temp':None,'gpu_fan_rpm':None} if eco==1 else {}),'eco':eco,'gpu_mode':'Ultimate' if mux==0 else 'Eco' if eco==1 and mux==1 else 'Standard' if eco==0 and mux==1 else None}


def decode(raw):
    """ASUS DSTS presence bit; reject error/unsupported/other flag encodings."""
    try:raw=int(raw)
    except (TypeError,ValueError,OverflowError):return None
    return raw-0x10000 if 0x10000<=raw<0x20000 else None

def bounded(value,lo,hi):return value if value is not None and lo<=value<=hi else None

# ASUS System Control Interface device protocol. The device is installed by
# ASUS; DeskLink never installs a driver, requests elevation or exposes raw IOCTLs.
# Reference: https://github.com/seerge/g-helper/blob/main/app/AsusACPI.cs
ACPI_IOCTL=0x0022240C
ACPI_METHODS={'DSTS':0x53545344,'DEVS':0x53564544}
IO_LOCK=threading.RLock()
VALID_WRITES={'operating_mode':frozenset(MODES),'eco':frozenset((0,1))}

def request_packet(method,key,value=None):
    """Only the audited firmware endpoints and exact allowed writes."""
    if key not in IDS or method not in ACPI_METHODS:raise ValueError('Unknown ASUS endpoint')
    if method=='DEVS' and (type(value) is not int or value not in VALID_WRITES.get(key,())):
        raise ValueError('Unsupported ASUS setting')
    if method=='DSTS' and value is not None:raise ValueError('Read does not accept a setting')
    return struct.pack('<IIII',ACPI_METHODS[method],8,IDS[key],0 if value is None else value)

def error_kind(exc):
    code=getattr(exc,'winerror',None) or getattr(exc,'hresult',None)
    if code is None and getattr(exc,'args',None) and type(exc.args[0]) is int:code=exc.args[0]
    if type(code) is int:
        unsigned=code&0xffffffff
        if unsigned in (5,0x80070005,0x80041003):return 'Access denied'
        if unsigned in (2,3,0x8004100e,0x80041010,0x80041002):return 'Interface not present'
        return f'Error 0x{unsigned:08X}'
    return type(exc).__name__

class AtkTransport:
    def __init__(self):
        self.handle=None;self.last_probe=-120.;self.status='Not probed'
    def connect(self):
        if self.handle is not None:return True
        if not WINDOWS:self.status='Windows only';return False
        if time.monotonic()-self.last_probe<120:return False
        self.last_probe=time.monotonic()
        try:
            import win32file
            # Share with the vendor application. Only the allowlisted calls
            # below ever reach the device.
            self.handle=win32file.CreateFile(r'\\.\ATKACPI',0xC0000000,3,None,3,0x80,None)
            self.status='Connected';return True
        except Exception as exc:
            self.status=error_kind(exc);LOG.debug('ATKACPI open: %s',self.status)
            return False
    def close(self):
        if self.handle is not None:
            try:self.handle.Close()
            except Exception:pass
            self.handle=None
    def call(self,method,key,value=None):
        packet=request_packet(method,key,value)
        if not self.connect():return None
        try:
            import win32file
            with IO_LOCK:
                response=win32file.DeviceIoControl(self.handle,ACPI_IOCTL,packet,16,None)
            if not isinstance(response,bytes) or len(response)<4:
                self.status='Short response';return None
            self.status='Connected'
            return struct.unpack_from('<I',response)[0]
        except Exception as exc:
            self.status=error_kind(exc)
            LOG.debug('ATKACPI %s %s: %s',method,key,self.status)
            # Do not repeatedly reopen a failed device every sensor tick.
            self.close();self.last_probe=time.monotonic()
            return None

class AsusReader:
    def __init__(self,locator=None):
        self.locator=locator;self.device=None;self.last_probe=-120
        self.atk=AtkTransport();self.wmi_status='Not probed';self.providers={}
        self.raw={};self.raw_provider={};self.last_unsupported={}
    def connect_wmi(self):
        if self.device is not None:return True
        if self.locator is None:self.wmi_status='WMI locator unavailable';return False
        if time.monotonic()-self.last_probe<120:return False
        self.last_probe=time.monotonic()
        try:
            service=self.locator.ConnectServer('.','root\\wmi')
            self.device=next(iter(service.ExecQuery('SELECT * FROM AsusAtkWmi_WMNB')),None)
            self.wmi_status='Connected' if self.device is not None else 'Interface not present'
        except Exception as exc:
            self.wmi_status=error_kind(exc);LOG.debug('ASUS WMI: %s',self.wmi_status)
        return self.device is not None
    def connect(self):
        # The vendor device interface can work even when WMI is restricted.
        return self.atk.connect() or self.connect_wmi()
    def close(self):
        self.atk.close();self.device=None
    def call_wmi(self,method,key,value=None):
        request_packet(method,key,value)
        if not self.connect_wmi():return None
        try:
            params=self.device.Methods_.Item(method).InParameters.SpawnInstance_()
            params.Properties_.Item('Device_ID').Value=IDS[key]
            if method=='DEVS':params.Properties_.Item('Control_status').Value=value
            with IO_LOCK:
                result=self.device.ExecMethod_(method,params)
            # DEVS returns 'result'; ReturnValue may merely be a transport status.
            names=('device_status',) if method=='DSTS' else ('result','device_status')
            for name in names:
                try:
                    raw=result.Properties_.Item(name).Value
                    if raw is not None and type(raw) is not bool:
                        self.wmi_status='Connected';return int(raw)&0xffffffff
                except Exception:continue
            self.wmi_status='Expected output field missing'
        except Exception as exc:
            self.wmi_status=error_kind(exc);LOG.debug('ASUS WMI %s %s: %s',method,key,self.wmi_status)
            if self.wmi_status=='Access denied':
                self.device=None;self.last_probe=time.monotonic()
        return None
    def call(self,method,key,value=None):
        request_packet(method,key,value)
        if method=='DEVS':
            # Never send the same write through multiple transports on failure.
            # Use whichever transport positively read this endpoint first.
            provider=self.providers.get(key)
            if provider=='ATKACPI':return self.atk.call(method,key,value)
            if provider=='WMI':return self.call_wmi(method,key,value)
            return None
        preferred=self.providers.get(key,'ATKACPI')
        order=(preferred,'WMI' if preferred=='ATKACPI' else 'ATKACPI')
        for provider in order:
            raw=self.atk.call(method,key,value) if provider=='ATKACPI' else self.call_wmi(method,key,value)
            if raw is not None:
                self.raw[key]=raw;self.raw_provider[key]=provider
            if decode(raw) is not None:
                self.providers[key]=provider;self.last_unsupported.pop(key,None)
                return raw
        self.providers.pop(key,None)
        return None
    def read(self,key):
        now=time.monotonic()
        if now-self.last_unsupported.get(key,-120)<120:return None
        self.raw.pop(key,None);self.raw_provider.pop(key,None)
        value=decode(self.call('DSTS',key))
        if value is None:self.last_unsupported[key]=now
        return value
    def diagnostics(self):
        return {'atkacpi':self.atk.status,'wmi':self.wmi_status,'endpoints':{
            k:{'raw':f'0x{self.raw[k]:08X}' if k in self.raw else None,
               'provider':self.raw_provider.get(k),'readable':k in self.providers}
            for k in IDS}}
    def snapshot(self):
        service=service_state()
        if not self.connect():
            return {'available':bool(service.get('armoury_service_available')),'diagnostics':self.diagnostics(),'source':None,**service,
                    'reason':'ASUS driver and WMI interface unavailable. Check ASUS System Control Interface and Armoury Crate.'}
        mode=self.read('operating_mode');eco=bounded(self.read('eco'),0,1);mux=bounded(self.read('mux'),0,1)
        gpu_mode='Ultimate' if mux==0 else 'Eco' if eco==1 else 'Standard' if eco==0 and mux==1 else None
        cpu=bounded(self.read('cpu_temp'),1,125)
        gpu=None if eco==1 else bounded(self.read('gpu_temp'),1,125)
        cf=bounded(self.read('cpu_fan'),0,120);gf=None if eco==1 else bounded(self.read('gpu_fan'),0,120)
        available=service.get('armoury_service_available',False) or mode in READABLE_MODES or any(v is not None for v in (gpu_mode,cpu,gpu,cf,gf))
        source=' + '.join(sorted(set(self.providers.values())))
        return {'available':available,**operating_state(mode),**(service if service.get('armoury_service_available') else {k:v for k,v in service.items() if k.startswith('armoury_')}),'gpu_mode':gpu_mode,'eco':eco,
                'cpu_temp':cpu,'gpu_temp':gpu,'cpu_fan_rpm':cf*100 if cf is not None else None,
                'gpu_fan_rpm':gf*100 if gf is not None else None,
                'gpu_modes':['Standard','Eco','Ultimate','Optimized'] if gpu_mode else [],
                'source':('ASUS '+source) if source else None,'diagnostics':self.diagnostics(),
                'reason':None if available else 'Driver detected but no supported readings. Check ASUS System Control Interface and Armoury Crate.'}
    def set_verified(self,key,value):
        request_packet('DEVS',key,value)
        result=self.call('DEVS',key,value)
        if result!=1:raise ValueError('ASUS firmware rejected the request or the interface is unavailable')
        for _ in range(18 if key=='eco' else 8):
            self.last_unsupported.pop(key,None)
            if self.read(key)==value:return
            time.sleep(.25)
        raise ValueError('ASUS did not confirm the requested setting. Check Armoury Crate on the laptop.')

def open_armoury():
    for item in catalog().values():
        if item['name'].casefold()=='armoury crate':
            os.startfile(item['path']);return
    try:
        import pythoncom,win32com.client
        pythoncom.CoInitialize()
        try:
            folder=win32com.client.Dispatch('Shell.Application').NameSpace('shell:AppsFolder')
            if folder is not None:
                for item in folder.Items():
                    if str(item.Name).casefold()=='armoury crate':
                        item.InvokeVerb('open');return
        finally:pythoncom.CoUninitialize()
    except Exception:LOG.debug('Armoury Crate AppsFolder lookup unavailable')
    raise ValueError('Open Armoury Crate manually on the laptop; no installed shortcut was found.')

class AsusControls:
    def __init__(self,state):self.state=state;self.lock=threading.Lock()
    def confirmed(self,message,patch):
        # Publish while still holding the control lock, in the same order as writes.
        self.state.note_asus_change(patch)
        return {'ok':True,'message':message,'asus':patch}
    def apply(self,data):
        if not self.state.feature('asus'):raise PermissionError('Enable ASUS controls in the Windows tray')
        if not WINDOWS:raise ValueError('ASUS controls require Windows')
        kind=data.get('kind');value=data.get('value')
        if data.get('confirmed') is not True:raise ValueError('Confirm the mode change first')
        if kind=='operating' and value not in MODES.values():raise ValueError('Unsupported operating mode')
        if kind=='gpu' and value not in ('Standard','Eco','Ultimate','Optimized'):raise ValueError('Unsupported GPU mode')
        if kind not in ('operating','gpu','open'):raise ValueError('Unsupported ASUS control')
        if not self.lock.acquire(False):raise ValueError('Another ASUS control is in progress')
        try:
            if kind=='open' or kind=='gpu' and value in ('Ultimate','Optimized'):
                # Armoury Crate owns GPU mode transitions, app shutdown, MUX/reboot and AC policies.
                # Opening its UI does not modify settings or claim success.
                open_armoury()
                return {'ok':True,'message':'Armoury Crate opened on laptop. Select '+str(value)+' there.' if kind=='gpu' else 'Armoury Crate opened on laptop.','handoff':True}
            import psutil, pythoncom, win32com.client
            if value=='Turbo':
                battery=psutil.sensors_battery()
                if battery is None or not battery.power_plugged:raise ValueError('Turbo requires AC power')
            if kind=='operating':
                service=service_state()
                if service.get('armoury_service_available'):
                    if not self.state.feature('asus'):raise PermissionError('ASUS controls were disabled')
                    patch=select_mode(value)
                    return self.confirmed(value+' confirmed by Armoury Crate.',patch)
                # If the service exposes a state but its window isn't accessible,
                # don't bypass its profile management with unsynchronized firmware writes.
                if service.get('armoury_service_status')=='Session helper unavailable':
                    raise ValueError('Armoury Crate session helper unavailable. Open Armoury Crate on the laptop and retry.')
                if service.get('armoury_service_status') in ('Connected','Busy'):
                    raise ValueError('Armoury Crate does not expose an enabled supported operating mode.')
            pythoncom.CoInitialize()
            reader=None
            try:
                try:locator=win32com.client.Dispatch('WbemScripting.SWbemLocator')
                except Exception:locator=None
                reader=AsusReader(locator)
                if kind=='gpu':
                    mux=reader.read('mux');eco=reader.read('eco')
                    if mux!=1 or eco not in (0,1):
                        open_armoury()
                        return {'ok':True,'message':'Armoury Crate opened. Select Standard there; MUX transition may require restart.','handoff':True}
                    target=1 if value=='Eco' else 0
                    if eco==target:return self.confirmed(value+' is already active.',gpu_state(eco,mux))
                    if target==1:
                        # Fail closed: verify ASUS external-display state AND a fresh, unambiguous
                        # Windows dGPU inventory/engine/memory snapshot. Never terminate processes.
                        external=reader.read('external_display')
                        if external is None or ((external>>4)&external&0xF)>0 or not self.safe_to_disable(reader.locator):
                            open_armoury()
                            return {'ok':True,'message':'Armoury Crate opened for Eco. Automatic disable was not safe to verify. Close dGPU apps/disconnect external display if requested.','handoff':True}
                    if not self.state.feature('asus'):raise PermissionError('ASUS controls were disabled')
                    reader.set_verified('eco',target)
                    return self.confirmed(value+' confirmed by firmware. Adapter detection may take a moment.',gpu_state(target,mux))
                current=reader.read('operating_mode')
                if current not in READABLE_MODES:raise ValueError('Operating-mode interface unavailable. Check the mode in Armoury Crate on the laptop.')
                if not self.state.feature('asus'):raise PermissionError('ASUS controls were disabled')
                target=next(k for k,v in MODES.items() if v==value)
                if current!=target:
                    try:reader.set_verified('operating_mode',target)
                    except ValueError as exc:
                        if current==3 and 'did not confirm' in str(exc):
                            patch=operating_state(reader.read('operating_mode'))
                            self.state.note_asus_change(patch)
                            return {'ok':False,'message':'Firmware does not report a confirmed mode. Open Armoury Crate, then retry so DeskLink can use its service.','asus':patch}
                        raise
                return self.confirmed(value+' confirmed by ASUS firmware.',operating_state(target))
            finally:
                if reader is not None:reader.close()
                pythoncom.CoUninitialize()
        finally:self.lock.release()

    def safe_to_disable(self,locator):
        try:
            from hardware import dxgi_adapters,extract_luid,number
            adapters=[a for a in dxgi_adapters() if a.get('kind')=='discrete']
            if len(adapters)!=1:return False
            key=adapters[0]['id'];svc=locator.ConnectServer('.','root\\cimv2')
            # Any live engine instance on the discrete adapter might be an open GPU context.
            eng=list(svc.ExecQuery('SELECT Name FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine'))
            if not eng or any(extract_luid(x.Properties_.Item('Name').Value)==key for x in eng):return False
            memory=list(svc.ExecQuery('SELECT Name,DedicatedUsage FROM Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory'))
            matched=[number(x.Properties_.Item('DedicatedUsage').Value) for x in memory if extract_luid(x.Properties_.Item('Name').Value)==key]
            return bool(matched) and all(v is not None and v==0 for v in matched)
        except Exception:return False
