"""v0.5 host protocol, permission, sensor and macro regression tests."""
import json,time,unittest
from unittest.mock import patch,Mock
import test_v3
from asus import AsusReader,decode,AsusControls
from hardware import HardwareReader
from shortcuts import build_action
from extras import ProcessSampler

class AsusTests(unittest.TestCase):
    def test_decode_rejects_unsupported_bits(self):
        for v in (None,False,-1,0,1,0xffffffff,0x20000,0x30001,'bad'):self.assertIsNone(decode(v))
        self.assertEqual(decode(0x10000),0);self.assertEqual(decode(0x10041),65)
    def test_snapshot_eco_and_fan(self):
        reader=AsusReader()
        values={'operating_mode':2,'eco':1,'mux':1,'cpu_temp':65,'gpu_temp':99,'cpu_fan':27,'gpu_fan':30}
        with patch.object(reader,'connect',return_value=True),patch.object(reader,'read',side_effect=values.get) as read:
            s=reader.snapshot();self.assertEqual(s['operating_mode'],'Silent');self.assertEqual(s['gpu_mode'],'Eco')
            self.assertEqual(s['cpu_temp'],65);self.assertEqual(s['cpu_fan_rpm'],2700);self.assertIsNone(s['gpu_temp']);self.assertIsNone(s['gpu_fan_rpm'])
            self.assertNotIn(unittest.mock.call('gpu_temp'),read.call_args_list)
    def test_verified_set_requires_readback(self):
        reader=AsusReader()
        with patch.object(reader,'call',return_value=1),patch.object(reader,'read',return_value=2):reader.set_verified('operating_mode',2)
        with patch.object(reader,'call',return_value=0):
            with self.assertRaises(ValueError):reader.set_verified('operating_mode',2)
        with patch.object(reader,'call',return_value=1),patch.object(reader,'read',return_value=0),patch('asus.time.sleep'):
            with self.assertRaises(ValueError):reader.set_verified('operating_mode',2)
    def test_prefers_asus_avoids_lhm(self):
        r=HardwareReader({'gpu_monitor':False})
        with patch.object(r.asus,'snapshot',return_value={'available':True,'cpu_temp':53}),patch.object(r,'lhm') as lhm,patch('hardware.WIN',True):
            s=r.sample()
            self.assertEqual(s['cpu_temp'],53);self.assertEqual(s['cpu_temp_source'],'ASUS firmware');lhm.assert_not_called()
    def test_nvidia_not_polled_in_eco(self):
        r=HardwareReader({'gpu_monitor':True,'nvidia_poll':True,'nvidia_idle_poll':True});r.nvidia='nvidia-smi'
        r.adapters=[{'id':'d','name':'RTX','kind':'discrete','vendor':'NVIDIA'}]
        with patch.object(r.asus,'snapshot',return_value={'available':True,'eco':1,'cpu_temp':50}),patch('hardware.dxgi_adapters',return_value=[]),patch('hardware.subprocess.run') as run:
            s=r.sample();run.assert_not_called();self.assertEqual(s['gpus'][0]['source'],'ASUS Eco mode (disabled)');self.assertIsNone(s['gpus'][0]['usage'])
    def test_gpu_handoff_never_claims_switch(self):
        state=Mock();state.feature.return_value=True
        with patch('asus.WINDOWS',True),patch('asus.open_armoury') as launch:
            result=AsusControls(state).apply({'kind':'gpu','value':'Ultimate','confirmed':True})
            self.assertTrue(result['handoff']);launch.assert_called_once()
            with self.assertRaises(ValueError):AsusControls(state).apply({'kind':'gpu','value':'arbitrary','confirmed':True})
    def test_macro_references(self):
        a={'id':'a','name':'A','kind':'hotkey','key':'Ctrl+S'}
        b={'id':'b','name':'B','kind':'lock','confirm':True}
        data={'name':'Macro','icon':'bolt','type':'macro','steps':['a']}
        result,approve=build_action(data,{},actions={'a':a,'b':b})
        self.assertTrue(approve);self.assertTrue(result['confirm']);self.assertEqual(result['steps'][0]['id'],'a')
        for steps in ([],['b'],['missing'],['a']*9,[{}]):
            with self.assertRaises(ValueError):build_action({**data,'steps':steps},{},actions={'a':a,'b':b})
    def test_process_sampler_bounds(self):
        p=ProcessSampler();out=p.top();self.assertLessEqual(len(out),8)
        self.assertEqual(p.top(),out)
        for item in out:self.assertEqual(set(item),{'name','cpu','memory'})

class NewNetworkTests(test_v3.NetworkTests):
    test_new_features_default_off_and_no_remote_toggle=None
    test_local_enable_persists=None
    test_authenticated_streaming_file_round_trip=None
    test_mirroring_disabled_returns_no_content=None
    def test_endpoints_auth_and_opt_in(self):
        for path in ('/api/media','/api/processes','/api/history'):
            self.assertEqual(self.request(path,token=False)[0],401)
        for path in ('/api/media','/api/processes'):self.assertEqual(self.request(path)[0],403)
        self.assertEqual(self.request('/api/asus',b'{"kind":"operating","value":"Silent","confirmed":true}')[0],403)
        self.state.set_feature('processes',True);self.assertIn('processes',self.request('/api/processes')[1])
        self.state.set_feature('media',True)
        with patch('desklink.volume',return_value={'volume':50,'muted':False}),patch('desklink.media_session',return_value={'available':False}):
            self.assertEqual(self.request('/api/media')[1]['volume'],50)
    def test_bounded_history_range(self):
        now=int(time.time())
        self.state.history.extend([{'time':now-700,'cpu':10},{'time':now-60,'cpu':20}])
        self.assertEqual(len(self.request('/api/history?minutes=5')[1]['points']),1)
        self.assertEqual(len(self.request('/api/history?minutes=30')[1]['points']),2)
        self.assertEqual(self.request('/api/history?minutes=1000')[0],400)
    def test_macro_change_stops_before_dispatch(self):
        a={'id':'a','name':'A','kind':'hotkey','key':'Ctrl+S'}
        macro,_=build_action({'name':'Macro','icon':'bolt','type':'macro','steps':['a']},{},actions={'a':a})
        self.state.actions={'a':{**a,'key':'Ctrl+P'},macro['id']:macro}
        with patch('desklink.keyboard_send') as send:
            self.assertFalse(self.state.run_action(macro['id'],True)[0]);send.assert_not_called()
