"""Start the installed, consented Windows notification bridge on demand."""
import logging
import os
from pathlib import Path
import subprocess
import threading
import time

from companion import notification_snapshot

LOG = logging.getLogger("desklink.notifications")
ALIAS = "DeskLinkNotificationBridge.exe"
RETRY_SECONDS = 300


class NotificationBridge:
    """Only one host worker activates the packaged app, never a phone request."""

    def __init__(self, state):
        self.state = state
        self.wake = threading.Event()
        self.was_enabled = False
        self.last_attempt = float("-inf")

    def launch(self):
        if os.name != "nt":
            return
        local = os.environ.get("LOCALAPPDATA")
        if not local:
            return
        # Use Windows' registered execution alias, not PATH or an arbitrary
        # executable from phone/config input.
        alias = Path(local) / "Microsoft" / "WindowsApps" / ALIAS
        if not os.path.lexists(alias):
            LOG.debug("Notification bridge alias unavailable; deploy the latest bridge and enable its app execution alias")
            return
        try:
            subprocess.Popen(
                [str(alias), "--refresh"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except OSError as exc:
            LOG.debug("Could not activate notification bridge: %s", exc)

    def tick(self):
        enabled = self.state.feature("notifications")
        if not enabled:
            self.was_enabled = False
            return
        now = time.monotonic()
        if not self.was_enabled:
            self.was_enabled = True
        elif (now - self.last_attempt < RETRY_SECONDS or
              notification_snapshot()["state"] not in
              ("stale", "not_installed", "unavailable")):
            return
        self.last_attempt = now
        if not self.state.stop.is_set() and self.state.feature("notifications"):
            self.launch()

    def run(self):
        if os.name != "nt":
            return
        while not self.state.stop.is_set():
            self.wake.clear()
            self.tick()
            self.wake.wait(60)
