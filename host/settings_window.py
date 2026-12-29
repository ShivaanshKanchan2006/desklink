"""Small native Win32 settings window; no additional GUI dependencies."""
from __future__ import annotations

PAGES = ("Connection", "Permissions", "Integrations")

# Win32 SDK values; pywin32 does not export every GDI/button constant.
DEFAULT_GUI_FONT = 17
BM_GETCHECK = 0x00F0
BM_SETCHECK = 0x00F1
BST_CHECKED = 1
BST_UNCHECKED = 0

class SettingsWindow:
    def __init__(self, gui, con, api, state, labels, startup, choose, icon, bridge_status=lambda: "Not checked"):
        self.g, self.c, self.a = gui, con, api
        self.state, self.labels, self.startup, self.choose = state, labels, startup, choose
        self.icon = icon
        self.bridge_status = bridge_status
        self.status_control = None
        self.hwnd = None
        self.controls = []
        self.checks = {}
        self.page = 0
        self.registered = False

    def open(self, activate=True):
        g, c = self.g, self.c
        if self.hwnd and g.IsWindow(self.hwnd):
            self.refresh()
        else:
            if not self.registered:
                wc = g.WNDCLASS()
                wc.hInstance = self.a.GetModuleHandle(None)
                wc.lpszClassName = "DeskLinkSettingsWindow"
                wc.lpfnWndProc = self.handler
                wc.hCursor = g.LoadCursor(0, c.IDC_ARROW)
                wc.hbrBackground = c.COLOR_BTNFACE + 1
                g.RegisterClass(wc)
                self.registered = True
            style = c.WS_OVERLAPPED | c.WS_CAPTION | c.WS_SYSMENU | c.WS_MINIMIZEBOX
            self.hwnd = g.CreateWindow("DeskLinkSettingsWindow", "DeskLink settings", style,
                                      c.CW_USEDEFAULT, c.CW_USEDEFAULT, 590, 540,
                                      0, 0, self.a.GetModuleHandle(None), None)
            g.SendMessage(self.hwnd, c.WM_SETICON, 0, self.icon)
            g.SendMessage(self.hwnd, c.WM_SETICON, 1, self.icon)
            self.render()
        if activate:
            g.ShowWindow(self.hwnd, c.SW_RESTORE)
            try:
                g.SetForegroundWindow(self.hwnd)
            except Exception:
                pass

    def control(self, kind, label, x, y, w, h, command=0, style=0):
        g, c = self.g, self.c
        handle = g.CreateWindow(kind, label, c.WS_CHILD | c.WS_VISIBLE | style,
                                x, y, w, h, self.hwnd, command,
                                self.a.GetModuleHandle(None), None)
        stock = g.GetStockObject(DEFAULT_GUI_FONT)
        g.SendMessage(handle, c.WM_SETFONT, stock, 1)
        self.controls.append(handle)
        return handle

    def label(self, text, x, y, w=536, h=22):
        return self.control("STATIC", text, x, y, w, h)

    def button(self, text, command, x, y, w=250, h=32):
        return self.control("BUTTON", text, x, y, w, h, command, self.c.WS_TABSTOP)

    def checkbox(self, text, command, y):
        self.checks[command] = self.control("BUTTON", text, 28, y, 520, 32, command,
                                            self.c.WS_TABSTOP | self.c.BS_AUTOCHECKBOX)

    def render(self):
        g = self.g
        for handle in self.controls:
            g.DestroyWindow(handle)
        self.controls.clear()
        self.checks.clear()
        self.status_control = None
        self.label("DeskLink  |  Local, encrypted laptop companion", 24, 18)
        self.label("Manage pairing, privacy and integrations from one place.", 24, 43)
        for i, title in enumerate(PAGES):
            tab = self.button(title, 301+i, 24+i*179, 76, 169, 36)
            g.EnableWindow(tab, i != self.page)
        if self.page == 0:
            self.label("Pair your phone", 24, 132)
            self.label("View the address, pairing key and certificate fingerprint.", 24, 158)
            self.button("Pairing information", 1, 24, 185)
            self.button("Pairing QR", 4, 285, 185)
            self.button("Reset pairing key…", 5, 24, 225)
            self.label("Laptop", 24, 280)
            self.checkbox("Start DeskLink with Windows", 10, 305)
            self.button("Open transfers", 2, 24, 350)
            self.button("Configuration folder", 3, 285, 350)
        elif self.page == 1:
            self.label("Allow paired phones to access these laptop features.", 24, 132)
            self.label("Off by default. Changes apply immediately.", 24, 156)
            for i, label in enumerate(self.labels.values()):
                self.checkbox(label, 100+i, 185+i*34)
        else:
            self.label("Windows notification relay", 24, 126)
            self.status_control = self.label("", 24, 150)
            self.button("Grant Windows access…", 25, 24, 178)
            self.button("Install / repair relay", 20, 285, 178)
            self.button("Refresh relay status", 26, 24, 216)
            self.button("Stop Windows sharing", 27, 285, 216)
            self.label("AI integrations (experimental)", 24, 266)
            self.button("Install Hermes alerts", 21, 24, 294)
            self.button("Install Firefox / Zen ChatGPT alerts", 22, 285, 294)
            self.button("Remove ChatGPT native host", 23, 24, 334)
            self.button("Send test notification", 24, 285, 334)
            self.label("Relay runs on demand or through Windows background tasks.", 24, 393)
            self.label("Windows may show a one-time consent window.", 24, 417)
        self.refresh()

    def refresh(self):
        if self.status_control:
            self.g.SetWindowText(self.status_control, self.bridge_status())
        for command, handle in self.checks.items():
            value = self.startup() if command == 10 else self.state.feature(list(self.labels)[command-100])
            self.g.SendMessage(handle, BM_SETCHECK,
                               BST_CHECKED if value else BST_UNCHECKED, 0)

    def close(self):
        if self.hwnd and self.g.IsWindow(self.hwnd):
            self.g.DestroyWindow(self.hwnd)

    def handler(self, window, message, wparam, lparam):
        g, c = self.g, self.c
        if message == c.WM_COMMAND:
            command = wparam & 0xffff
            if 301 <= command <= 303:
                self.page = command-301
                self.render()
            elif command in (1, 2, 3, 4, 5, 10, 20, 21, 22, 23, 24, 25, 26, 27) or command in self.checks:
                self.choose(window, command)
                self.refresh()
            return 0
        if message == c.WM_CLOSE:
            self.close()
            return 0
        if message == c.WM_DESTROY:
            self.hwnd = None
            self.controls.clear()
            self.checks.clear()
            self.status_control = None
            return 0
        return g.DefWindowProc(window, message, wparam, lparam)
