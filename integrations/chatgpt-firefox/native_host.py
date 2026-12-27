"""One-shot native messaging bridge; no commands or chat text accepted."""
import json, struct, sys, re, os
from pathlib import Path
if not getattr(sys,"frozen",False):
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"host"))
from send_alert import publish

def handle(message):
    if not isinstance(message,dict) or set(message)!={"type","key"} or message["type"]!="response-ended" or not isinstance(message["key"],str) or not re.fullmatch(r"[0-9a-f-]{36}",message["key"]):
        return {"ok":False}
    publish("ChatGPT response ended","A ChatGPT web response appears to have finished. Open ChatGPT on the laptop to check.","ChatGPT","success",message["key"])
    return {"ok":True}

def main():
    if os.name=="nt":
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(),os.O_BINARY)
        msvcrt.setmode(sys.stdout.fileno(),os.O_BINARY)
    try:
        size=struct.unpack("=I",sys.stdin.buffer.read(4))[0]
        if not 0<size<=2048:raise ValueError("Invalid message")
        result=handle(json.loads(sys.stdin.buffer.read(size)))
    except Exception:
        result={"ok":False}
    payload=json.dumps(result).encode()
    sys.stdout.buffer.write(struct.pack("=I",len(payload))+payload)
    sys.stdout.buffer.flush()
if __name__=="__main__":main()
