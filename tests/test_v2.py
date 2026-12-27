import json, os, sys, tempfile, threading, time, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'host'))
from hardware import engine_load, adapter_memory, parse_nvidia, merge_nvidia, read_lhm_tree, temperature, number, lhm_memory
from shortcuts import build_action, hotkey_codes, Manager
from desklink import State, ensure_config

class TelemetryTests(unittest.TestCase):
    def test_engine_aggregation_is_per_adapter_and_engine(self):
        rows=[{'Name':'pid_100_luid_0x00000000_0x00001111_phys_0_eng_0_engtype_3D','UtilizationPercentage':20},
              {'Name':'pid_200_luid_0x00000000_0x00001111_phys_0_eng_0_engtype_3D','UtilizationPercentage':30},
              {'Name':'pid_300_luid_0x00000000_0x00001111_phys_0_eng_1_engtype_Copy','UtilizationPercentage':41},
              {'Name':'pid_400_luid_0x00000000_0x00002222_phys_0_eng_0_engtype_3D','UtilizationPercentage':80}]
        self.assertEqual(engine_load(rows),{'00000000:00001111':50,'00000000:00002222':80})
    def test_dedicated_and_shared_memory_separated(self):
        rows=[{'Name':'luid_0x0_0x1111_phys_0','DedicatedUsage':1024**3,'SharedUsage':512*1024**2},{'Name':'luid_0x0_0x2222_phys_0','DedicatedUsage':4*1024**3,'SharedUsage':2*1024**3}]
        d=adapter_memory(rows);self.assertEqual(d['00000000:00001111'],{'used_mib':1024,'shared_used_mib':512});self.assertEqual(d['00000000:00002222']['used_mib'],4096)
    def test_nvidia_partial_results_and_intel_preserved(self):
        n=parse_nvidia('NVIDIA GeForce RTX 4060 Laptop GPU, N/A, 58, [Not Supported], 8188\n')
        self.assertEqual(n[0]['temp'],58);self.assertIsNone(n[0]['used_mib']);self.assertEqual(n[0]['total_mib'],8188)
        a=[{'id':'i','name':'Intel UHD Graphics','vendor':'Intel','usage':17},{'id':'n','name':'NVIDIA GeForce RTX 4060 Laptop GPU','vendor':'NVIDIA','usage':65,'used_mib':2000}]
        result=merge_nvidia(a,n);self.assertEqual(len(result),2);self.assertEqual(result[0]['usage'],17);self.assertEqual(result[1]['usage'],65);self.assertEqual(result[1]['used_mib'],2000)
    def test_lhm_temperature_names_and_localized_values(self):
        tree={'Children':[{'Children':[{'SensorId':'/intelcpu/0/temperature/0','Type':'Temperature','Text':'Core #1','Value':'63,0 °C'}, {'SensorId':'/intelcpu/0/temperature/1','Type':'Temperature','Text':'CPU Package','Value':'66.5 °C'}, {'SensorId':'/nvidiagpu/0/temperature/0','Type':'Temperature','Text':'GPU Core','Value':'51.0 °C'}]}]}
        s=read_lhm_tree(tree);self.assertEqual(temperature(s,('/intelcpu/',),True),66.5);self.assertEqual(temperature(s,('/nvidiagpu/',)),51);self.assertIsNone(temperature(s,('/intelgpu/',)))
    def test_lhm_memory_fallback(self):
        s=[{'id':'/nvidiagpu/0/smalldata/0','type':'SmallData','name':'GPU Memory Used','value':2400,'unit':'MB'},{'id':'/nvidiagpu/0/data/1','type':'Data','name':'GPU Memory Total','value':8,'unit':'GB'}]
        self.assertEqual(lhm_memory(s,'/nvidiagpu/'),{'used_mib':2400,'total_mib':8192})
    def test_invalid_values(self):
        for x in ('N/A','[Not Supported]','nan','inf','-1',None):self.assertIsNone(number(x))

class ShortcutTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.home=Path(self.tmp.name);self.config=ensure_config(self.home);self.state=State(self.config,self.home)
    def tearDown(self):self.tmp.cleanup()
    def payload(self,**kw):return dict(name='Custom',icon='app',type='website',target='https://example.com',**kw)
    def test_web_create_edit_delete_persistence(self):
        p=self.payload();result=self.state.shortcut_manager.save(p);self.assertEqual(result['status'],'saved');aid=result['id'];p.update(id=aid,name='Edited');self.state.shortcut_manager.save(p)
        saved=json.loads((self.home/'config.json').read_text());self.assertEqual(next(a for a in saved['actions'] if a['id']==aid)['name'],'Edited')
        self.state.shortcut_manager.delete(aid);self.assertNotIn(aid,self.state.actions)
    def test_deny_unsafe_uri(self):
        for u in ['file:///C:/test','ms-settings:','https://foo:abc@example.com','https://example.com\\bad']:
            with self.assertRaises(ValueError):build_action(dict(name='Test',icon='globe',type='website',target=u),{})
    def test_require_local_approval_for_hotkey(self):
        gate=threading.Event();m=Manager(self.state,self.state.persist_actions,approve=lambda a:(gate.wait(2) or False));result=m.save(dict(name='Save',icon='keyboard',type='hotkey',target='Ctrl+Shift+S'))
        self.assertEqual(result['status'],'pending');self.assertEqual(m.approval(result['approval_id'])['status'],'pending');self.assertFalse(any(a.get('name')=='Save' for a in self.state.actions.values()));gate.set()
        for i in range(100):
            r=m.approval(result['approval_id'])
            if r['status']!='pending':break
            time.sleep(.01)
        self.assertEqual(r['status'],'saved');self.assertIn(r['id'],self.state.actions)
    def test_rejected_approval_never_installs(self):
        m=Manager(self.state,self.state.persist_actions,approve=lambda a:False);r=m.save(dict(name='Open folder',icon='folder',type='path',target=str(Path.home()) if os.name=='nt' else 'C:\\Users\\Me\\Documents'))
        for _ in range(100):
            got=m.approval(r['approval_id'])
            if got['status']!='pending':break
            time.sleep(.01)
        self.assertEqual(got['status'],'denied');self.assertFalse(any(a.get('name')=='Open folder' for a in self.state.actions.values()))
    def test_shortcut_noise_removed_failures_stacked(self):
        self.state.event('Shortcut sent','Test','Shortcuts');self.assertEqual(self.state.event_list(),[])
        self.state.event('Shortcut failed','Test','Shortcuts','error');self.state.event('Shortcut failed','Test','Shortcuts','error');events=self.state.event_list();self.assertEqual(len(events),1);self.assertEqual(events[0]['count'],2)
    def test_existing_success_events_filtered_and_clear(self):
        (self.home/'events.json').write_text(json.dumps([{'id':1,'title':'Shortcut sent','source':'Shortcuts'},{'id':2,'title':'Important','source':'System'}]))
        state=State(self.config,self.home);self.assertEqual([x['title'] for x in state.event_list()],['Important']);state.clear_events();self.assertEqual(state.event_list(),[]);self.assertEqual(json.loads((self.home/'events.json').read_text()),[])
    def test_hotkey_and_catalog_validation(self):
        self.assertEqual(hotkey_codes('Ctrl+Shift+S'),[0x11,0x10,ord('S')]);
        with self.assertRaises(ValueError):hotkey_codes('A+B')
        with self.assertRaises(ValueError):build_action(dict(name='App',icon='app',type='app',app_id='fake'),{})
    def test_remote_command_is_not_immediately_active(self):
        a,requires=build_action(dict(name='Run',icon='terminal',type='command',target='C:\\Windows\\System32\\notepad.exe',args=[]),{})
        self.assertTrue(requires);self.assertEqual(a['args'],['C:\\Windows\\System32\\notepad.exe'])

if __name__=='__main__':unittest.main()
