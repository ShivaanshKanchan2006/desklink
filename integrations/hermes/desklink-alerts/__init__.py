"""Opt-in, metadata-only Hermes observers. No prompts, output or credentials leave Hermes."""
import hashlib
import json
from pathlib import Path
import subprocess
import threading
import time

_lock = threading.Lock()
_children = []
_recent = {}

def _send(kind, title, text, level, fields):
    identity = fields.get("turn_id") or fields.get("run_id") or fields.get("request_id")
    key = hashlib.sha256((kind+":"+str(identity)).encode()).hexdigest() if identity else None
    with _lock:
        _children[:] = [p for p in _children if p.poll() is None]
        now = time.monotonic()
        for k in list(_recent):
            if now-_recent[k]>60:
                del _recent[k]
        if len(_children)>=4 or (key and key in _recent):
            return
        try:
            config = json.loads(Path(__file__).with_name("desklink.json").read_text(encoding="utf-8"))
            command = config.get("command") or [config["python"],config["sender"]]
            args = command + [title,text,"--source","Hermes","--level",level]
            if key:args+=["--event-key",key]
            # Bounded, fire-and-forget process survives a one-shot CLI exit.
            proc = subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            _children.append(proc)
            if key:_recent[key]=now
        except (OSError,ValueError,KeyError):
            pass

def turn(**kwargs):
    if kwargs.get("error") or kwargs.get("cancelled") or kwargs.get("interrupted"):
        return
    _send("turn","Hermes response finished","Hermes has finished its response. Check Hermes on the laptop.","success",kwargs)

def completed(**kwargs):
    _send("task","Hermes task completed","A Hermes task completed. Check the task board on the laptop.","success",kwargs)

def attention(**kwargs):
    _send("attention","Hermes needs attention","Hermes is waiting for your input on the laptop.","warning",kwargs)

def register(ctx):
    ctx.register_hook("post_llm_call",turn)
    for name, callback in (("kanban_task_completed",completed),("on_human_input_request",attention)):
        try:
            ctx.register_hook(name,callback)
        except (ValueError,KeyError,TypeError):
            pass
