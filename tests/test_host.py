import hashlib
import http.client
import json
import os
from pathlib import Path
import ssl
import sys
import tempfile
import threading
import time
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'host'))
from desklink import ensure_config,certificate,State,Server

class HostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.home=Path(cls.temp.name)
        cls.conf=ensure_config(cls.home)
        cls.output=cls.home/'ran.txt'
        cls.conf['actions']=[{'id':'test','name':'Test action','kind':'launch','icon':'code','args':[sys.executable,'-c',f'from pathlib import Path;Path({str(cls.output)!r}).write_text("ok")'],'confirm':True}]
        cert,key,cls.pin=certificate(cls.home);cls.state=State(cls.conf,cls.home)
        cls.server=Server(('127.0.0.1',0),cls.state,cert,key)
        cls.port=cls.server.server_address[1]
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.metrics=threading.Thread(target=cls.state.collect,daemon=True);cls.metrics.start()
    @classmethod
    def tearDownClass(cls):
        cls.state.stop.set();cls.server.shutdown();cls.server.server_close();cls.thread.join(2);cls.metrics.join(3);cls.temp.cleanup()
    def call(self,path,body=None,token=True):
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);context.check_hostname=False;context.verify_mode=ssl.CERT_NONE
        c=http.client.HTTPSConnection('127.0.0.1',self.port,context=context,timeout=8);c.connect()
        self.assertEqual(hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest(),self.pin)
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+self.conf['token']
        c.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body),headers);r=c.getresponse();data=json.loads(r.read());status=r.status;c.close();return status,data
    def test_auth_required(self):
        self.assertEqual(self.call('/api/status',token=False)[0],401)
    def test_manual_refresh_authentication_and_response(self):
        from unittest.mock import patch
        path='/api/overview?metrics=1&fresh=1'
        with patch.object(self.state,'request_refresh',return_value=True) as refresh:
            self.assertEqual(self.call(path,token=False)[0],401)
            refresh.assert_not_called()
            status,data=self.call(path)
            self.assertEqual(status,200)
            self.assertTrue(data['refresh']['hardware_updated'])
            self.assertIn('metrics',data)
            refresh.assert_called_once()
    def test_metrics_and_public_actions(self):
        deadline=time.monotonic()+5
        while not self.state.metrics() and time.monotonic()<deadline:time.sleep(.1)
        status,data=self.call('/api/status');self.assertEqual(status,200);self.assertIn('cpu',data['metrics']);self.assertIn('memory',data['metrics']);self.assertNotIn('args',data['actions'][0]);self.assertNotIn('token',data)
    def test_action_confirmation_then_run(self):
        self.assertEqual(self.call('/api/action',{'id':'test'})[0],409)
        self.assertEqual(self.call('/api/action',{'id':'not-configured','args':['unsafe']})[0],400)
        self.assertEqual(self.call('/api/action',{'id':'test','confirmed':True})[0],200)
        deadline=time.monotonic()+4
        while not self.output.exists() and time.monotonic()<deadline:time.sleep(.05)
        self.assertEqual(self.output.read_text(),'ok')
    def test_event_publish_and_persistence(self):
        self.assertEqual(self.call('/api/event',{'title':'Hermes done','message':'Task successful','source':'Hermes'})[0],200)
        data=self.call('/api/events')[1];self.assertTrue(any(e['title']=='Hermes done' for e in data['events']))
        state=State(self.conf,self.home);self.assertTrue(any(e['title']=='Hermes done' for e in state.event_list()))
    def test_shortcut_api_crud_and_auth(self):
        payload={'name':'Example','icon':'globe','type':'website','target':'https://example.com'}
        self.assertEqual(self.call('/api/shortcuts/save',payload,token=False)[0],401)
        code,data=self.call('/api/shortcuts/save',payload);self.assertEqual(code,200);self.assertEqual(data['status'],'saved');aid=data['id']
        self.assertTrue(any(a['id']==aid for a in self.call('/api/status')[1]['actions']))
        payload.update(id=aid,name='Renamed');self.assertEqual(self.call('/api/shortcuts/save',payload)[0],200)
        self.assertEqual(self.call('/api/shortcuts/delete',{'id':'test'})[0],400)
        self.assertEqual(self.call('/api/shortcuts/delete',{'id':aid})[0],200)
        self.assertFalse(any(a['id']==aid for a in self.call('/api/status')[1]['actions']))
    def test_shortcut_icon_endpoint_authenticated_saved_id_only(self):
        from unittest.mock import patch
        with patch('desklink.icon_for_action', return_value='png') as extract:
            self.assertEqual(self.call('/api/shortcut-icon?id=test',token=False)[0],401)
            self.assertEqual(self.call('/api/shortcut-icon?path=C:/Windows/test.exe')[0],404)
            self.assertEqual(self.call('/api/shortcut-icon?id=not-configured')[0],404)
            extract.assert_not_called()
            self.assertEqual(self.call('/api/shortcut-icon?id=test'),(200,{'png':'png'}))
            extract.assert_called_once_with(self.state.actions['test'])
    def test_auto_icon_preference_persisted_and_public(self):
        payload={'name':'Auto icon','icon':'globe','type':'website','target':'https://example.com','auto_icon':True}
        code,data=self.call('/api/shortcuts/save',payload);self.assertEqual(code,200)
        aid=data['id']
        try:
            action=next(a for a in self.call('/api/status')[1]['actions'] if a['id']==aid)
            self.assertIs(action['auto_icon'],True)
            self.assertEqual(self.call('/api/shortcuts/save',{**payload,'id':aid,'auto_icon':False})[0],200)
            self.assertIs(self.state.actions[aid]['auto_icon'],False)
        finally:self.call('/api/shortcuts/delete',{'id':aid})
    def test_clear_requires_confirmation(self):
        self.assertEqual(self.call('/api/events/clear',{})[0],409)
        self.assertEqual(self.call('/api/events/clear',{'confirmed':True})[0],200)
        self.assertEqual(self.call('/api/events')[1]['events'],[])
    def test_pin_persistent(self):
        self.assertEqual(certificate(self.home)[2],self.pin)
    def test_pair_key_reset(self):
        with tempfile.TemporaryDirectory() as td:
            conf=ensure_config(Path(td));new=ensure_config(Path(td),True);self.assertNotEqual(conf['token'],new['token'])
    def test_reject_bad_payload(self):
        self.assertEqual(self.call('/api/action',{'id':[]} )[0],400)
        self.assertEqual(self.call('/api/event',{} )[0],400)

if __name__=='__main__':unittest.main(verbosity=2)
