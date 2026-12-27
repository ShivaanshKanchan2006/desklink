@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Run setup-host.cmd first.
 pause
 exit /b 1
)
.venv\Scripts\python.exe host\send_alert.py "DeskLink integration test" "The local AI notification route works. This is a test, not an actual task completion." --source Hermes --level info
pause
