"""Regression tests for the host's opt-in bridge activation and throttling."""
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from notification_bridge import NotificationBridge, ALIAS, RETRY_SECONDS
from desklink import State


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.enabled = False
        self.state = SimpleNamespace(
            feature=lambda key: self.enabled and key == "notifications",
            stop=threading.Event(),
        )
        self.bridge = NotificationBridge(self.state)

    def test_startup_and_toggle(self):
        with patch.object(self.bridge, "launch") as launch:
            self.bridge.tick()
            launch.assert_not_called()
            self.enabled = True
            self.bridge.tick()
            self.bridge.tick()
            launch.assert_called_once()
            self.enabled = False
            self.bridge.tick()
            self.enabled = True
            self.bridge.tick()
            self.assertEqual(launch.call_count, 2)

    def test_fresh_snapshot_no_relaunch_and_stale_retry_throttled(self):
        self.enabled = True
        with patch.object(self.bridge, "launch") as launch, \
                patch("notification_bridge.time.monotonic") as clock, \
                patch("notification_bridge.notification_snapshot") as snapshot:
            clock.return_value = 0
            self.bridge.tick()
            clock.return_value = RETRY_SECONDS + 1
            snapshot.return_value = {"state": "allowed"}
            self.bridge.tick()
            launch.assert_called_once()
            snapshot.return_value = {"state": "stale"}
            self.bridge.tick()
            self.bridge.tick()
            self.assertEqual(launch.call_count, 2)

    def test_permission_denied_or_disabled_never_retries(self):
        self.enabled = True
        with patch.object(self.bridge, "launch") as launch, \
                patch("notification_bridge.time.monotonic", return_value=1000), \
                patch("notification_bridge.notification_snapshot") as snapshot:
            self.bridge.was_enabled = True
            for status in ("denied", "disabled"):
                snapshot.return_value = {"state": status}
                self.bridge.tick()
            launch.assert_not_called()

    def test_stop_prevents_launch(self):
        self.enabled = True
        self.state.stop.set()
        with patch.object(self.bridge, "launch") as launch:
            self.bridge.tick()
            launch.assert_not_called()

    def test_non_windows_does_not_launch(self):
        with patch("notification_bridge.os.name", "posix"), \
                patch("notification_bridge.subprocess.Popen") as process:
            self.bridge.launch()
            self.bridge.run()
            process.assert_not_called()

    def test_fixed_alias_no_console_and_missing_alias_is_safe(self):
        import notification_bridge as module
        # Mock Path before changing os.name: pathlib on Linux has no WindowsPath.
        alias = Path("/local/Microsoft/WindowsApps") / ALIAS
        with patch.object(module, "Path", return_value=Path("/local")), \
                patch.object(module.os, "name", "nt"), \
                patch.dict(module.os.environ, {"LOCALAPPDATA": "/local"}), \
                patch.object(module.subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True), \
                patch.object(module.os.path, "lexists", return_value=False) as exists, \
                patch.object(module.subprocess, "Popen") as process:
            self.bridge.launch()
            process.assert_not_called()
            exists.return_value = True
            self.bridge.launch()
            self.assertEqual(process.call_args.args[0], [str(alias), "--refresh"])
            self.assertEqual(process.call_args.kwargs["creationflags"], 0x08000000)
            process.side_effect = OSError("alias disabled")
            self.bridge.launch()  # must not break host startup

    def test_host_permission_change_wakes_worker(self):
        state = State({"name": "test", "features": {}}, None)
        state.set_feature("notifications", True)
        self.assertTrue(state.notification_bridge.wake.is_set())
        self.assertTrue(state.feature("notifications"))
        state.notification_bridge.wake.clear()
        state.set_feature("notifications", False)
        self.assertTrue(state.notification_bridge.wake.is_set())
        self.assertFalse(state.feature("notifications"))


if __name__ == "__main__":
    unittest.main()
