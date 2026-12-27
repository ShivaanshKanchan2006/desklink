import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import desktop_tools as tools
import launcher
from desklink import State, ensure_config

class DesktopTests(unittest.TestCase):
    def test_native_message_is_narrowly_dispatched(self):
        self.assertTrue(tools.is_native_invocation([str(tools.native_manifest()), tools.EXTENSION_ID]))
        self.assertFalse(tools.is_native_invocation(["other.json", tools.EXTENSION_ID]))
        self.assertFalse(tools.is_native_invocation([str(tools.native_manifest()), "other@site"]))
        self.assertTrue(tools.is_native_invocation(["--native-host"]))
    def test_alert_cli_does_not_start_host(self):
        with patch("send_alert.main") as send:
            launcher.main(["--send-alert", "a", "b"])
            send.assert_called_once_with(["a", "b"])
    def test_reset_keeps_actions_and_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);state=State(ensure_config(home),home)
            state.set_feature("notifications",True)
            old=state.config["token"];actions=state.config["actions"]
            state.reset_pairing();new=ensure_config(home)
            self.assertNotEqual(new["token"],old)
            self.assertEqual(new["actions"],actions)
            self.assertTrue(new["features"]["notifications"])
    def test_frozen_startup_uses_exe_not_temporary_script(self):
        with patch.object(tools, "FROZEN", True):
            self.assertEqual(tools.executable_command(), [str(Path(sys.executable).resolve())])
