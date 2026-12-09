"""Asosiy oyna: yon menyu, sahifalar, fon ishlari navbati, xabarlar."""

import ctypes
import os
import queue
import threading
import tkinter as tk
from tkinter import messagebox

from .. import APP_NAME, VERSION
from ..programs import collect_programs
from ..registry import winreg
from ..startup import collect_startup_all
from ..system import is_admin, relaunch_as_admin
from .animation import reveal, tween
from .cleaner_page import CleanerPage
from .dashboard_page import DashboardPage
from .programs_page import ProgramsPage
from .registry_page import RegistryPage
from .startup_page import StartupPage
from .theme import FONT, SCALE, C, px, setup_styles
from .widgets import Btn, NavItem


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        SCALE[0] = max(1.0, self.winfo_fpixels("1i") / 96.0)
        self.title("%s %s" % (APP_NAME, VERSION))
        self.geometry("%dx%d" % (px(1120), px(780)))
        self.minsize(px(980), px(680))
        self.configure(bg=C["bg"])
        setup_styles(self)

        self.admin = is_admin()
        self.store = {"programs": None, "startup": None, "clean_total": None}
        self.q = queue.Queue()
        self.pages = {}
        self.navs = {}
        self.current = None
        self._toast = None
        self._toast_job = None

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        side = tk.Frame(self, bg=C["side"], width=px(230))
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        tk.Label(side, text="TozaPC", bg=C["side"], fg="#ffffff", font=(FONT, 20, "bold")).pack(
            anchor="w", padx=22, pady=(22, 0))
        tk.Label(side, text="Xavfsiz tozalagich", bg=C["side"], fg="#94a3b8", font=(FONT, 9)).pack(
            anchor="w", padx=24, pady=(0, 20))
        for key, icon, text in (("dashboard", "\u2302", "Bosh sahifa"), ("cleaner", "\u2726", "Tozalash"),
                                ("startup", "\u26A1", "Avtoyuklanish"), ("registry", "\u25A4", "Reestr"),
                                ("programs", "\u2630", "Dasturlar")):
            nav = NavItem(side, icon, text, lambda k=key: self.show(k))
            nav.pack(fill="x")
            self.navs[key] = nav
        tk.Label(side, text="Internetga ulanmaydi\nHech narsa o'rnatmaydi", bg=C["side"], fg="#64748b",
                 font=(FONT, 8), justify="left").pack(side="bottom", anchor="w", padx=22, pady=16)

        main = tk.Frame(self, bg=C["bg"])
        main.grid(row=0, column=1, sticky="nsew", padx=22, pady=18)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        head = tk.Frame(main, bg=C["bg"])
        head.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        titles = tk.Frame(head, bg=C["bg"])
        titles.pack(side="left")
        self.h_title = tk.Label(titles, text="", bg=C["bg"], fg=C["text"], font=(FONT, 20, "bold"))
        self.h_title.pack(anchor="w")
        self.h_sub = tk.Label(titles, text="", bg=C["bg"], fg=C["muted"], font=(FONT, 10))
        self.h_sub.pack(anchor="w")
        if not self.admin:
            warn = tk.Frame(head, bg="#fef3c7", highlightbackground="#fcd34d", highlightthickness=1)
            warn.pack(side="right")
            tk.Label(warn, text="Administrator huquqi yo'q", bg="#fef3c7", fg="#92400e",
                     font=(FONT, 9, "bold")).pack(side="left", padx=(10, 8), pady=6)
            Btn(warn, "Administrator sifatida ochish", self.elevate, "primary").pack(side="left", padx=(0, 6), pady=4)

        container = tk.Frame(main, bg=C["bg"])
        container.grid(row=1, column=0, sticky="nsew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        for key, cls in (("dashboard", DashboardPage), ("cleaner", CleanerPage), ("startup", StartupPage),
                         ("registry", RegistryPage), ("programs", ProgramsPage)):
            page = cls(self, container)
            self.pages[key] = page

        self.after(80, self._poll)
        self.show("dashboard")
        self._preload()
        self.protocol("WM_DELETE_WINDOW", self._close)
        try:
            self.attributes("-alpha", 0.0)
            self.after(40, lambda: tween(self, 0.0, 1.0, 380, lambda v: self.attributes("-alpha", v), key="_fade"))
        except tk.TclError:
            pass

    # --- fon ishlari ---
    def post(self, fn):
        self.q.put((lambda r, e: fn(), None, None))

    def run_bg(self, func, callback=None):
        def worker():
            try:
                res, err = func(), None
            except Exception as exc:
                res, err = None, exc
            self.q.put((callback, res, err))
        threading.Thread(target=worker, daemon=True).start()

    def _poll(self):
        try:
            while True:
                cb, res, err = self.q.get_nowait()
                if cb:
                    cb(res, err)
        except queue.Empty:
            pass
        self.after(80, self._poll)

    def _preload(self):
        def prog_done(res, err):
            self.store["programs"] = res or []
            self.pages["dashboard"].refresh()

        def start_done(res, err):
            self.store["startup"] = res or []
            self.pages["dashboard"].refresh()

        self.run_bg(collect_programs, prog_done)
        self.run_bg(collect_startup_all, start_done)
        self.pages["cleaner"].start_scan()

    def show(self, key):
        page = self.pages[key]
        old = self.current
        self.h_title.configure(text=page.title)
        self.h_sub.configure(text=page.subtitle)
        reveal(self.h_title, C["text"], 0, C["bg"])
        reveal(self.h_sub, C["muted"], 40, C["bg"])
        for k, nav in self.navs.items():
            nav.set_active(k == key)
        if old is page:
            page.on_show()
            return
        self.current = page
        if old is None:
            page.place(x=0, y=0, relwidth=1, relheight=1)
            page.tkraise()
        else:
            dx = px(36)
            page.place(x=dx, y=0, relwidth=1, relheight=1)
            page.tkraise()

            def finish():
                if old is not self.current:
                    old.place_forget()
            tween(page, dx, 0, 240, lambda v: page.place_configure(x=int(v)), key="_slide", on_done=finish)
        page.on_show()

    def toast(self, text, kind="ok"):
        """Pastdan chiqadigan yumshoq xabar."""
        colors = {"ok": C["accent"], "warn": "#f59e0b", "err": "#ef4444"}
        if self._toast is None:
            self._toast = tk.Frame(self, bg="#0f172a")
            self._toast_bar = tk.Frame(self._toast, width=5, bg=C["accent"])
            self._toast_bar.pack(side="left", fill="y")
            self._toast_lbl = tk.Label(self._toast, bg="#0f172a", fg="#f8fafc", font=(FONT, 10),
                                       padx=14, pady=11)
            self._toast_lbl.pack(side="left")
        self._toast_bar.configure(bg=colors.get(kind, C["accent"]))
        self._toast_lbl.configure(text=text)
        if self._toast_job:
            self.after_cancel(self._toast_job)
        hidden, shown = px(80), -px(28)
        self._toast.place(relx=0.5, rely=1.0, y=hidden, anchor="s")
        self._toast.lift()
        tween(self._toast, hidden, shown, 260, lambda v: self._toast.place_configure(y=int(v)))
        self._toast_job = self.after(3800, self._hide_toast)

    def _hide_toast(self):
        self._toast_job = None
        if self._toast is None:
            return
        tween(self._toast, -px(28), px(80), 240, lambda v: self._toast.place_configure(y=int(v)),
              on_done=self._toast.place_forget)

    def _close(self):
        try:
            self.after(500, self.destroy)
            tween(self, 1.0, 0.0, 170, lambda v: self.attributes("-alpha", v), key="_fade", on_done=self.destroy)
        except tk.TclError:
            self.destroy()

    def elevate(self):
        if relaunch_as_admin():
            self.destroy()
        else:
            messagebox.showinfo(APP_NAME, "Administrator sifatida ochib bo'lmadi. "
                                          "Dastur faylini o'ng tugma bilan bosib \"Run as administrator\" ni tanlang.")


def main():
    if os.name != "nt" or winreg is None:
        print("Bu dastur faqat Windows uchun.")
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    app = App()
    app.mainloop()
