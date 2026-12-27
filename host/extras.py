"""On-demand process and volume data; no third-party runtime dependencies."""
from __future__ import annotations
import ctypes, os, threading, time, uuid
import psutil

class ProcessSampler:
    def __init__(self):self.previous={};self.when=0.;self.cached=[];self.lock=threading.Lock()
    def top(self):
        with self.lock:
            now=time.monotonic()
            if now-self.when<3:return self.cached
            elapsed=now-self.when;previous=self.previous;current={};result=[]
            for p in psutil.process_iter(['pid','name','create_time','cpu_times','memory_info']):
                try:
                    d=p.info;times=d['cpu_times'];mem=d['memory_info']
                    if times is None or mem is None:continue
                    ident=(d['pid'],d['create_time']);total=times.user+times.system
                    current[ident]=total
                    cpu=min(100.,max(0.,(total-previous[ident])*100/elapsed/max(1,psutil.cpu_count() or 1))) if ident in previous and elapsed<60 else None
                    result.append({'name':str(d['name'] or 'Process')[:100],'cpu':round(cpu,1) if cpu is not None else None,'memory':mem.rss})
                except (psutil.Error,TypeError,KeyError,ZeroDivisionError):continue
            self.when=now;self.previous=current
            self.cached=sorted(result,key=lambda p:(p['cpu'] or 0,p['memory']),reverse=True)[:8]
            return self.cached

def volume(action=None,value=None):
    if os.name!='nt':raise OSError('Windows audio is unavailable')
    import pythoncom
    from ctypes import wintypes as w
    class GUID(ctypes.Structure):_fields_=[('data',ctypes.c_ubyte*16)]
    def guid(v):return GUID.from_buffer_copy(uuid.UUID(v).bytes_le)
    def method(ptr,idx,result,*params):
        vt=ctypes.cast(ptr,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(result,ctypes.c_void_p,*params)(vt[idx])
    def check(hr):
        if hr<0:raise OSError('Windows default audio endpoint unavailable')
    enum=ctypes.c_void_p();device=ctypes.c_void_p();endpoint=ctypes.c_void_p()
    pythoncom.CoInitialize()
    try:
        clsid=guid('bcde0395-e52f-467c-8e3d-c4579291692e');iid=guid('a95664d2-9614-4f35-a746-de8db63617e6')
        create=ctypes.windll.ole32.CoCreateInstance
        create.argtypes=[ctypes.POINTER(GUID),ctypes.c_void_p,w.DWORD,ctypes.POINTER(GUID),ctypes.POINTER(ctypes.c_void_p)];create.restype=ctypes.c_long
        check(create(ctypes.byref(clsid),None,23,ctypes.byref(iid),ctypes.byref(enum)))
        check(method(enum,4,ctypes.c_long,ctypes.c_int,ctypes.c_int,ctypes.POINTER(ctypes.c_void_p))(enum,0,1,ctypes.byref(device)))
        audio=guid('5cdf2c82-841e-4546-9722-0cf74078229a')
        check(method(device,3,ctypes.c_long,ctypes.POINTER(GUID),w.DWORD,ctypes.c_void_p,ctypes.POINTER(ctypes.c_void_p))(device,ctypes.byref(audio),23,None,ctypes.byref(endpoint)))
        if action=='volume':
            if type(value) is not int or not 0<=value<=100:raise ValueError('Volume must be 0–100')
            check(method(endpoint,7,ctypes.c_long,ctypes.c_float,ctypes.c_void_p)(endpoint,value/100,None))
        elif action=='mute':
            if type(value) is not bool:raise ValueError('Invalid mute value')
            check(method(endpoint,14,ctypes.c_long,w.BOOL,ctypes.c_void_p)(endpoint,value,None))
        elif action is not None:raise ValueError('Unknown audio control')
        scalar=ctypes.c_float();muted=w.BOOL()
        check(method(endpoint,9,ctypes.c_long,ctypes.POINTER(ctypes.c_float))(endpoint,ctypes.byref(scalar)))
        check(method(endpoint,15,ctypes.c_long,ctypes.POINTER(w.BOOL))(endpoint,ctypes.byref(muted)))
        return {'volume':round(scalar.value*100),'muted':bool(muted.value)}
    finally:
        for ptr in (endpoint,device,enum):
            if ptr:method(ptr,2,w.ULONG)(ptr)
        pythoncom.CoUninitialize()

# Only called when the user enters Media or presses refresh. Cache prevents rapid process creation.
_media_lock=threading.Lock()
_media_at=0.
_media_cache={'available':False}
def media_session():
    global _media_at,_media_cache
    if os.name!='nt':return {'available':False}
    import subprocess,json
    from pathlib import Path
    if not _media_lock.acquire(False):return _media_cache
    try:
        if time.monotonic()-_media_at<8:return _media_cache
        _media_at=time.monotonic()
        try:
            exe=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
            p=subprocess.run([str(exe),'-NoProfile','-NonInteractive','-File',str(Path(__file__).with_name('media_session.ps1'))],capture_output=True,timeout=3,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
            data=json.loads(p.stdout.decode('utf-8-sig'))
            _media_cache={'available':data.get('available') is True,**{k:str(data.get(k,''))[:200] for k in ('title','artist','state')}}
        except (OSError,ValueError,subprocess.SubprocessError):_media_cache={'available':False}
        return _media_cache
    finally:_media_lock.release()
