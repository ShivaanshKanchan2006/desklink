"""DeskLink local Windows companion host. HTTPS, pinned cert, allowlisted shortcuts."""
from __future__ import annotations
import argparse
import collections
import datetime as dt
import hmac
import ipaddress
import json
import logging
import os
from pathlib import Path
import secrets
import tempfile
from logging.handlers import RotatingFileHandler
import socket
import ssl
import sys
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from hardware import HardwareReader
from asus import AsusControls
from extras import ProcessSampler, volume, media_session
from shortcuts import Manager, keyboard_send, action_digest
from shortcut_icons import icon_for_action
from companion import FEATURES, Transfers, discovery_loop, foreground_program, validate_input, send_input, clipboard_read, clipboard_write, notification_snapshot, MAX_FILE
from tray import run_tray, FEATURE_LABELS
from notification_bridge import NotificationBridge
import psutil
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

VERSION = '0.13.1'
DEFAULT_PORT = 8765
WIN = os.name == 'nt'
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
HOME = Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'DeskLink'
LOG = logging.getLogger('desklink')

def atomic_json(path, data):
    fd, name = tempfile.mkstemp(prefix=path.name+'.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as out:
            json.dump(data,out,indent=2,allow_nan=False)
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)

def get_addresses():
    results = []
    for interface,addresses in psutil.net_if_addrs().items():
        for address in addresses:
            if address.family == socket.AF_INET:
                ip = ipaddress.ip_address(address.address)
                if not ip.is_loopback and not ip.is_link_local:
                    priority=2 if any(x in interface.lower() for x in ("virtual","vethernet","wsl","hyper-v","vmware","loopback","vpn")) else 0 if any(x in interface.lower() for x in ("wi-fi","wifi","wireless","ethernet")) else 1
                    results.append((priority,interface,str(ip)))
    return sorted(set(results))

def default_actions():
    if not WIN:
        return []
    user = Path.home()
    local = Path(os.environ.get('LOCALAPPDATA', user / 'AppData/Local'))
    pf = Path(os.environ.get('ProgramFiles', 'C:/Program Files'))
    return [
        {'id':'files','name':'Files','icon':'folder','kind':'launch','args':['explorer.exe',str(user)]},
        {'id':'browser','name':'Browser','icon':'globe','kind':'open','target':'https://www.google.com/'},
        {'id':'terminal','name':'Terminal','icon':'terminal','kind':'launch','args':['cmd.exe']},
        {'id':'taskmgr','name':'Task Manager','icon':'activity','kind':'launch','args':['taskmgr.exe']},
        {'id':'settings','name':'Settings','icon':'settings','kind':'open','target':'ms-settings:'},
        {'id':'vscode','name':'VS Code','icon':'code','kind':'launch','args':[str(local/'Programs/Microsoft VS Code/Code.exe')]},
        {'id':'zen','name':'Zen Browser','icon':'globe','kind':'launch','args':[str(pf/'Zen Browser/zen.exe')]},
        {'id':'lock','name':'Lock laptop','icon':'lock','kind':'lock','confirm':True},
        {'id':'mute','name':'Mute / unmute','icon':'volume','kind':'media','key':'mute'},
        {'id':'playpause','name':'Play / pause','icon':'play','kind':'media','key':'playpause'},
        {'id':'prev','name':'Previous track','icon':'previous','kind':'media','key':'prev'},
        {'id':'next','name':'Next track','icon':'next','kind':'media','key':'next'},
        {'id':'volup','name':'Volume up','icon':'volume','kind':'media','key':'up'},
        {'id':'voldown','name':'Volume down','icon':'volume','kind':'media','key':'down'},
    ]

def ensure_config(home: Path, reset=False):
    home.mkdir(parents=True, exist_ok=True)
    configpath=home/'config.json'
    existing=configpath.exists()
    if existing:
        config=json.loads(configpath.read_text(encoding='utf-8'))
    else:
        config={'name':socket.gethostname(),'port':DEFAULT_PORT,'token':secrets.token_urlsafe(32),
                'actions':default_actions(),'gpu_monitor':True,'alerts':{'battery_percent':15,'ram_percent':90,'disk_percent':95}}
    if reset:
        config['token']=secrets.token_urlsafe(32)
    if not config.get('token'):
        raise ValueError('Missing pairing token in config')
    original=dict(config)
    old=config.get('features')
    config['features']={k:isinstance(old,dict) and old.get(k) is True for k in FEATURES}
    config.setdefault("discovery",True)
    if not existing or reset or original!=config:atomic_json(configpath,config)
    return config

def certificate(home: Path):
    cert_path,key_path=home/'host.pem',home/'host-key.pem'
    if not cert_path.exists() or not key_path.exists():
        key=ec.generate_private_key(ec.SECP256R1())
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'DeskLink Local Host')])
        now=dt.datetime.now(dt.timezone.utc)
        cert=(x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
              .serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(days=1))
              .not_valid_after(now+dt.timedelta(days=3650)).add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
              .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
              .sign(key,hashes.SHA256()))
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        if not WIN:
            key_path.chmod(0o600); cert_path.chmod(0o600)
    cert=x509.load_pem_x509_certificate(cert_path.read_bytes())
    return cert_path,key_path,cert.fingerprint(hashes.SHA256()).hex()

class State:
    def __init__(self,config,home=None):
        self.config=config
        self.event_path=Path(home)/"events.json" if home is not None else None
        self.config_path=Path(home)/"config.json" if home is not None else None
        self.lock=threading.Lock()
        self.events=collections.deque(maxlen=200)
        self.stats={}
        self.hardware={}
        self.hardware_revision=0;self.hardware_wake=threading.Event()
        self.hardware_generation=0;self.stats_hardware_generation=0;self.refresh_condition=threading.Condition(self.lock);self.refresh_at=-10.;self.refresh_target=0
        self.counter=int(time.time()*1000)
        if self.event_path and self.event_path.exists():
            try:
                saved=json.loads(self.event_path.read_text(encoding="utf-8"))
                if isinstance(saved,list):
                    for entry in saved[:200]:
                        if not isinstance(entry,dict) or type(entry.get("id")) is not int:continue
                        if entry.get("source")=="Shortcuts" and entry.get("title")=="Shortcut sent":continue
                        clean={'id':entry['id'],'time':entry['time'] if type(entry.get('time')) is int else max(0,entry['id']//1000),**{k:str(entry.get(k,''))[:n] for k,n in [('title',120),('message',800),('source',70),('level',20)]}}
                        if isinstance(entry.get('event_key'),str):clean['event_key']=entry['event_key'][:128]
                        if type(entry.get('count')) is int and entry['count']>1:clean['count']=min(entry['count'],1000000)
                        self.events.append(clean)
                    self.counter=max([self.counter]+[e["id"] for e in self.events])
            except (OSError,ValueError):LOG.warning("Could not load alert history")
        self.stop=threading.Event()
        self.notification_bridge=NotificationBridge(self)
        self.actions={str(a['id']):a for a in config.get('actions',[]) if 'id' in a}
        self.last_action={}
        self.children=[]
        self.shortcut_manager=Manager(self,self.persist_actions)
        self.hw_reader=HardwareReader(config)
        self.thresholds=set();self.last_alert={};self.last_dashboard=0.0
        self.foreground_cache='';self.foreground_at=0.0
        self.transfers=Transfers(Path(home or HOME)/"Transfers")
        self.input_lock=threading.Lock();self.asus=AsusControls(self);self.processes=ProcessSampler();self.history=collections.deque(maxlen=360);self.last_history=0;self.macro_lock=threading.Lock()
    def feature(self,key):return self.config.get("features",{}).get(key,False) is True
    def set_feature(self,key,enabled):
        if key not in FEATURES:raise ValueError("Unknown feature")
        with self.lock:
            updated=dict(self.config);updated["features"]={**self.config.get("features",{}),key:bool(enabled)}
            if self.config_path:atomic_json(self.config_path,updated)
            self.config.update(updated)
        if key=='notifications':self.notification_bridge.wake.set()
    def reset_pairing(self):
        with self.lock:
            updated=dict(self.config)
            updated['token']=secrets.token_urlsafe(32)
            if self.config_path:atomic_json(self.config_path,updated)
            self.config.update(updated)
    def remote_input(self,data):
        kind,args=validate_input(data)
        with self.input_lock:
            if not self.feature("input"):raise PermissionError("Enable remote input from the Windows tray icon")
            send_input(kind,args)
    def persist_actions(self,actions):
        updated=dict(self.config);updated['actions']=list(actions.values())
        if self.config_path:atomic_json(self.config_path,updated)
        self.config.update(updated)
    def clear_events(self):
        with self.lock:
            if self.event_path:atomic_json(self.event_path,[])
            self.events.clear()
    def event(self,title,message,source='DeskLink',level='info',event_key=None):
        with self.lock:
            if source=='Shortcuts' and title=='Shortcut sent':return
            if event_key and any(e.get('event_key')==event_key and e.get('source')==source for e in self.events):return
            if source=='Shortcuts' and level=='error':
                for e in self.events:
                    if e.get('source')==source and e.get('title')==title and e.get('message')==str(message)[:800] and time.time()-e.get('time',0)<60:
                        e['count']=e.get('count',1)+1
                        if self.event_path:
                            try:atomic_json(self.event_path,list(self.events))
                            except OSError:LOG.warning('Could not persist alert history')
                        return
            self.counter=max(self.counter+1,int(time.time()*1000))
            self.events.appendleft({'id':self.counter,'time':int(time.time()),'title':str(title)[:120],
                    'message':str(message)[:800],'source':str(source)[:70],'level':str(level)[:20]})
            if event_key:self.events[0]['event_key']=event_key
            if self.event_path:
                try:atomic_json(self.event_path,list(self.events))
                except OSError:LOG.warning('Could not persist alert history')
    def event_list(self):
        with self.lock:
            return [{k:v for k,v in e.items() if k!='event_key'} for e in self.events]
    def metrics(self):
        with self.lock:
            self.last_dashboard=time.monotonic()
            return dict(self.stats)
    def dashboard_active(self):
        return time.monotonic()-self.last_dashboard<12
    def status(self,include_metrics=True):
        with self.lock:
            now=time.monotonic()
            if self.feature('context') and now-self.foreground_at>1.5:
                self.foreground_cache=foreground_program();self.foreground_at=now
            foreground=self.foreground_cache if self.feature('context') else ''
            result={'name':self.config['name'],'version':VERSION,
                'actions':self._public_actions(),
                'features':{k:self.feature(k) for k in FEATURES},'foreground':foreground}
            if include_metrics:
                self.last_dashboard=now;result['metrics']=dict(self.stats)
            return result
    def alerts(self,windows=False,after=None):
        events=self.event_list()
        if after is not None:events=[e for e in events if e['id']>after]
        result={'events':events}
        if windows:result['windows']=notification_snapshot() if self.feature('notifications') else {'state':'disabled','items':[]}
        return result
    def public_actions(self):
        with self.lock:return self._public_actions()
    def _public_actions(self):
        return [{k:a[k] for k in ('id','name','icon','confirm','custom','editor','context','auto_icon') if k in a} for a in self.actions.values()]
    def health_alert(self,key,active,title,message):
        if active and key not in self.thresholds:
            self.thresholds.add(key)
            now=time.monotonic()
            if now-self.last_alert.get(key,-3600)>=300:
                self.last_alert[key]=now;self.event(title,message,'System','warning')
        elif not active:
            self.thresholds.discard(key)
    def note_asus_change(self,patch):
        # Confirmed firmware state is visible immediately and cannot be overwritten
        # by an already in-flight hardware sample.
        if not patch:return
        with self.lock:
            self.hardware_revision+=1
            for snapshot in (self.hardware,self.stats):
                snapshot['asus']={**snapshot.get('asus',{}),**patch}
                if patch.get('eco')==1:
                    gpus=[{**g,**({'usage':None,'temp':None,'used_mib':None,'shared_used_mib':None,'source':'ASUS Eco mode (disabled)'} if g.get('kind')=='discrete' else {})} for g in snapshot.get('gpus',[])]
                    snapshot['gpus']=gpus
                    snapshot['gpu']=next((g for g in gpus if g.get('kind')=='discrete'),gpus[0] if gpus else None)
            self.hardware_wake.set()

    def request_refresh(self,timeout=3.2):
        # Coalesce repeated requests. Wake the existing sampler instead of
        # launching a second competing hardware poll or waking a sleeping GPU.
        with self.refresh_condition:
            now=time.monotonic()
            self.last_dashboard=now
            if now-self.refresh_at>=3:
                self.refresh_at=now;self.refresh_target=self.hardware_generation+1
                self.hardware_wake.set()
            target=self.refresh_target
            ready=self.refresh_condition.wait_for(lambda:self.stats_hardware_generation>=target or self.stop.is_set(),timeout)
            return bool(ready and self.stats_hardware_generation>=target)
    def collect(self):
        psutil.cpu_percent(None)
        previous=psutil.net_io_counters(); previous_t=time.monotonic()
        while not self.stop.wait(1.0 if self.dashboard_active() else 3.0):
            try:
                mem=psutil.virtual_memory(); disk=psutil.disk_usage(os.environ.get('SystemDrive','C:')+'\\' if WIN else '/')
                try:batt=psutil.sensors_battery()
                except (OSError,AttributeError):batt=None
                with self.lock:self.children=[p for p in self.children if p.poll() is None]
                net=psutil.net_io_counters(); now=time.monotonic(); elapsed=max(now-previous_t,0.001)
                with self.lock:hardware=dict(self.hardware);revision=self.hardware_revision;generation=self.hardware_generation
                if hardware.get('sample_time') and time.time()-hardware['sample_time']>60:hardware={}
                gpus=hardware.get('gpus',[])
                gpu=next((g for g in gpus if g.get('kind')=='discrete'),gpus[0] if gpus else None)
                cpu_temp=hardware.get('cpu_temp')
                if cpu_temp is None and hasattr(psutil,'sensors_temperatures'):
                    try:
                        temps=psutil.sensors_temperatures()
                        for name in ('coretemp','k10temp','cpu_thermal'):
                            if name in temps and temps[name]:cpu_temp=max(i.current for i in temps[name]);break
                    except (OSError,AttributeError):pass
                data={'device':hardware.get('device',{}),'cpu':{'usage':psutil.cpu_percent(None),'temp':cpu_temp,'cores':psutil.cpu_count(logical=True),'name':hardware.get('device',{}).get('cpu_name','')},
                    'memory':{'usage':mem.percent,'used':mem.used,'total':mem.total},'gpu':gpu,'gpus':gpus,
                    'asus':hardware.get('asus',{'available':False}),'sensors':{'lhm_connected':hardware.get('lhm_connected',False),'cpu_temp_source':hardware.get('cpu_temp_source'),'nvidia_smi':hardware.get('nvidia_smi',False),'nvidia_status':hardware.get('nvidia_status'),'hardware_sample_time':hardware.get('sample_time')},
                    'disk':{'usage':disk.percent,'used':disk.used,'total':disk.total},
                    'battery':None if batt is None else {'percent':batt.percent,'plugged':batt.power_plugged},
                    'network':{'up':max(0,(net.bytes_sent-previous.bytes_sent)/elapsed) if net and previous else None,'down':max(0,(net.bytes_recv-previous.bytes_recv)/elapsed) if net and previous else None},'sample_time':int(time.time())}
                with self.lock:
                    if revision!=self.hardware_revision:
                        data['asus']=self.hardware.get('asus',{})
                        gpus=data['gpus']=self.hardware.get('gpus',[])
                        data['gpu']=next((g for g in gpus if g.get('kind')=='discrete'),gpus[0] if gpus else None)
                    self.stats=data
                    self.stats_hardware_generation=generation
                    self.refresh_condition.notify_all()
                    if now-self.last_history>=5:
                        self.last_history=now
                        self.history.append({'time':data['sample_time'],'cpu':data['cpu']['usage'],'ram':mem.percent,
                            'gpus':{g['id']:g.get('usage') for g in gpus}})
                previous=net;previous_t=now
                limits=self.config.get('alerts',{})
                self.health_alert('ram',mem.percent>=limits.get('ram_percent',90),'High memory usage',f'RAM usage is {mem.percent:.0f}%.')
                self.health_alert('disk',disk.percent>=limits.get('disk_percent',95),'Storage nearly full',f'System drive is {disk.percent:.0f}% full.')
                self.health_alert('battery',batt is not None and not batt.power_plugged and batt.percent<=limits.get('battery_percent',15),'Laptop battery low',f'Battery is {batt.percent:.0f}%.' if batt else '')
                cpu_limit=limits.get('cpu_temp_c')
                if isinstance(cpu_limit,(int,float)) and cpu_temp is not None:self.health_alert('cpu_temp',cpu_temp>=cpu_limit,'CPU temperature alert',f'CPU temperature: {cpu_temp:.0f}°C.')
                gpu_limit=limits.get('gpu_temp_c')
                if isinstance(gpu_limit,(int,float)):
                    for adapter in gpus:
                        value=adapter.get('temp')
                        if value is not None:self.health_alert('gpu_temp_'+adapter['id'],value>=gpu_limit,'GPU temperature alert',f'{adapter["name"]}: {value:.0f}°C.')
            except Exception:
                LOG.exception('Metric collection failed')
    def run_action(self,action_id,confirmed=False,expected=None):
        with self.lock:
            action=self.actions.get(action_id)
            if not action:return False,'Unknown shortcut'
            if expected is not None and action_digest(action)!=expected:return False,'Macro shortcut changed; edit and approve the macro again'
            if action.get('confirm') and confirmed is not True:return False,'Confirmation required'
            if action.get('kind')=='launch' and len(self.children)>=64:
                self.children=[p for p in self.children if p.poll() is None]
                if len(self.children)>=64:return False,'Too many active launched programs'
            now=time.monotonic()
            if now-self.last_action.get(action_id,0)<0.45:return False,'Slow down and retry'
            self.last_action[action_id]=now
        try:
            kind=action['kind']
            if kind=='macro':
                if not self.macro_lock.acquire(False):return False,'Another macro is running'
                refs=action.get('steps',[])
                if not isinstance(refs,list) or not 1<=len(refs)<=8:
                    self.macro_lock.release();return False,'Invalid macro'
                with self.lock:
                    valid=all(isinstance(r,dict) and isinstance(r.get('id'),str) and (a:=self.actions.get(r['id'])) and a.get('kind')!='macro' and not a.get('confirm') and action_digest(a)==r.get('digest') for r in refs)
                if not valid:self.macro_lock.release();return False,'Macro shortcut changed; edit and approve the macro again'
                def run_macro():
                    try:
                        for ref in refs:
                            if self.stop.is_set():break
                            ok,message=self.run_action(ref['id'],expected=ref['digest'])
                            if not ok:
                                self.event('Macro stopped',action['name']+': '+message,'Shortcuts','error');break
                            if self.stop.wait(.5):break
                    finally:self.macro_lock.release()
                threading.Thread(target=run_macro,daemon=True).start()
            elif kind=='launch':
                args=action['args']
                if not isinstance(args,list) or not args or any(not isinstance(a,str) for a in args):raise ValueError('Invalid shortcut configuration')
                child=subprocess.Popen(args,shell=False,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                with self.lock:self.children.append(child)
            elif kind=='open' and WIN:os.startfile(action['target'])
            elif kind=='hotkey':keyboard_send(action['key'])
            elif kind=='lock' and WIN:
                import ctypes
                if not ctypes.windll.user32.LockWorkStation():raise OSError('Windows refused to lock')
            elif kind=='media' and WIN:
                import ctypes
                keys={'mute':0xAD,'down':0xAE,'up':0xAF,'next':0xB0,'prev':0xB1,'playpause':0xB3}
                vk=keys[action['key']];ctypes.windll.user32.keybd_event(vk,0,0,0);ctypes.windll.user32.keybd_event(vk,0,2,0)
            else:raise ValueError('Shortcut type unavailable')
            return True,'OK'
        except (OSError,ValueError,KeyError) as exc:
            LOG.warning('Shortcut failed: %s',exc)
            self.event('Shortcut failed',f'{action.get("name",action_id)}: check the host configuration.','Shortcuts','error')
            return False,'Shortcut failed. Check host configuration.'

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    server_version='DeskLink'
    def setup(self):
        super().setup(); self.connection.settimeout(30)
    def log_message(self,fmt,*args):LOG.debug('Request from %s: %s',self.address_string(),getattr(self,'command','unknown'))
    @property
    def state(self):return self.server.state
    def respond(self,status,obj):
        self.close_connection=True
        payload=json.dumps(obj,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(payload)))
        self.send_header('Connection','close');self.end_headers();self.wfile.write(payload)
    def authorized(self):
        auth=self.headers.get('Authorization','')
        if not hmac.compare_digest(auth.encode('utf-8'), ('Bearer '+self.state.config['token']).encode('utf-8')):
            self.respond(401,{'error':'Unauthorized'});return False
        return True
    def content_length(self):
        values=self.headers.get_all('Content-Length',[])
        if self.headers.get('Transfer-Encoding') or len(values)!=1:raise ValueError('A single Content-Length is required')
        return int(values[0])
    def body(self):
        length=self.content_length()
        if not 0<=length<=65536:raise ValueError('Invalid body length')
        data=self.rfile.read(length)
        if len(data)!=length:raise ValueError('Incomplete body')
        result=json.loads(data.decode('utf-8'))
        if not isinstance(result,dict):raise ValueError('Expected JSON object')
        return result
    def do_GET(self):
        if not self.authorized():return
        path=urlparse(self.path).path
        if path=='/api/status':
            self.respond(200,self.state.status())
        elif path=='/api/overview':
            query=parse_qs(urlparse(self.path).query)
            fresh=self.state.request_refresh() if query.get('fresh',['0'])[0]=='1' else None
            result=self.state.status(query.get('metrics',['1'])[0]=='1')
            if fresh is not None:result['refresh']={'hardware_updated':fresh}
            if query.get('events',['0'])[0]=='1':result.update(self.state.alerts(query.get('windows',['0'])[0]=='1'))
            self.respond(200,result)
        elif path=='/api/alerts':
            query=parse_qs(urlparse(self.path).query)
            try:after=int(query['after'][0]) if 'after' in query else None
            except ValueError:self.respond(400,{'error':'Invalid alert cursor'});return
            self.respond(200,self.state.alerts(query.get('windows',['0'])[0]=='1',after))
        elif path=='/api/history':
            q=parse_qs(urlparse(self.path).query).get('minutes',['5'])[0]
            if q not in ('5','30'):self.respond(400,{'error':'History range must be 5 or 30 minutes'});return
            cutoff=time.time()-int(q)*60
            with self.state.lock:points=[p for p in self.state.history if p['time']>=cutoff]
            self.respond(200,{'points':points})
        elif path=='/api/processes':
            if not self.state.feature('processes'):self.respond(403,{'error':'Enable process statistics in the Windows tray'});return
            self.respond(200,{'processes':self.state.processes.top()})
        elif path=='/api/media':
            if not self.state.feature('media'):self.respond(403,{'error':'Enable media volume controls in the Windows tray'});return
            try:self.respond(200,{**volume(),"session":media_session()})
            except Exception:self.respond(503,{'error':'Default Windows audio endpoint unavailable'})
        elif path=='/api/events':self.respond(200,{'events':self.state.event_list()})
        elif path=='/api/clipboard':
            if not self.state.feature('clipboard'):self.respond(403,{'error':'Enable clipboard sharing in the Windows tray'});return
            try:self.respond(200,clipboard_read())
            except Exception:self.respond(503,{'error':'Clipboard is busy or unavailable'})
        elif path=='/api/windows-notifications':
            self.respond(200,notification_snapshot() if self.state.feature('notifications') else {'state':'disabled','items':[]})
        elif path=='/api/files':
            if not self.state.feature('files'):self.respond(403,{'error':'Enable file transfers in the Windows tray'});return
            try:self.respond(200,{'files':self.state.transfers.list(),'max_bytes':MAX_FILE})
            except OSError:self.respond(503,{'error':'Transfer folder unavailable'})
        elif path=='/api/files/download':
            if not self.state.feature('files'):self.respond(403,{'error':'Enable file transfers in the Windows tray'});return
            if not self.state.transfers.download_slots.acquire(blocking=False):self.respond(429,{'error':'Two downloads are already in progress'});return
            try:
                name=parse_qs(urlparse(self.path).query).get('name',[''])[0];file=self.state.transfers.download(name)
                with file.open('rb') as stream:
                    size=os.fstat(stream.fileno()).st_size
                    if size>MAX_FILE:raise ValueError('File exceeds transfer limit')
                    self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Length',str(size));self.send_header('Cache-Control','no-store');self.send_header('Connection','close');self.end_headers();self.close_connection=True
                    remaining=size
                    while remaining:
                        data=stream.read(min(65536,remaining))
                        if not data:break
                        self.wfile.write(data);remaining-=len(data)
            except ValueError as exc:self.respond(400,{'error':str(exc)})
            except OSError:self.close_connection=True
            finally:self.state.transfers.download_slots.release()
        elif path=='/api/shortcut-icon':
            ident=parse_qs(urlparse(self.path).query).get('id',[''])[0]
            with self.state.lock:action=self.state.actions.get(ident)
            # No arbitrary path or URL accepted by this endpoint.
            data=icon_for_action(action) if action else None
            self.respond(200,{'png':data}) if data else self.respond(404,{'error':'Icon unavailable'})
        elif path=='/api/catalog':self.respond(200,{'apps':self.state.shortcut_manager.list_apps()})
        elif path.startswith('/api/approval/'):
            try:self.respond(200,self.state.shortcut_manager.approval(path.rsplit('/',1)[-1]))
            except ValueError as exc:self.respond(404,{'error':str(exc)})
        else:self.respond(404,{'error':'Not found'})
    def do_POST(self):
        if not self.authorized():return
        path=urlparse(self.path).path
        try:
            if path=='/api/files/upload':
                if not self.state.feature('files'):self.respond(403,{'error':'Enable file transfers in the Windows tray'});return
                name=parse_qs(urlparse(self.path).query).get('name',[''])[0];length=self.content_length()
                self.respond(200,self.state.transfers.upload(name,self.rfile,length));return
            data=self.body()
            if path=='/api/action':
                aid=data.get('id','')
                if not isinstance(aid,str):raise ValueError('Invalid action ID')
                success,message=self.state.run_action(aid,data.get('confirmed') is True)
                self.respond(200 if success else 409 if message=='Confirmation required' else 400,{'ok':success,'message':message})
            elif path=='/api/asus':
                self.respond(200,self.state.asus.apply(data))
            elif path=='/api/media':
                if not self.state.feature('media'):self.respond(403,{'error':'Enable media volume controls in the Windows tray'});return
                try:self.respond(200,volume(data.get('action'),data.get('value')))
                except ValueError:raise
                except Exception:self.respond(503,{'error':'Default Windows audio endpoint unavailable'})
            elif path=='/api/input':
                if not self.state.feature('input'):self.respond(403,{'error':'Enable remote input in the Windows tray'});return
                self.state.remote_input(data);self.respond(200,{'ok':True})
            elif path=='/api/clipboard':
                if not self.state.feature('clipboard'):self.respond(403,{'error':'Enable clipboard sharing in the Windows tray'});return
                try:clipboard_write(data.get('text'));self.respond(200,{'ok':True})
                except ValueError:raise
                except Exception:self.respond(503,{'error':'Clipboard is busy or unavailable'})
            elif path=='/api/shortcuts/save':self.respond(200,self.state.shortcut_manager.save(data))
            elif path.startswith('/api/approval/') and path.endswith('/cancel'):
                self.respond(200,self.state.shortcut_manager.cancel(path.split('/')[-2]))
            elif path=='/api/shortcuts/delete':self.respond(200,self.state.shortcut_manager.delete(data.get('id')))
            elif path=='/api/events/clear':
                if data.get('confirmed') is not True:self.respond(409,{'error':'Confirmation required'});return
                self.state.clear_events();self.respond(200,{'ok':True})
            elif path=='/api/event':
                if not ipaddress.ip_address(self.client_address[0]).is_loopback:
                    self.respond(403,{'error':'Only host-local integrations can publish events'});return
                if not isinstance(data.get('title'),str) or not data['title'].strip():raise ValueError('A title is required')
                if any(not isinstance(data.get(k,''),str) for k in ('message','source','level')):raise ValueError('Event fields must be text')
                level=data.get('level','info')
                if level not in ('info','warning','error','success'):raise ValueError('Invalid event level')
                key=data.get('event_key')
                if key is not None and (not isinstance(key,str) or not 1<=len(key)<=128):raise ValueError('Invalid event key')
                self.state.event(data['title'],data.get('message',''),data.get('source','Integration'),level,key)
                self.respond(200,{'ok':True})
            else:self.respond(404,{'error':'Not found'})
        except PermissionError as exc:self.respond(403,{'error':str(exc)[:150]})
        except (ValueError,UnicodeError,TypeError) as exc:self.respond(400,{'error':str(exc)[:150]})
        except (BrokenPipeError,ConnectionResetError,TimeoutError):self.close_connection=True
        except OSError as exc:LOG.warning("Request failure: %s",exc);self.respond(500,{'error':'Unable to save on the host'})

class Server(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=not WIN
    request_queue_size=24
    def __init__(self,addr,state,cert,key):
        self.state=state;self.slots=threading.BoundedSemaphore(16)
        super().__init__(addr,Handler)
        self.tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.minimum_version=ssl.TLSVersion.TLSv1_2
        self.tls.load_cert_chain(cert,key)
    def server_bind(self):
        if WIN:self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()
    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request);return
        try:super().process_request(request,client_address)
        except BaseException:self.slots.release();raise
    def process_request_thread(self,request,client_address):
        try:
            request.do_handshake()
            super().process_request_thread(request,client_address)
        except (OSError,ssl.SSLError):self.shutdown_request(request)
        finally:self.slots.release()
    def handle_error(self,request,client_address):
        if not isinstance(sys.exc_info()[1],(ConnectionError,TimeoutError,ssl.SSLError)):super().handle_error(request,client_address)
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(5)
        try:return self.tls.wrap_socket(sock,server_side=True,do_handshake_on_connect=False),addr
        except Exception:sock.close();raise

def configure_console(state, read=None, write=None):
    """Manage host-only permissions before launching; don't require a tray or Tk."""
    read=read or input;write=write or print
    keys=list(FEATURE_LABELS)
    while True:
        write('\nDeskLink — Windows permissions')
        write('Only enable features you want paired phones to use.')
        for index,key in enumerate(keys,1):
            write(f"  {index}. [{'ON ' if state.feature(key) else 'OFF'}] {FEATURE_LABELS[key]}")
        write('  S. Start DeskLink     Q. Quit (saved changes are kept)')
        try:choice=read('Choose an option: ').strip().lower()
        except (EOFError,KeyboardInterrupt):return False
        if choice=='s':return True
        if choice=='q':return False
        if not choice.isdecimal() or len(choice)>2 or not 1<=int(choice)<=len(keys):
            write('Choose a listed number, S, or Q.');continue
        key=keys[int(choice)-1];enable=not state.feature(key)
        if enable:
            try:confirmed=read(f'Allow {FEATURE_LABELS[key]} on paired devices? [y/N] ').strip().lower()
            except (EOFError,KeyboardInterrupt):return False
            if confirmed!='y':continue
        try:state.set_feature(key,enable)
        except (OSError,ValueError) as exc:write(f'Could not save setting: {exc}')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home',type=Path,default=HOME);parser.add_argument('--bind',default='0.0.0.0');parser.add_argument('--port',type=int)
    parser.add_argument('--tray',action='store_true');parser.add_argument('--configure',action='store_true',help='Configure local permissions, then start the host');parser.add_argument('--reset-pairing',action='store_true');parser.add_argument('--verbose',action='store_true')
    args=parser.parse_args(argv)
    if args.configure and args.tray:parser.error('--configure requires a console; do not combine with --tray')
    args.home.mkdir(parents=True,exist_ok=True)
    options={'level':logging.DEBUG if args.verbose else logging.WARNING}
    if args.tray:options['handlers']=[RotatingFileHandler(args.home/'host.log',maxBytes=512*1024,backupCount=1,encoding='utf-8')]
    logging.basicConfig(**options)
    config=ensure_config(args.home);cert,key,pin=certificate(args.home)
    state=State(config,args.home)
    try:server=Server((args.bind,args.port or config['port']),state,cert,key)
    except OSError as exc:
        if args.configure:
            print(f'Cannot open DeskLink port ({exc}). Stop the currently running DeskLink host before configuring and try again.')
            return
        raise
    # Reserve the normal port before editing live permissions. If an existing
    # server owns it, configuration is refused rather than overwriting settings.
    if args.configure and not configure_console(state):
        server.server_close();return
    if args.reset_pairing:state.reset_pairing()
    port=server.server_address[1]
    def pairing_text():return f"DeskLink {VERSION} — {config['name']}\n"+"\n".join(f"{ip}:{port} [{interface}]" for _,interface,ip in get_addresses())+f"\n\nPairing key: {config['token']}\nCertificate fingerprint: {pin}\nConfig: {args.home / 'config.json'}"
    if not args.tray and sys.stdout is not None:print(pairing_text()+'\nKeep this window open. If the tray menu is unavailable, stop the host and run DeskLink.exe --configure in a terminal.',flush=True)
    if WIN:threading.Thread(target=state.notification_bridge.run,daemon=True).start()
    threading.Thread(target=discovery_loop,args=(state,port,pin,args.bind),daemon=True).start()
    if WIN and getattr(sys,'frozen',False):
        try:
            from tray import startup_enabled,set_startup
            if startup_enabled():set_startup(True,state,server)
        except OSError:LOG.warning('Could not migrate Windows startup registration')
    if WIN:threading.Thread(target=run_tray,args=(state,server,pairing_text),daemon=True).start()
    thread=threading.Thread(target=state.collect,daemon=True);thread.start()
    threading.Thread(target=state.hw_reader.run,args=(state,),daemon=True).start()
    try:server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:pass
    finally:state.stop.set();state.notification_bridge.wake.set();server.server_close()

if __name__=='__main__':main()
