@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe (
  echo Run setup-host.cmd first.
  pause
  exit /b 1
)
start "DeskLink" .venv\Scripts\pythonw.exe host\desklink.py --tray
