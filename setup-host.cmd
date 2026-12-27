@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
%PY% --version || goto fail
%PY% -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install -r host\requirements.txt || goto fail
echo.
echo Installing optional Windows notification bridge...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0notification-bridge\install-bridge.ps1"
if errorlevel 1 (
    echo Notification bridge could not be installed. Other DeskLink features are ready.
    echo See notification-bridge\README.md for troubleshooting. Rerun setup to retry.
) else (
    echo Notification bridge is ready.
)
echo Setup complete. Run Start-DeskLink-Tray.cmd.
pause
exit /b 0
:fail
echo Setup failed. Install Python 3.10+ and retry.
pause
exit /b 1
