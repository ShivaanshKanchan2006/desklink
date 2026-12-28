"""Icon policy and a real Windows shell extraction smoke test."""
import base64, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'host'))
from shortcut_icons import app_target, icon_for_action

class IconTests(unittest.TestCase):
    def test_only_saved_app_paths_or_builtin_code(self):
        local=str(Path.cwd()/'App.lnk')
        self.assertEqual(app_target({'kind':'open','editor':{'type':'app'},'target':local}),local)
        for action in [
            {'kind':'open','editor':{'type':'website'},'target':'https://example.com'},
            {'kind':'open','editor':{'type':'path'},'target':local},
            {'kind':'open','editor':{'type':'app'},'target':'relative.lnk'},
            {'kind':'open','editor':{'type':'app'},'target':r'\\server\share\App.lnk'},
            {'kind':'launch','id':'custom-app','args':[local]},
        ]: self.assertIsNone(app_target(action))
    @unittest.skipUnless(os.name=='nt','Windows shell required')
    def test_real_windows_link_icon(self):
        import win32com.client
        exe=Path(os.environ['SystemRoot'])/'System32'/'cmd.exe'
        self.assertTrue(exe.is_file())
        with tempfile.TemporaryDirectory() as td:
            link=Path(td)/'DeskLink icon test.lnk'
            shortcut=win32com.client.Dispatch('WScript.Shell').CreateShortcut(str(link))
            shortcut.TargetPath=str(exe);shortcut.Save()
            encoded=icon_for_action({'kind':'open','editor':{'type':'app'},'target':str(link)})
            self.assertIsNotNone(encoded)
            self.assertTrue(base64.b64decode(encoded).startswith(b'\x89PNG\r\n\x1a\n'))

if __name__=='__main__':unittest.main()
