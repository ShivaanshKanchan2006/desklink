"""Console permission fallback, plus an isolated mock of the Windows tray callback."""
import sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock,patch
import test_v3
from desklink import State,ensure_config,configure_console
from tray import FEATURE_LABELS,run_tray

class ConfigureTests(unittest.TestCase):
    def test_enable_only_confirmed_feature_and_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);config=ensure_config(home);token=config['token']
            state=State(config,home)
            asus=str(list(FEATURE_LABELS).index('asus')+1)
            media=str(list(FEATURE_LABELS).index('media')+1)
            answers=iter(['wrong',media,'n',asus,'y','s'])
            self.assertTrue(configure_console(state,lambda _:next(answers),lambda _:None))
            current=ensure_config(home)
            self.assertTrue(current['features']['asus'])
            self.assertFalse(current['features']['media'])
            self.assertEqual(current['token'],token)
            self.assertEqual(current['actions'],config['actions'])
            answers=iter([asus,'q'])
            self.assertFalse(configure_console(state,lambda _:next(answers),lambda _:None))
            self.assertFalse(ensure_config(home)['features']['asus'])
    def test_eof_leaves_permissions_off(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder);state=State(ensure_config(home),home)
            def eof(_):raise EOFError()
            self.assertFalse(configure_console(state,eof,lambda _:None))
            self.assertFalse(any(state.config['features'].values()))

class TrayTests(unittest.TestCase):
    def test_popup_normal_command_path(self):
        g=Mock()
        constants=dict(WM_USER=1024,IDI_APPLICATION=32512,WM_COMMAND=273,
            WM_LBUTTONDBLCLK=515,WM_LBUTTONUP=514,WM_RBUTTONUP=517,
            WM_CONTEXTMENU=123,WM_DESTROY=2,WM_NULL=0,MF_STRING=0,
            MF_SEPARATOR=2048,MF_CHECKED=8,TPM_LEFTALIGN=0,TPM_RIGHTBUTTON=2,
            MB_OK=0,MB_ICONWARNING=48,MB_YESNO=4,MB_ICONQUESTION=32,IDYES=6)
        c=SimpleNamespace(**constants);a=Mock()
        g.RegisterWindowMessage.return_value=50000;g.GetCursorPos.return_value=(20,30)
        g.CreateWindow.return_value=55;g.CreatePopupMenu.return_value=66;g.MessageBox.return_value=6
        g.WNDCLASS.side_effect=lambda:SimpleNamespace()
        g.NIM_ADD=0;g.NIF_ICON=2;g.NIF_MESSAGE=1;g.NIF_TIP=4
        state=Mock();state.feature.return_value=False
        def pump():
            callback=g.RegisterClass.call_args.args[0].lpfnWndProc
            callback(55,c.WM_USER+20,0,c.WM_RBUTTONUP)
            g.TrackPopupMenu.assert_called_once_with(66,2,20,30,0,55,None)
            g.DestroyMenu.assert_called_once_with(66)
            callback(55,c.WM_COMMAND,100+list(FEATURE_LABELS).index('asus'),0)
            state.set_feature.assert_called_once_with('asus',True)
        g.PumpMessages.side_effect=pump
        with patch.dict(sys.modules,{'win32gui':g,'win32con':c,'win32api':a}),patch('tray.os.name','nt'),patch('tray.startup_enabled',return_value=False):
            run_tray(state,Mock(),lambda:'pairing')
        g.PumpMessages.assert_called_once()
        state.set_feature.assert_called_once_with('asus',True)

class SettingsTests(unittest.TestCase):
    def test_pages_and_permission_state(self):
        from settings_window import SettingsWindow
        g=Mock();a=Mock()
        c=SimpleNamespace(WS_CHILD=1,WS_VISIBLE=2,WS_TABSTOP=4,BS_AUTOCHECKBOX=8,
                          DEFAULT_GUI_FONT=17,WM_SETFONT=48,BM_SETCHECK=241,
                          BST_CHECKED=1,BST_UNCHECKED=0,WM_COMMAND=273,WM_CLOSE=16,WM_DESTROY=2)
        enabled=set()
        state=SimpleNamespace(feature=lambda key:key in enabled)
        choices=[]
        def choose(window, command):
            choices.append(command)
            if command==100: enabled.add('input')
        g.CreateWindow.side_effect=range(1000,1200)
        panel=SettingsWindow(g,c,a,state,FEATURE_LABELS,lambda:False,choose,42,lambda:'Access granted')
        panel.hwnd=55
        panel.render()
        self.assertEqual(set(panel.checks),{10})
        panel.handler(55,c.WM_COMMAND,302,0)
        self.assertEqual(set(panel.checks),set(range(100,108)))
        panel.handler(55,c.WM_COMMAND,100,0)
        self.assertIn('input',enabled)
        g.SendMessage.assert_any_call(panel.checks[100],c.BM_SETCHECK,c.BST_CHECKED,0)
        panel.handler(55,c.WM_COMMAND,303,0)
        self.assertFalse(panel.checks)
        g.SetWindowText.assert_called_with(panel.status_control,'Access granted')
        for command in (20,25,26,27):
            panel.handler(55,c.WM_COMMAND,command,0)
        self.assertEqual(choices,[100,20,25,26,27])
        panel.handler(55,c.WM_DESTROY,0,0)
        self.assertIsNone(panel.hwnd)
        self.assertFalse(panel.controls)
