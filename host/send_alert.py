"""Publish a private, authenticated host-local event. Standard library only."""
import argparse
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import ssl

HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "DeskLink"

def publish(title, message="", source="Automation", level="info", event_key=None, port=None, home=HOME):
    home = Path(home)
    conf = json.loads((home / "config.json").read_text(encoding="utf-8"))
    pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert((home / "host.pem").read_text(encoding="ascii"))).hexdigest()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    conn = http.client.HTTPSConnection("127.0.0.1", port or conf["port"], context=ctx, timeout=3)
    try:
        conn.connect()
        if not hmac.compare_digest(hashlib.sha256(conn.sock.getpeercert(binary_form=True)).hexdigest(), pin):
            raise RuntimeError("Unexpected DeskLink host certificate")
        body = dict(title=title, message=message, source=source, level=level)
        if event_key:
            body["event_key"] = event_key
        conn.request("POST", "/api/event", json.dumps(body), {"Authorization": "Bearer " + conf["token"], "Content-Type": "application/json"})
        response = conn.getresponse()
        response.read(8192)
        if response.status != 200:
            raise RuntimeError("DeskLink event rejected: HTTP " + str(response.status))
    finally:
        conn.close()

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("title")
    p.add_argument("message")
    p.add_argument("--source",default="Automation")
    p.add_argument("--level",choices=["info","warning","error","success"],default="info")
    p.add_argument("--event-key")
    p.add_argument("--port",type=int)
    opts=p.parse_args(argv)
    publish(opts.title,opts.message,opts.source,opts.level,opts.event_key,opts.port)
    print("DeskLink event delivered")
if __name__ == "__main__":
    main()
