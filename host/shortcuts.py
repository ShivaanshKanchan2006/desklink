"""Editable shortcuts with explicit approval for new executable paths and hotkeys."""
from __future__ import annotations
import hashlib, json, os, re, secrets, threading, time
from pathlib import Path, PureWindowsPath
from urllib.parse import urlparse
WIN=os.name=='nt'
ICONS={'folder','globe','terminal','activity','settings','code','lock','play','previous','next','volume','app','keyboard','bolt','star'}
MODS={'CTRL':0x11,'CONTROL':0x11,'ALT':0x12,'SHIFT':0x10,'WIN':0x5b,'WINDOWS':0x5b}
SPECIAL={'ENTER':0x0d,'ESC':0x1b,'SPACE':0x20,'TAB':0x09,'BACKSPACE':0x08,'DELETE':0x2e,'INSERT':0x2d,'HOME':0x24,'END':0x23,'UP':0x26,'DOWN':0x28,'LEFT':0x25,'RIGHT':0x27,'PAGEUP':0x21,'PAGEDOWN':0x22}
SPECIAL.update({f'F{i}':0x6f+i for i in range(1,25)})

def hotkey_codes(value):
    parts=[p.strip().upper() for p in value.split('+')];codes=[]
    if not 1<=len(parts)<=5 or any(not p for p in parts):raise ValueError('Use a key combination such as Ctrl+Shift+S')
    for p in parts[:-1]:
        if p not in MODS:raise ValueError('Only modifiers may precede the final key')
        codes.append(MODS[p])
    last=parts[-1]
    if last in SPECIAL:codes.append(SPECIAL[last])
    elif len(last)==1 and last.isascii() and last.isalnum():codes.append(ord(last))
    else:raise ValueError('Unsupported final key. Use a letter, number, function key or named key.')
    if len(set(codes))!=len(codes):raise ValueError('Duplicate key')
    return codes

def keyboard_send(hotkey):
    if not WIN:raise ValueError('Keyboard controls require Windows')
    import ctypes
    codes=hotkey_codes(hotkey);pressed=[]
    try:
        for code in codes:ctypes.windll.user32.keybd_event(code,0,0,0);pressed.append(code)
    finally:
        for code in reversed(pressed):ctypes.windll.user32.keybd_event(code,0,2,0)

def catalog():
    if not WIN:return {}
    roots=[Path(os.environ.get('APPDATA',''))/'Microsoft/Windows/Start Menu/Programs',Path(os.environ.get('ProgramData','C:/ProgramData'))/'Microsoft/Windows/Start Menu/Programs']
    found={}
    for root in roots:
        try:
            for path in root.rglob('*.lnk'):
                if not path.is_file() or 'startup' in [x.lower() for x in path.relative_to(root).parts]:continue
                ident=hashlib.sha256(str(path).casefold().encode()).hexdigest()[:24]
                found[ident]={'id':ident,'name':path.stem,'path':str(path)}
                if len(found)>=600:break
        except OSError:pass
    return dict(sorted(found.items(),key=lambda x:x[1]['name'].casefold()))

def action_digest(action):
    return hashlib.sha256(json.dumps(action,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def build_action(data,app_catalog,previous=None,actions=None):
    name=data.get('name');icon=data.get('icon','app');kind=data.get('type')
    if not isinstance(name,str) or not name.strip() or len(name.strip())>64:raise ValueError('Enter a shortcut name (1–64 characters)')
    if not isinstance(icon,str) or icon not in ICONS:raise ValueError('Choose a supported icon')
    if not isinstance(kind,str):raise ValueError('Choose a shortcut type')
    ident=previous['id'] if previous else 'custom-'+secrets.token_hex(8)
    action={'id':ident,'name':name.strip(),'icon':icon,'confirm':data.get('confirm') is True,'custom':True,'editor':{'type':kind}}
    if kind in ('app','website') and isinstance(data.get('auto_icon'),bool):action['auto_icon']=data['auto_icon']
    context=data.get('context','')
    if not isinstance(context,str) or len(context)>100 or (context and not re.fullmatch(r'[A-Za-z0-9_. -]+\.exe',context,re.I)):raise ValueError('Context must be a Windows process name, e.g. Code.exe')
    if context:action['context']=context.casefold()
    needs_approval=False
    if kind=='app':
        app_id=data.get('app_id');item=app_catalog.get(app_id) if isinstance(app_id,str) else None
        if not item:raise ValueError('Choose an installed application from the catalog')
        action.update(kind='open',target=item['path']);action['editor'].update(app_id=app_id,target=item['name'])
    elif kind=='website':
        url=data.get('target');u=urlparse(url) if isinstance(url,str) else None
        if not u or u.scheme not in ('https','http') or not u.hostname or u.username or u.password or any(c.isspace() or ord(c)<32 or c=='\\' for c in url) or len(url)>2048:raise ValueError('Enter a complete HTTP or HTTPS URL')
        action.update(kind='open',target=url);action['editor']['target']=url
    elif kind in ('path','command'):
        target=data.get('target')
        if not isinstance(target,str) or not target.strip() or len(target)>1024 or not PureWindowsPath(target).is_absolute() or target.startswith(('\\\\','//')) or any(ord(c)<32 for c in target):raise ValueError('Enter an absolute local Windows path, e.g. C:\\Users\\Me\\Documents')
        if WIN and not Path(target).exists():raise ValueError('The specified local path does not exist on the laptop')
        if kind=='path':action.update(kind='open',target=target);action['editor']['target']=target
        else:
            argv=data.get('args',[])
            if not isinstance(argv,list) or len(argv)>32 or any(not isinstance(x,str) or len(x)>1024 or '\x00' in x for x in argv):raise ValueError('Arguments must be a JSON array of strings')
            if sum(len(x.encode('utf-8')) for x in argv)>8192:raise ValueError('Shortcut arguments exceed 8 KiB')
            if not target.lower().endswith('.exe'):raise ValueError('Commands must point to an existing .exe file; scripts can be arguments to PowerShell or Python')
            action.update(kind='launch',args=[target]+argv);action['editor'].update(target=target,args=argv)
        needs_approval=True
    elif kind=='macro':
        steps=data.get('steps')
        if not isinstance(steps,list) or not 1<=len(steps)<=8 or any(not isinstance(x,str) for x in steps):raise ValueError('Choose 1–8 existing shortcuts')
        actions=actions or {};refs=[]
        for aid in steps:
            a=actions.get(aid)
            if not a or a.get('kind')=='macro' or a.get('confirm') or aid==ident:raise ValueError('Macros may use existing non-confirmation shortcuts only')
            refs.append({'id':aid,'digest':action_digest(a)})
        action.update(kind='macro',steps=refs,confirm=True)
        action['editor']['steps']=steps
        needs_approval=True
    elif kind=='hotkey':
        target=data.get('target');
        if not isinstance(target,str) or len(target)>80:raise ValueError('Enter a key combination')
        hotkey_codes(target);action.update(kind='hotkey',key=target);action['editor']['target']=target;needs_approval=True
    else:raise ValueError('Unsupported shortcut type')
    # A rename/icon/confirmation change of an already locally approved operation needs no new prompt.
    if previous and previous.get('editor')==action['editor'] and (kind!='macro' or previous.get('steps')==action.get('steps')):needs_approval=False
    return action,needs_approval

def describe(a):
    ed=a['editor'];target=ed.get('target','')
    args=ed.get('args',[])
    if ed['type']=='macro':return a['name']+'\n\nMacro action IDs: '+', '.join(ed['steps'])
    return f"{a['name']}\n\nType: {ed['type']}\nTarget: {target}"+('\nArguments: '+repr(args) if args else '')

def windows_approve(action):
    if not WIN:return False
    import ctypes
    return ctypes.windll.user32.MessageBoxW(None,'Allow this new DeskLink shortcut? It can be run from your paired phone.\n\n'+describe(action),'DeskLink — approve on laptop',0x4|0x30|0x100|0x10000|0x40000)==6

class Manager:
    def __init__(self,state,persist,approve=windows_approve):
        self.state=state;self.persist=persist;self.approve=approve;self.approvals={};self.pending=False;self.catalog={};self.catalog_time=-60;self.catalog_lock=threading.Lock()
    def list_apps(self):
        with self.catalog_lock:
            if time.monotonic()-self.catalog_time>45:
                self.catalog=catalog();self.catalog_time=time.monotonic()
            return [{k:item[k] for k in ('id','name')} for item in self.catalog.values()]
    def save(self,data):
        ident=data.get('id')
        if ident is not None and not isinstance(ident,str):raise ValueError('Invalid shortcut ID')
        if data.get('type')=='app':self.list_apps()
        with self.state.lock:
            previous=self.state.actions.get(ident) if ident else None
            if ident and (not previous or not previous.get('custom')):raise ValueError('Only user-created shortcuts can be edited')
            if not previous and sum(1 for a in self.state.actions.values() if a.get('custom'))>=100:raise ValueError('Custom shortcut limit reached')
            action,needs=build_action(data,self.catalog,previous,self.state.actions)
            if needs:
                if self.pending:raise ValueError('Another shortcut is awaiting approval on the laptop')
                self.pending=True;request=secrets.token_hex(16);now=time.monotonic()
                self.approvals={k:v for k,v in self.approvals.items() if now-v['start']<600}
                self.approvals[request]={'status':'pending','start':now}
                threading.Thread(target=self._approve,args=(request,action,previous),daemon=True).start()
                return {'status':'pending','approval_id':request}
            self._apply(action,previous);return {'status':'saved','id':action['id']}
    def _apply(self,action,previous):
        # Caller holds state lock. Persist before changing the active action registry.
        if previous is not None and self.state.actions.get(previous['id'])!=previous:raise ValueError('Shortcut changed while approval was pending')
        if previous is None and sum(1 for a in self.state.actions.values() if a.get('custom'))>=100:raise ValueError('Custom shortcut limit reached')
        updated=dict(self.state.actions);updated[action['id']]=action;self.persist(updated);self.state.actions=updated
    def _approve(self,req,action,previous):
        allowed=False
        try:allowed=self.approve(action)
        except Exception:pass
        with self.state.lock:
            entry=self.approvals[req];self.pending=False
            if entry['status']!='pending':return
            if time.monotonic()-entry['start']>120:entry['status']='expired';return
            if not allowed:entry['status']='denied';return
            try:self._apply(action,previous);entry.update(status='saved',id=action['id'])
            except (OSError,ValueError):entry['status']='failed'
    def approval(self,ident):
        with self.state.lock:
            item=self.approvals.get(ident)
            if not item:raise ValueError('Approval request not found')
            if item['status']=='pending' and time.monotonic()-item['start']>120:item['status']='expired'
            return {k:v for k,v in item.items() if k!='start'}
    def cancel(self,ident):
        with self.state.lock:
            item=self.approvals.get(ident)
            if not item:raise ValueError('Approval request not found')
            if item['status']=='pending':item['status']='cancelled'
            return {k:v for k,v in item.items() if k!='start'}
    def delete(self,ident):
        if not isinstance(ident,str):raise ValueError('Invalid shortcut ID')
        with self.state.lock:
            a=self.state.actions.get(ident)
            if not a or not a.get('custom'):raise ValueError('Only user-created shortcuts can be deleted')
            new=dict(self.state.actions);del new[ident];self.persist(new);self.state.actions=new;self.state.last_action.pop(ident,None)
        return {'status':'deleted'}
