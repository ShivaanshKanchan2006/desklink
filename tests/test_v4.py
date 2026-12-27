"""Regression coverage for the v0.4 audit (real TLS plus pure unit tests)."""
import datetime as dt
import io
import json
import os
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import test_v3
from companion import Transfers, parse_notification_snapshot
from desklink import State, ensure_config, atomic_json, VERSION
from hardware import HardwareReader

class AuditNetworkTests(test_v3.NetworkTests):
    # Do not duplicate the inherited v3 tests: these five names are disabled here.
    test_new_features_default_off_and_no_remote_toggle=None
    test_local_enable_persists=None
    test_authenticated_streaming_file_round_trip=None
    test_mirroring_disabled_returns_no_content=None

    def test_combined_api_permission_and_no_idle_metric_demand(self):
        self.state.event('A','First')
        self.state.stats={'cpu':{'usage':42}}
        self.assertEqual(self.request('/api/overview?metrics=0&events=1&windows=1',token=False)[0],401)
        result=self.request('/api/overview?metrics=0&events=1&windows=1')[1]
        self.assertEqual(result['version'],VERSION)
        self.assertNotIn('metrics',result)
        self.assertFalse(self.state.dashboard_active())
        self.assertEqual(result['events'][0]['title'],'A')
        self.assertEqual(result['windows'],{'state':'disabled','items':[]})
        self.assertEqual(self.request('/api/overview')[1]['metrics']['cpu']['usage'],42)
        self.assertTrue(self.state.dashboard_active())

    def test_alert_cursor(self):
        self.state.event('One','First')
        cursor=self.state.event_list()[0]['id']
        self.state.event('Two','Second')
        result=self.request('/api/alerts?after='+str(cursor)+'&windows=1')[1]
        self.assertEqual([e['title'] for e in result['events']],['Two'])
        self.assertEqual(result['windows']['state'],'disabled')
        self.assertEqual(self.request('/api/alerts?after=invalid')[0],400)
        self.assertEqual(self.request('/api/alerts',token=False)[0],401)

    def test_cancel_pending_approval(self):
        entered=threading.Event();release=threading.Event()
        def approve(action):
            entered.set();release.wait(3);return True
        self.state.shortcut_manager.approve=approve
        body=json.dumps({'name':'Test key','type':'hotkey','target':'Ctrl+S','icon':'keyboard'})
        result=self.request('/api/shortcuts/save',body)[1]
        ident=result['approval_id']
        self.assertTrue(entered.wait(2))
        try:
            self.assertEqual(self.request('/api/approval/'+ident+'/cancel',b'{}',token=False)[0],401)
            self.assertEqual(self.request('/api/approval/'+ident+'/cancel',b'{}')[1]['status'],'cancelled')
        finally:release.set()
        deadline=time.monotonic()+2
        while self.state.shortcut_manager.pending and time.monotonic()<deadline:time.sleep(.01)
        self.assertNotIn('Test key',[a['name'] for a in self.state.public_actions()])
        self.assertEqual(self.request('/api/approval/'+ident)[1]['status'],'cancelled')

    def test_unfinished_tls_handshake_does_not_block_other_clients(self):
        with socket.create_connection(('127.0.0.1',self.port),timeout=2):
            start=time.monotonic()
            self.assertEqual(self.request('/api/status')[0],200)
            self.assertLess(time.monotonic()-start,3)

    def test_reject_when_request_slots_exhausted_and_recover(self):
        for _ in range(16):self.assertTrue(self.server.slots.acquire(False))
        try:
            with self.assertRaises((OSError,EOFError)):
                self.request('/api/status')
        finally:
            for _ in range(16):self.server.slots.release()
        self.assertEqual(self.request('/api/status')[0],200)

class AuditUnitTests(unittest.TestCase):
    def test_atomic_config_and_migration(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td);config=ensure_config(home)
            config['features']={'files':True,'input':'true','bogus':True}
            atomic_json(home/'config.json',config)
            revised=ensure_config(home)
            self.assertEqual(revised['token'],config['token'])
            self.assertTrue(revised['features']['files'])
            self.assertFalse(revised['features']['input'])
            self.assertNotIn('bogus',revised['features'])
            self.assertEqual(list(home.glob('*.tmp')),[])
            with self.assertRaises(ValueError):atomic_json(home/'config.json',{'bad':float('nan')})
            self.assertEqual(ensure_config(home),revised)
            self.assertEqual(list(home.glob('*.tmp')),[])

    def test_health_alert_rate_limit_and_snapshot_copy(self):
        with tempfile.TemporaryDirectory() as td:
            state=State(ensure_config(Path(td)),Path(td))
            for active in (True,False,True,False,True):state.health_alert('ram',active,'RAM','High')
            self.assertEqual(len(state.event_list()),1)
            copy=state.event_list();copy[0]['title']='changed'
            self.assertEqual(state.event_list()[0]['title'],'RAM')

    def test_mirror_stale_denied_and_malformed(self):
        now=time.time();timestamp=dt.datetime.fromtimestamp(now,dt.timezone.utc).isoformat()
        item={'id':'1','app':'App','title':'Message','body':'x'*1500}
        snapshot={'state':'allowed','updated':timestamp,'items':[item,item,{},None]}
        result=parse_notification_snapshot(snapshot,now)
        self.assertEqual(len(result['items']),1)
        self.assertEqual(len(result['items'][0]['body']),1000)
        self.assertEqual(parse_notification_snapshot(snapshot,now+3600)['state'],'stale')
        self.assertEqual(parse_notification_snapshot({**snapshot,'state':'denied'},now)['items'],[])
        for bad in ([],None,{'state':'allowed','updated':[]},{**snapshot,'items':{}}):
            self.assertEqual(parse_notification_snapshot(bad,now)['items'],[])

    def test_transfer_list_latest_first_and_download_limit(self):
        with tempfile.TemporaryDirectory() as td:
            t=Transfers(Path(td));t.prepare()
            for i in range(310):
                path=t.folder/f'{i:03}.txt';path.write_bytes(b'a');os.utime(path,(i+1000,i+1000))
            result=t.list()
            self.assertEqual(len(result),300)
            self.assertEqual(result[0]['name'],'309.txt')
            self.assertEqual(result[-1]['name'],'010.txt')
            self.assertTrue(t.download_slots.acquire(False))
            self.assertTrue(t.download_slots.acquire(False))
            self.assertFalse(t.download_slots.acquire(False))

    def test_nvidia_and_missing_lhm_backoff(self):
        reader=HardwareReader({'gpu_monitor':False})
        with patch('hardware.WIN',True),patch.object(reader,'lhm',return_value=([],None)) as lhm:
            reader.sample(False);reader.sample(False)
            self.assertEqual(lhm.call_count,1)

if __name__=='__main__':unittest.main()
