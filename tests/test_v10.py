"""Integration alert regression tests: real pinned TLS, replay, privacy and input validation."""
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
import test_host
from desklink import State, Server, ensure_config, certificate
from send_alert import publish

ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class Notifications(unittest.TestCase):
    def test_pinned_publisher_and_dedupe_across_restart(self):
        with tempfile.TemporaryDirectory() as d:
            home=Path(d);conf=ensure_config(home);cert,key,_=certificate(home)
            state=State(conf,home);srv=Server(("127.0.0.1",0),state,cert,key)
            t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
            try:
                for _ in range(2):
                    publish("Hermes task completed","Check task board","Hermes","success","same",srv.server_port,home)
                self.assertEqual(len(state.event_list()),1)
                self.assertNotIn("event_key",state.event_list()[0])
                reload=State(conf,home);reload.event("duplicate","duplicate","Hermes","success","same")
                self.assertEqual(len(reload.event_list()),1)
                reload.event("Independent","different source","ChatGPT","success","same")
                self.assertEqual(len(reload.event_list()),2)
            finally:
                srv.shutdown();srv.server_close();t.join(2)
    def test_native_bridge_accepts_only_fixed_completion_message(self):
        b=load("native_host",ROOT/"integrations/chatgpt-firefox/native_host.py")
        with patch.object(b,"publish") as publish:
            self.assertFalse(b.handle({"type":"response-ended","key":"bad"})["ok"])
            self.assertFalse(b.handle({"type":"response-ended","key":"a"*36,"body":"secret"})["ok"])
            self.assertTrue(b.handle({"type":"response-ended","key":"a"*36})["ok"])
            publish.assert_called_once()
            self.assertEqual(publish.call_args.args[2],"ChatGPT")
    def test_hermes_hooks_send_only_fixed_messages(self):
        module=load("hermes_desklink",ROOT/"integrations/hermes/desklink-alerts/__init__.py")
        ctx=Mock();module.register(ctx)
        hooks={c.args[0]:c.args[1] for c in ctx.register_hook.call_args_list}
        self.assertEqual(set(hooks),{"post_llm_call","kanban_task_completed","on_human_input_request"})
        with patch.object(module,"_send") as send:
            hooks["post_llm_call"](error=True)
            send.assert_not_called()
            hooks["kanban_task_completed"](summary="private project text")
            self.assertNotIn("private project text",str(send.call_args.args[:4]))
            self.assertEqual(send.call_args.args[3],"success")
    def test_sender_refuses_wrong_certificate(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            home=Path(d);conf=ensure_config(home);certificate(home)
            cert,key,_=certificate(Path(other));state=State(conf,home);srv=Server(("127.0.0.1",0),state,cert,key)
            t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
            try:
                with self.assertRaisesRegex(RuntimeError,"certificate"):publish("Test",port=srv.server_port,home=home)
                self.assertEqual(state.event_list(),[])
            finally:
                srv.shutdown();srv.server_close();t.join(2)
if __name__=="__main__":unittest.main()
