@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Run setup-host.cmd first.
 pause
 exit /b 1
)
.venv\Scripts\python.exe integrations\chatgpt-firefox\install.py %*
pause
