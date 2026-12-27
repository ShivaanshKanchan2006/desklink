"""Register the fixed native host for the current Windows user only."""
import json, sys, winreg
from pathlib import Path
directory=Path(__file__).resolve().parent
if not (directory.parents[1]/".venv"/"Scripts"/"python.exe").exists():
    raise SystemExit("Run setup-host.cmd first.")
key=r"Software\Mozilla\NativeMessagingHosts\com.desklink.chatgpt"
if "--remove" in sys.argv:
    try:winreg.DeleteKey(winreg.HKEY_CURRENT_USER,key)
    except FileNotFoundError:pass
    raise SystemExit("DeskLink native host registration removed.")
manifest=directory/"native-manifest.json"
manifest.write_text(json.dumps({"name":"com.desklink.chatgpt","description":"DeskLink local ChatGPT alert bridge","path":str(directory/"native.bat"),"type":"stdio","allowed_extensions":["chatgpt-alerts@desklink.local"]}),encoding="utf-8")
with winreg.CreateKey(winreg.HKEY_CURRENT_USER,key) as k:
    winreg.SetValue(k,"",winreg.REG_SZ,str(manifest))
print("Registered local Firefox messaging host. Load manifest.json via about:debugging > This Firefox > Load Temporary Add-on.")
