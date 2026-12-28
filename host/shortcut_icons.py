"""On-demand Windows application artwork. Only saved shortcut targets are accepted."""
from __future__ import annotations

import base64
import functools
import os
import subprocess
import threading
import time
from pathlib import Path

# Fixed PowerShell source, user values passed only through an environment variable.
# Resolve a Start menu link without opening it or executing its target.
_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$p = $env:DESKLINK_ICON_TARGET
if ([IO.Path]::GetExtension($p) -ieq '.lnk') {
  $shell = New-Object -ComObject WScript.Shell
  $link = $shell.CreateShortcut($p)
  $loc = $link.IconLocation
  $target = $link.TargetPath
  if ($loc -and $loc -match '^(.+),\s*0$') {
    $custom = [Environment]::ExpandEnvironmentVariables($Matches[1].Trim('"'))
    if ($custom -notmatch '^\\\\' -and [IO.File]::Exists($custom)) { $target = $custom }
  }
  $p = $target
}
if (-not $p -or $p -match '^\\\\' -or -not [IO.File]::Exists($p)) { exit 2 }
$icon = $null; $bmp = $null; $stream = $null
try {
  if ([IO.Path]::GetExtension($p) -ieq '.ico') { $icon = [System.Drawing.Icon]::new($p, 48, 48) }
  else { $icon = [System.Drawing.Icon]::ExtractAssociatedIcon($p) }
  if ($null -eq $icon) { exit 3 }
  $bmp = $icon.ToBitmap()
  $stream = New-Object IO.MemoryStream
  $bmp.Save($stream, [System.Drawing.Imaging.ImageFormat]::Png)
  [Console]::Write([Convert]::ToBase64String($stream.ToArray()))
} finally {
  if ($stream) { $stream.Dispose() }
  if ($bmp) { $bmp.Dispose() }
  if ($icon) { $icon.Dispose() }
}
"""
_slots = threading.BoundedSemaphore(2)

def app_target(action):
    editor = action.get('editor') or {}
    if editor.get('type') == 'app' and action.get('kind') == 'open':
        target = action.get('target')
    elif action.get('id') == 'vscode' and action.get('kind') == 'launch':
        args = action.get('args') or []
        target = args[0] if args else None
    else:
        return None
    if not isinstance(target, str) or target.startswith(('\\\\', '//')) or not Path(target).is_absolute():
        return None
    if Path(target).suffix.lower() not in ('.lnk', '.exe', '.ico'):
        return None
    return target

@functools.lru_cache(maxsize=128)
def _extract(path, modified, bucket):
    if os.name != 'nt' or not _slots.acquire(blocking=False):
        return None
    try:
        exe = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        env = dict(os.environ, DESKLINK_ICON_TARGET=path)
        result = subprocess.run([str(exe), '-NoProfile', '-NonInteractive', '-Command', _SCRIPT],
                                env=env, capture_output=True, timeout=6,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode != 0 or len(result.stdout) > 180000:
            return None
        data = result.stdout.strip()
        raw = base64.b64decode(data, validate=True)
        if not raw.startswith(b'\x89PNG\r\n\x1a\n') or len(raw) > 128 * 1024:
            return None
        return data.decode('ascii')
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    finally:
        _slots.release()

def icon_for_action(action):
    path = app_target(action)
    if not path or os.name != 'nt':
        return None
    try:
        modified = Path(path).stat().st_mtime_ns
    except OSError:
        return None
    # Retry occasional failures on the next 15-minute cache window.
    return _extract(path, modified, int(time.monotonic() // 900))
