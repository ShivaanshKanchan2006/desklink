"""DeskLink LAN discovery, bounded file transfers, Windows input and clipboard."""
from __future__ import annotations
import ctypes, datetime as dt, heapq, json, os, re, socket, stat, threading, time, uuid
from pathlib import Path, PureWindowsPath
import psutil
from shortcuts import hotkey_codes
WIN=os.name=='nt'
DISCOVERY_PORT=8766
MAX_FILE=256*1024*1024
MAX_CLIP=8192
FEATURES={'input':False,'clipboard':False,'files':False,'notifications':False,'context':False,'asus':False,'media':False,'processes':False}

def discover_reply(packet, name, port, pin):
    if len(packet)>256:return None
    try:q=json.loads(packet.decode('utf-8'))
    except (ValueError,UnicodeError):return None
    if not isinstance(q,dict) or q.get('type')!='desklink-discover-v1':return None
    nonce=q.get('nonce')
    if not isinstance(nonce,str) or not re.fullmatch(r'[0-9a-f]{32}',nonce):return None
    return json.dumps({'type':'desklink-host-v1','nonce':nonce,'name':str(name)[:64],'port':port,'pin':pin},separators=(',',':')).encode()

def discovery_loop(state,port,pin,bind='0.0.0.0',udp_port=DISCOVERY_PORT):
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.bind((bind,udp_port));s.settimeout(.8);last={}
            while not state.stop.is_set():
                try:packet,addr=s.recvfrom(512)
                except socket.timeout:continue
                if not state.config.get('discovery',True):continue
                now=time.monotonic()
                if len(last)>512:last={}
                if now-last.get(addr[0],-10)<.15:continue
                response=discover_reply(packet,state.config['name'],port,pin)
                if response:last[addr[0]]=now;s.sendto(response,addr)
    except OSError:pass # HTTPS/manual pairing remains available if UDP is blocked

def foreground_program():
    if not WIN:return ''
    try:
        import win32gui,win32process
        hwnd=win32gui.GetForegroundWindow();_,pid=win32process.GetWindowThreadProcessId(hwnd)
        return psutil.Process(pid).name()[:120] if pid else ''
    except Exception:return ''

def validate_input(data):
    """Only bounded named controls are accepted. No code or shell commands."""
    kind=data.get('type')
    def bounded(k,limit):
        v=data.get(k)
        if type(v) is not int or not -limit<=v<=limit:raise ValueError('Invalid input delta')
        return v
    if kind=='move':return kind,(bounded('dx',300),bounded('dy',300))
    if kind=='scroll':return kind,(bounded('steps',12),)
    if kind=='click':
        button=data.get('button')
        if button not in ('left','right','double'):raise ValueError('Invalid mouse button')
        return kind,(button,)
    if kind=='key':
        key=data.get('key')
        if not isinstance(key,str) or len(key)>80:raise ValueError('Invalid key')
        return kind,(hotkey_codes(key),)
    if kind=='text':
        value=data.get('text')
        if not isinstance(value,str) or len(value)>1000 or '\x00' in value:raise ValueError('Invalid text')
        return kind,(value,)
    raise ValueError('Unsupported input type')

def send_input(kind,args):
    if not WIN:raise OSError('Remote input requires Windows')
    from ctypes import wintypes as w
    UPTR=ctypes.c_size_t
    class MOUSE(ctypes.Structure):_fields_=[('dx',w.LONG),('dy',w.LONG),('mouseData',w.DWORD),('dwFlags',w.DWORD),('time',w.DWORD),('dwExtraInfo',UPTR)]
    class KEY(ctypes.Structure):_fields_=[('wVk',w.WORD),('wScan',w.WORD),('dwFlags',w.DWORD),('time',w.DWORD),('dwExtraInfo',UPTR)]
    class HARD(ctypes.Structure):_fields_=[('uMsg',w.DWORD),('wParamL',w.WORD),('wParamH',w.WORD)]
    class UNION(ctypes.Union):_fields_=[('mi',MOUSE),('ki',KEY),('hi',HARD)]
    class INPUT(ctypes.Structure):_fields_=[('type',w.DWORD),('u',UNION)]
    actions=[]
    def mouse(flags,dx=0,dy=0,data=0):actions.append(INPUT(0,UNION(mi=MOUSE(dx,dy,data&0xffffffff,flags,0,0))))
    def key(vk,scan,flags):actions.append(INPUT(1,UNION(ki=KEY(vk,scan,flags,0,0))))
    if kind=='move':mouse(1,*args)
    elif kind=='scroll':mouse(0x800,data=args[0]*120)
    elif kind=='click':
        for _ in range(2 if args[0]=='double' else 1):
            mouse(8 if args[0]=='right' else 2);mouse(16 if args[0]=='right' else 4)
    elif kind=='key':
        extended={0x21,0x22,0x23,0x24,0x25,0x26,0x27,0x28,0x2d,0x2e,0x5b}
        for code in args[0]:key(code,0,1 if code in extended else 0)
        for code in reversed(args[0]):key(code,0,2|(1 if code in extended else 0))
    elif kind=='text':
        data=args[0].encode('utf-16-le')
        for i in range(0,len(data),2):
            code=int.from_bytes(data[i:i+2],'little');key(0,code,4);key(0,code,6)
    if actions:
        buf=(INPUT*len(actions))(*actions);send=ctypes.windll.user32.SendInput;send.argtypes=[w.UINT,ctypes.POINTER(INPUT),ctypes.c_int];send.restype=w.UINT
        if send(len(actions),buf,ctypes.sizeof(INPUT))!=len(actions):raise OSError('Windows rejected input; the desktop may be locked or elevated')

def clipboard_read():
    if not WIN:raise OSError('Clipboard requires Windows')
    import win32clipboard as c
    c.OpenClipboard()
    try:
        if not c.IsClipboardFormatAvailable(c.CF_UNICODETEXT):return {'text':'','available':False}
        value=c.GetClipboardData(c.CF_UNICODETEXT)
        if len(value)>MAX_CLIP:return {'text':'','available':False,'reason':'Clipboard text exceeds 8192 characters'}
        return {'text':value,'available':True}
    finally:c.CloseClipboard()

def clipboard_write(value):
    if not isinstance(value,str) or len(value)>MAX_CLIP or '\0' in value:raise ValueError('Clipboard text must be at most 8192 characters')
    if not WIN:raise OSError('Clipboard requires Windows')
    import win32clipboard as c, win32gui, win32api
    hwnd=win32gui.CreateWindow("STATIC","DeskLink Clipboard",0,0,0,0,0,0,0,win32api.GetModuleHandle(None),None)
    try:
        c.OpenClipboard(hwnd)
        try:c.EmptyClipboard();c.SetClipboardText(value,c.CF_UNICODETEXT)
        finally:c.CloseClipboard()
    finally:win32gui.DestroyWindow(hwnd)

def safe_name(value):
    if not isinstance(value,str) or not value or len(value)>180 or value in ('.','..') or value[-1] in ('.',' ') or any(c in '<>:"/\\|?*' or ord(c)<32 for c in value):raise ValueError('Invalid file name')
    if value.startswith('.') or PureWindowsPath(value).is_reserved():raise ValueError('Reserved file name')
    return value

class Transfers:
    def __init__(self,folder):self.folder=Path(folder);self.lock=threading.Lock();self.upload_slots=threading.BoundedSemaphore(2);self.download_slots=threading.BoundedSemaphore(2)
    def prepare(self):
        self.folder.mkdir(parents=True,exist_ok=True)
        if self.folder.is_symlink() or (getattr(self.folder.lstat(),'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024)):raise OSError('Transfer folder must not be a link')
    def regular(self,p):
        try:
            st=p.lstat();return stat.S_ISREG(st.st_mode) and not p.is_symlink() and not (getattr(st,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024)) and st.st_size<=MAX_FILE
        except OSError:return False
    def list(self):
        self.prepare()
        def entries():
            for p in self.folder.iterdir():
                try:
                    safe_name(p.name)
                    if self.regular(p):
                        st=p.lstat();yield {'name':p.name,'size':st.st_size,'modified':int(st.st_mtime)}
                except (ValueError,OSError):continue
        return heapq.nlargest(300,entries(),key=lambda a:(a['modified'],a['name']))
    def download(self,name):
        self.prepare();p=self.folder/safe_name(name)
        if not self.regular(p):raise ValueError('File unavailable in transfer folder')
        return p
    def upload(self,name,source,length):
        name=safe_name(name)
        if type(length) is not int or not 0<=length<=MAX_FILE:raise ValueError('File exceeds the 256 MiB transfer limit')
        self.prepare();temp=self.folder/('.desklink-'+uuid.uuid4().hex+'.part')
        if not self.upload_slots.acquire(blocking=False):raise ValueError("Two file uploads are already in progress")
        try:
            with temp.open('xb') as out:
                remaining=length
                while remaining:
                    chunk=source.read(min(65536,remaining))
                    if not chunk:raise ValueError('Transfer interrupted')
                    out.write(chunk);remaining-=len(chunk)
            with self.lock:
                original=Path(name);p=self.folder/name;index=1
                while p.exists() or p.is_symlink():
                    p=self.folder/(original.stem[:140]+f' ({index})'+original.suffix[:32]);index+=1
                    if index>1000:raise ValueError('Too many duplicate files')
                # On Windows rename does not overwrite, preserving existing files.
                if WIN:temp.rename(p)
                else:os.link(temp,p);temp.unlink()
            return {'name':p.name,'size':length}
        finally:
            try:temp.unlink(missing_ok=True)
            except OSError:pass
            self.upload_slots.release()

def parse_notification_snapshot(raw,now=None):
    unavailable={'state':'unavailable','items':[]}
    if not isinstance(raw,dict):return unavailable
    state=raw.get('state')
    if state not in ('allowed','denied','disabled','unavailable'):return unavailable
    updated=raw.get('updated','')
    if state!='allowed':return {'state':state,'items':[]}
    try:
        clean=re.sub(r'(\.\d{6})\d+',r'\1',updated.replace('Z','+00:00'))
        parsed=dt.datetime.fromisoformat(clean)
        if parsed.tzinfo is None:return unavailable
        timestamp=parsed.timestamp()
        age=(time.time() if now is None else now)-timestamp
        if age>45*60 or age < -60:return {'state':'stale','items':[]}
    except (TypeError,ValueError,AttributeError,OverflowError):return unavailable
    raw_items=raw.get('items')
    if not isinstance(raw_items,list):return unavailable
    items=[];seen=set()
    for item in raw_items[:200]:
        if not isinstance(item,dict):continue
        item={k:str(item.get(k,''))[:limit] for k,limit in [('id',100),('app',100),('title',200),('body',1000),('time',64)]}
        if not item['id'] or item['id'] in seen:continue
        seen.add(item['id']);items.append(item)
    return {'state':'allowed','updated':updated,'items':items}

def notification_snapshot():
    if not WIN:return {'state':'unavailable','items':[]}
    try:
        base=Path(os.environ['LOCALAPPDATA'])/'Packages'
        candidates=[p/'LocalState'/'notifications.json' for p in base.glob('DeskLink.NotificationBridge_*')]
        files=[p for p in candidates if p.is_file() and p.stat().st_size<=2*1024*1024]
        if not files:return {'state':'not_installed','items':[]}
        raw=json.loads(max(files,key=lambda p:p.stat().st_mtime).read_text(encoding='utf-8-sig'))
        return parse_notification_snapshot(raw)
    except (OSError,ValueError,TypeError,KeyError):return {'state':'unavailable','items':[]}
