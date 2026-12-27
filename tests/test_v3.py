import hashlib, http.client, io, json, os, socket, ssl, sys, tempfile, threading, time, unittest
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'host'))
from companion import discover_reply, discovery_loop, safe_name, Transfers, validate_input, MAX_FILE, FEATURES
from desklink import State, Server, ensure_config, certificate
from shortcuts import build_action

class CompanionTests(unittest.TestCase):
    def test_discovery_minimal_and_nonce(self):
        pin='a'*64;nonce='b'*32;packet=json.dumps({'type':'desklink-discover-v1','nonce':nonce}).encode()
        r=json.loads(discover_reply(packet,'Laptop',8765,pin));self.assertEqual(r['pin'],pin);self.assertEqual(r['nonce'],nonce);self.assertNotIn('token',r);self.assertNotIn('secret',r)
        for bad in [b'{}',b'[]',b'invalid',b'x'*300,b'{"type":"desklink-discover-v1","nonce":2}']:self.assertIsNone(discover_reply(bad,'Laptop',8765,pin))
    def test_discovery_udp_real(self):
        with tempfile.TemporaryDirectory() as td:
            state=State(ensure_config(Path(td)),Path(td))
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as probe:probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
            thread=threading.Thread(target=discovery_loop,args=(state,8765,'a'*64,'127.0.0.1',port),daemon=True);thread.start()
            try:
                time.sleep(.05)
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
                    s.settimeout(2);s.sendto(b'{"type":"desklink-discover-v1","nonce":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}',('127.0.0.1',port));r=json.loads(s.recv(1024));self.assertEqual(r['port'],8765)
            finally:state.stop.set();thread.join(2)
    def test_file_boundaries_and_collisions(self):
        with tempfile.TemporaryDirectory() as td:
            t=Transfers(Path(td)/'Transfers');a=t.upload('report.txt',io.BytesIO(b'abc'),3);b=t.upload('report.txt',io.BytesIO(b'def'),3);self.assertNotEqual(a['name'],b['name']);self.assertEqual(t.download('report.txt').read_bytes(),b'abc');self.assertEqual(len(t.list()),2)
            for name in ['..','../password','C:\\test','secret:stream','CON','nul.txt','.desklink-part','x.','a/b','a\\b']:
                with self.assertRaises(ValueError):safe_name(name)
            with self.assertRaises(ValueError):t.upload('big.bin',io.BytesIO(b''),MAX_FILE+1)
            with self.assertRaises(ValueError):t.upload('interrupted.bin',io.BytesIO(b'abc'),5)
            self.assertFalse(any('interrupted' in x['name'] for x in t.list()))
            self.assertFalse(any(p.name.endswith('.part') for p in t.folder.iterdir()))
    @unittest.skipIf(os.name=='nt','symlinks may require privileges on Windows')
    def test_symlink_not_exposed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);s=root/'outside.txt';s.write_text('private');t=Transfers(root/'Transfers');t.prepare();(t.folder/'link.txt').symlink_to(s);self.assertEqual(t.list(),[])
            with self.assertRaises(ValueError):t.download('link.txt')
    def test_input_validation(self):
        self.assertEqual(validate_input({'type':'move','dx':10,'dy':-4}),('move',(10,-4)))
        self.assertEqual(validate_input({'type':'key','key':'Ctrl+C'})[0],'key')
        self.assertEqual(validate_input({'type':'text','text':'こんにちは'})[1][0],'こんにちは')
        for bad in [{'type':'move','dx':99999,'dy':0},{'type':'scroll','steps':True},{'type':'key','key':'A+B'},{'type':'shell','command':'x'},{'type':'text','text':'a'*1001}]:
            with self.assertRaises(ValueError):validate_input(bad)
    def test_context_names(self):
        a,needs=build_action({'name':'Web','type':'website','icon':'globe','target':'https://example.com','context':'Code.exe'},{});self.assertEqual(a['context'],'code.exe')
        with self.assertRaises(ValueError):build_action({'name':'Web','type':'website','icon':'globe','target':'https://example.com','context':'C:\\Code.exe'}, {})

class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.home=Path(self.temp.name);self.config=ensure_config(self.home);cert,key,self.pin=certificate(self.home);self.state=State(self.config,self.home);self.server=Server(('127.0.0.1',0),self.state,cert,key);self.port=self.server.server_address[1];self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
    def tearDown(self):self.state.stop.set();self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def request(self,path,body=None,token=True,binary=False,method=None):
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE;c=http.client.HTTPSConnection('127.0.0.1',self.port,context=ctx,timeout=5);c.connect();self.assertEqual(hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest(),self.pin);headers={}
        if token:headers['Authorization']='Bearer '+self.config['token']
        c.request(method or ('POST' if body is not None else 'GET'),path,body,headers);r=c.getresponse();result=r.read();status=r.status;c.close();return status,result if binary else json.loads(result)
    def test_new_features_default_off_and_no_remote_toggle(self):
        status=self.request('/api/status')[1];self.assertTrue(all(not status['features'][k] for k in FEATURES));self.assertEqual(self.request('/api/clipboard')[0],403);self.assertEqual(self.request('/api/files')[0],403);self.assertEqual(self.request('/api/input',b'{"type":"click","button":"left"}')[0],403);self.assertEqual(self.request('/api/windows-notifications')[1]['state'],'disabled');self.assertEqual(self.request('/api/features',b'{"input":true}')[0],404)
    def test_local_enable_persists(self):
        self.state.set_feature('files',True);self.assertTrue(self.request('/api/status')[1]['features']['files']);self.assertTrue(json.loads((self.home/'config.json').read_text())['features']['files']);self.state.set_feature('files',False);self.assertEqual(self.request('/api/files')[0],403)
    def test_authenticated_streaming_file_round_trip(self):
        self.state.set_feature('files',True);payload=os.urandom(300000);path='/api/files/upload?name='+quote('data.bin');self.assertEqual(self.request(path,b'x',token=False)[0],401);code,result=self.request(path,payload);self.assertEqual(code,200);name=result['name'];self.assertEqual(self.request('/api/files/download?name='+quote(name),binary=True),(200,payload));self.assertEqual(self.request('/api/files/download?name=..%2Fconfig.json')[0],400);self.assertEqual(len(self.request('/api/files')[1]['files']),1)
    def test_mirroring_disabled_returns_no_content(self):
        self.assertEqual(self.request('/api/windows-notifications',token=False)[0],401);self.assertEqual(self.request('/api/windows-notifications')[1],{'state':'disabled','items':[]})

if __name__=='__main__':unittest.main()
