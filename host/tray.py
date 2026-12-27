"""Native Windows notification-area icon using already-installed pywin32."""
from __future__ import annotations
import os, sys, subprocess, logging
from pathlib import Path
LOG=logging.getLogger('desklink.tray')
FEATURE_LABELS={'input':'Remote input','clipboard':'Clipboard sharing','files':'File transfers','notifications':'Windows notification mirroring','context':'Context-aware shortcuts','asus':'ASUS operating mode and Armoury Crate','media':'Media volume controls','processes':'Process statistics (names and usage)'}

def startup_enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as key:return bool(winreg.QueryValueEx(key,'DeskLink')[0])
    except OSError:return False

def set_startup(enabled,state=None,server=None):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
        if enabled:
            from desktop_tools import executable_command
            args=executable_command()+['--tray']
            if state and server:
                args+=['--home',str(state.config_path.parent),'--bind',server.server_address[0],'--port',str(server.server_address[1])]
            cmd=subprocess.list2cmdline(args)
            winreg.SetValueEx(key,'DeskLink',0,winreg.REG_SZ,cmd)
        else:
            try:winreg.DeleteValue(key,'DeskLink')
            except FileNotFoundError:pass

def run_tray(state,server,pairing_text):
    if os.name!='nt':return
    try:
        import win32gui as g,win32con as c,win32api as a
        callback=c.WM_USER+20;taskbar=g.RegisterWindowMessage('TaskbarCreated');icon=g.LoadIcon(0,c.IDI_APPLICATION);hwnd=None
        keys=list(FEATURE_LABELS)
        def notify():g.Shell_NotifyIcon(g.NIM_ADD,(hwnd,0,g.NIF_ICON|g.NIF_MESSAGE|g.NIF_TIP,callback,icon,'DeskLink — local companion'))
        # Use the normal WM_COMMAND notification path rather than depending on a
        # particular pywin32 wrapper's TPM_RETURNCMD behaviour.
        menu_open=False
        tool_busy=__import__('threading').Lock()
        def run_tool(window,func):
            if not tool_busy.acquire(False):
                g.MessageBox(window,'Another DeskLink setup task is already running.','DeskLink',c.MB_OK)
                return
            def worker():
                try:g.MessageBox(window,func(),'DeskLink',c.MB_OK)
                except Exception as exc:
                    LOG.exception('Setup tool failed')
                    g.MessageBox(window,str(exc),'DeskLink',c.MB_OK|c.MB_ICONWARNING)
                finally:tool_busy.release()
            __import__('threading').Thread(target=worker,daemon=True).start()
        def choose(window,choice):
            try:
                if choice==1:g.MessageBox(window,pairing_text(),'DeskLink — pairing',c.MB_OK)
                elif choice==4:
                    import re
                    from urllib.parse import urlencode
                    try:
                        import qrcode
                        from qrcode.image.svg import SvgPathImage
                    except ImportError:raise ValueError('Optional QR support: install qrcode in the DeskLink virtual environment. Manual pairing works without it.')
                    details=pairing_text();match=re.search(r'^(\d+\.\d+\.\d+\.\d+:\d+) \[',details,re.M);pin=re.search(r'Certificate fingerprint: ([0-9a-f]{64})',details)
                    if not match or not pin:raise ValueError('No reachable IPv4 address found')
                    payload='desklink://pair?'+urlencode({'address':match[1],'pin':pin[1]})
                    qr=state.config_path.parent/'pairing-qr.svg';qrcode.make(payload,image_factory=SvgPathImage).save(qr)
                    os.startfile(str(qr))
                    g.MessageBox(window,'Scan this local QR or paste its text in DeskLink. It contains only the address and fingerprint, not the pairing key. Verify the fingerprint and enter the key shown in pairing information.','DeskLink QR',c.MB_OK)
                elif choice==2:state.transfers.prepare();os.startfile(str(state.transfers.folder))
                elif choice==3:os.startfile(str(state.config_path.parent))
                elif choice==5:
                    if g.MessageBox(window,'Reset the pairing key? All paired phones must enter the new key.','DeskLink',c.MB_YESNO|c.MB_ICONQUESTION)==c.IDYES:
                        state.reset_pairing()
                        g.MessageBox(window,pairing_text(),'DeskLink — new pairing key',c.MB_OK)
                elif 20<=choice<=24:
                    import desktop_tools as tools
                    actions={20:tools.install_bridge,21:tools.install_hermes,22:tools.install_chatgpt,23:lambda:tools.install_chatgpt(True),24:tools.test_alert}
                    run_tool(window,actions[choice])
                elif choice==10:set_startup(not startup_enabled(),state,server)
                elif choice==11:g.DestroyWindow(window)
                elif 100<=choice<100+len(keys):
                    k=keys[choice-100];enable=not state.feature(k)
                    if not enable or g.MessageBox(window,'Allow paired devices to use '+FEATURE_LABELS[k]+'? You can disable it here at any time.','DeskLink permissions',c.MB_YESNO|c.MB_ICONQUESTION)==c.IDYES:state.set_feature(k,enable)
            except Exception as exc:
                LOG.exception('Tray command failed')
                g.MessageBox(window,str(exc),'DeskLink',c.MB_OK|c.MB_ICONWARNING)
        def show_menu(window):
            nonlocal menu_open
            if menu_open:return
            menu_open=True;menu=None
            try:
                menu=g.CreatePopupMenu()
                g.AppendMenu(menu,c.MF_STRING,1,'Show pairing information')
                g.AppendMenu(menu,c.MF_STRING,4,'Show pairing QR (optional)')
                g.AppendMenu(menu,c.MF_STRING,5,'Reset pairing key…')
                g.AppendMenu(menu,c.MF_STRING,2,'Open transfer folder')
                g.AppendMenu(menu,c.MF_STRING,3,'Open configuration folder')
                g.AppendMenu(menu,c.MF_SEPARATOR,0,'')
                permissions=g.CreatePopupMenu()
                g.AppendMenu(menu,getattr(c,'MF_POPUP',16),permissions,'Laptop permissions')
                for i,k in enumerate(keys):
                    g.AppendMenu(permissions,c.MF_STRING|(c.MF_CHECKED if state.feature(k) else 0),100+i,FEATURE_LABELS[k])
                tools_menu=g.CreatePopupMenu()
                g.AppendMenu(menu,getattr(c,'MF_POPUP',16),tools_menu,'Setup & integrations')
                for choice,label in ((20,'Install / repair notification bridge'),(21,'Install Hermes alerts'),(22,'Install Firefox / Zen ChatGPT alerts'),(23,'Remove ChatGPT native host'),(24,'Send test AI notification')):
                    g.AppendMenu(tools_menu,c.MF_STRING,choice,label)
                g.AppendMenu(menu,c.MF_SEPARATOR,0,'')
                g.AppendMenu(menu,c.MF_STRING|(c.MF_CHECKED if startup_enabled() else 0),10,'Start with Windows')
                g.AppendMenu(menu,c.MF_STRING,11,'Quit DeskLink')
                x,y=g.GetCursorPos()
                try:g.SetForegroundWindow(window)
                except Exception:LOG.debug('Tray could not set foreground window',exc_info=True)
                g.TrackPopupMenu(menu,c.TPM_LEFTALIGN|c.TPM_RIGHTBUTTON,x,y,0,window,None)
            except Exception:
                LOG.exception('Tray popup creation failed')
                try:g.MessageBox(window,'The tray menu could not open. Stop DeskLink and run DeskLink.exe --configure in a terminal to manage permissions.','DeskLink',c.MB_OK|c.MB_ICONWARNING)
                except Exception:pass
            finally:
                menu_open=False
                if menu is not None:
                    try:g.DestroyMenu(menu)
                    except Exception:LOG.debug('Tray menu cleanup failed',exc_info=True)
                try:g.PostMessage(window,c.WM_NULL,0,0)
                except Exception:pass
        def handler(window,message,wparam,lparam):
            if message==taskbar:notify();return 0
            if message==c.WM_COMMAND:choose(window,wparam&0xffff);return 0
            if message==callback:
                event=lparam&0xffff
                if event==c.WM_LBUTTONDBLCLK:choose(window,1);return 0
                if event in (c.WM_RBUTTONUP,c.WM_LBUTTONUP,c.WM_CONTEXTMENU):
                    show_menu(window);return 0
                return 0
            if message==c.WM_DESTROY:
                try:g.Shell_NotifyIcon(g.NIM_DELETE,(window,0))
                except Exception:pass
                state.stop.set();server.shutdown();g.PostQuitMessage(0);return 0
            return g.DefWindowProc(window,message,wparam,lparam)
        wc=g.WNDCLASS();wc.hInstance=a.GetModuleHandle(None);wc.lpszClassName='DeskLinkTrayWindow';wc.lpfnWndProc=handler;g.RegisterClass(wc)
        hwnd=g.CreateWindow(wc.lpszClassName,'DeskLink',0,0,0,0,0,0,0,wc.hInstance,None);notify()
        if getattr(sys,'frozen',False):
            import desktop_tools as tools
            __import__('threading').Thread(target=tools.auto_bridge,daemon=True).start()
        g.PumpMessages()
    except Exception:
        LOG.exception('Tray unavailable; manual configuration remains supported')
        if '--tray' in sys.argv:
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(None,'DeskLink could not create its tray icon. Stop the host from Task Manager if it is still running, then restart DeskLink.exe or use --configure in a terminal. See host.log in your DeskLink configuration folder.','DeskLink',0x30)
            except Exception:pass
