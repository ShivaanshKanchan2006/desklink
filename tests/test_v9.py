"""Service-mode and manual-refresh regression cases."""
import tempfile, unittest, threading, time
from pathlib import Path
from unittest.mock import patch, Mock
import test_host
from desklink import State, ensure_config
from asus import AsusReader, AsusControls
import armoury

class ArmouryStateTests(unittest.TestCase):
    def test_service_mode_overrides_ambiguous_firmware_readback(self):
        reader=AsusReader()
        values={'operating_mode':3,'eco':0,'mux':1,'cpu_temp':65}
        with patch('armoury.read_mode_state',return_value={'SelectedMode':4,'EnabledModes':14,'IsLocked':0}),patch('armoury.endpoint',return_value=45),patch.object(reader,'connect',return_value=True),patch.object(reader,'read',side_effect=values.get):
            sample=reader.snapshot()
        self.assertEqual(sample['operating_mode'],'Performance')
        self.assertEqual(sample['operating_mode_code'],3)
        self.assertEqual(sample['operating_mode_source'],'Armoury Crate')
        self.assertEqual(sample['gpu_mode'],'Standard')
    def test_asus_controller_uses_service_not_firmware(self):
        import sys, types
        com=types.ModuleType('pythoncom');win=types.ModuleType('win32com');win.__path__=[]
        client=types.ModuleType('win32com.client');win.client=client
        state=Mock();state.feature.return_value=True
        current={'armoury_service_available':True,'operating_mode':'Performance'}
        selected={'armoury_service_available':True,'operating_mode':'Silent','operating_mode_source':'Armoury Crate'}
        with patch.dict(sys.modules,{'pythoncom':com,'win32com':win,'win32com.client':client}),patch('asus.WINDOWS',True),patch('asus.service_state',return_value=current),patch('asus.select_mode',return_value=selected) as change,patch('asus.AsusReader') as firmware:
            result=AsusControls(state).apply({'kind':'operating','value':'Silent','confirmed':True})
            change.assert_called_once_with('Silent');firmware.assert_not_called()
        self.assertTrue(result['ok']);state.note_asus_change.assert_called_once_with(selected)
    def test_service_unavailable_never_uses_stale_registry_selection(self):
        with patch('armoury.read_mode_state',return_value={'SelectedMode':4,'EnabledModes':14,'IsLocked':0}),patch('armoury.endpoint',return_value=None):
            self.assertFalse(armoury.service_state()['armoury_service_available'])
            self.assertNotIn('operating_mode',armoury.service_state())
    def test_mode_request_single_send_and_confirmation(self):
        initial={'SelectedMode':4,'EnabledModes':14,'IsLocked':0}
        confirmed={'SelectedMode':2,'EnabledModes':14,'IsLocked':0}
        with patch('armoury.endpoint',return_value=45),patch('armoury.send_mode') as write,patch('armoury.read_mode_state',side_effect=[initial,confirmed,confirmed]):
            result=armoury.select_mode('Silent')
        write.assert_called_once_with(45,'Silent')
        self.assertEqual(result['operating_mode'],'Silent')
    def test_locked_or_disabled_never_sends(self):
        for data in ({'SelectedMode':4,'EnabledModes':14,'IsLocked':1},{'SelectedMode':4,'EnabledModes':4,'IsLocked':0}):
            with patch('armoury.endpoint',return_value=45),patch('armoury.send_mode') as write,patch('armoury.read_mode_state',return_value=data):
                with self.assertRaises(ValueError):armoury.select_mode('Silent')
                write.assert_not_called()
    def test_timeout_does_not_confirm_or_resend(self):
        with patch('armoury.endpoint',return_value=45),patch('armoury.send_mode') as write,patch('armoury.read_mode_state',return_value={'SelectedMode':4,'EnabledModes':14,'IsLocked':0}):
            with self.assertRaisesRegex(ValueError,'did not confirm'):armoury.select_mode('Silent',timeout=0)
            write.assert_called_once_with(45,'Silent')
    def test_invalid_mode_never_contacts_endpoint(self):
        with patch('armoury.endpoint') as endpoint:
            with self.assertRaises(ValueError):armoury.select_mode('Manual')
            endpoint.assert_not_called()

class RefreshTests(unittest.TestCase):
    def test_refresh_waits_for_published_sample_and_coalesces(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=State(ensure_config(Path(tmp)),Path(tmp))
            def publish():
                self.assertTrue(state.hardware_wake.wait(1))
                with state.refresh_condition:
                    state.hardware_generation=1
                    state.stats_hardware_generation=1
                    state.hardware_wake.clear()
                    state.refresh_condition.notify_all()
            t=threading.Thread(target=publish);t.start()
            self.assertTrue(state.request_refresh(timeout=1))
            t.join(1)
            self.assertTrue(state.request_refresh(timeout=0))
            self.assertFalse(state.hardware_wake.is_set())
    def test_timeout_reports_cached_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=State(ensure_config(Path(tmp)),Path(tmp))
            self.assertFalse(state.request_refresh(timeout=0))
            self.assertTrue(state.hardware_wake.is_set())

if __name__=='__main__':unittest.main()
