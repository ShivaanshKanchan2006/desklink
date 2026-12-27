"""Install only this opt-in Hermes plugin; never modify other plugins or Hermes settings."""
from pathlib import Path
import json, os, shutil, sys
project=Path(__file__).resolve().parents[2]
python=project/".venv"/"Scripts"/"python.exe"
if not python.is_file():
    raise SystemExit("Run setup-host.cmd before installing the plugin.")
hermes=Path(os.environ.get("HERMES_HOME",str(Path.home()/".hermes")))
target=hermes/"plugins"/"desklink-alerts"
target.mkdir(parents=True,exist_ok=True)
for file in ("__init__.py","plugin.yaml"):
    shutil.copy2(Path(__file__).parent/"desklink-alerts"/file,target/file)
(target/"desklink.json").write_text(json.dumps({"python":str(python),"sender":str(project/"host"/"send_alert.py")}),encoding="utf-8")
print("Installed DeskLink plugin. Run: hermes plugins enable desklink-alerts")
print("Restart your Hermes CLI / gateway after enabling it.")
