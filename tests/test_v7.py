"""Regression coverage for the FX507VV diagnostic and immediate mode state."""
import tempfile, unittest
from pathlib import Path
from unittest.mock import patch,Mock
import test_host
from desklink import State,ensure_config
from asus import AsusReader,AsusControls,operating_state,request_packet
from hardware import HardwareReader

class AsusModeTests(unittest.TestCase):
    def test_reported_code_three_readable_not_writable(self):
        r=AsusReader()
        values={'operating_mode':3,'eco':1,'mux':1,'cpu_temp':79,'cpu_fan':0}
        with patch.object(r,'connect',return_value=True),patch.object(r,'read',side_effect=values.get):
            response=r.snapshot()
        self.assertEqual(response['operating_mode_code'],3)
        self.assertIsNone(response['operating_mode']);self.assertEqual(response['operating_mode_readback'],'unreported')
        self.assertEqual(set(response['operating_modes']),{'Silent','Performance','Turbo'})
        self.assertEqual(response['cpu_temp'],79)
        with self.assertRaises(ValueError):request_packet('DEVS','operating_mode',3)
        self.assertEqual(operating_state(99)['operating_modes'],[])
    def test_apply_from_three_with_verified_readback(self):
        r=AsusReader();state=Mock();state.feature.return_value=True
        # Simulate the exact read value from the report and a later matching readback.
        with patch('asus.WINDOWS',True),patch('asus.AsusReader',return_value=r),patch('asus.time.sleep'),patch.object(r,'read',side_effect=[3,0,2]),patch.object(r,'call',return_value=1) as call:
            # pywin32 imports are Windows-only, mocked without modifying host requirements.
            import sys,types
            com=types.ModuleType('pythoncom');com.CoInitialize=Mock();com.CoUninitialize=Mock()
            win=types.ModuleType('win32com');win.__path__=[];client=types.ModuleType('win32com.client');client.Dispatch=Mock();win.client=client
            with patch.dict(sys.modules,{'pythoncom':com,'win32com':win,'win32com.client':client}):
                result=AsusControls(state).apply({'kind':'operating','value':'Silent','confirmed':True})
            self.assertEqual(result['asus']['operating_mode'],'Silent');self.assertEqual(result['asus']['operating_mode_code'],2)
            call.assert_called_once_with('DEVS','operating_mode',2)
    def test_mode_patch_clears_stale_dgpu_and_wakes_collector(self):
        with tempfile.TemporaryDirectory() as temp:
            state=State(ensure_config(Path(temp)),Path(temp));gpu={'id':'d','kind':'discrete','usage':20,'temp':55,'used_mib':512}
            state.hardware={'asus':{'operating_mode':'Silent'},'gpus':[gpu]}
            state.stats={'asus':{'operating_mode':'Silent'},'gpus':[gpu]}
            state.note_asus_change({'eco':1,'gpu_mode':'Eco'})
            for snapshot in (state.hardware,state.stats):
                self.assertEqual(snapshot['asus']['operating_mode'],'Silent')
                self.assertEqual(snapshot['asus']['gpu_mode'],'Eco')
                self.assertIsNone(snapshot['gpus'][0]['temp'])
                self.assertIsNone(snapshot['gpus'][0]['usage'])
            self.assertEqual(state.hardware_revision,1);self.assertTrue(state.hardware_wake.is_set())
            self.assertEqual(gpu['temp'],55) # immutable previous response
    def test_eco_hidden_device_placeholder(self):
        r=HardwareReader({'gpu_monitor':True,'nvidia_poll':False})
        with patch.object(r.asus,'snapshot',return_value={'available':True,'eco':1,'cpu_temp':79}),patch('hardware.dxgi_adapters',return_value=[]),patch.object(r,'query',return_value=[]):
            result=r.sample()
            self.assertEqual(result['gpus'][0]['kind'],'discrete')
            self.assertEqual(result['gpus'][0]['source'],'ASUS Eco mode (disabled)')
            self.assertIsNone(result['gpus'][0]['usage'])
    def test_direct_standard_reads_once_and_returns_confirmed_patch(self):
        import sys,types
        com=types.ModuleType('pythoncom');com.CoInitialize=Mock();com.CoUninitialize=Mock()
        win=types.ModuleType('win32com');win.__path__=[];client=types.ModuleType('win32com.client');client.Dispatch=Mock();win.client=client
        reader=Mock();reader.read.side_effect={'mux':1,'eco':1}.get
        state=Mock();state.feature.return_value=True
        with patch.dict(sys.modules,{'pythoncom':com,'win32com':win,'win32com.client':client}),patch('asus.WINDOWS',True),patch('asus.AsusReader',return_value=reader):
            result=AsusControls(state).apply({'kind':'gpu','value':'Standard','confirmed':True})
        self.assertEqual(result['asus']['gpu_mode'],'Standard')
        self.assertEqual(reader.read.call_count,2)
        reader.set_verified.assert_called_once_with('eco',0)
