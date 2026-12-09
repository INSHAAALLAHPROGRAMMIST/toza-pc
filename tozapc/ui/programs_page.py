"""Dasturlar sahifasi."""

import datetime
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk

from .. import APP_NAME
from ..programs import collect_programs
from ..system import open_in_explorer
from ..util import fmt_size
from .theme import FONT, C
from .widgets import Btn, Page, enable_sort, fill_tree, label, make_tree


class ProgramsPage(Page):
    title = "Dasturlar"
    subtitle = "O'rnatilgan dasturlar. Ustun sarlavhasini bosib saralang"

    def __init__(self, app, parent):
        super().__init__(app, parent)
        self.rows = {}
        bar = tk.Frame(self, bg=C["bg"])
        bar.pack(fill="x", pady=(0, 8))
        Btn(bar, "Yangilash", self.reload, "ghost").pack(side="left")
        Btn(bar, "O'chirish (Uninstall)", self.uninstall, "danger").pack(side="left", padx=8)
        Btn(bar, "Papkani ochish", self.open_loc, "ghost").pack(side="left")
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *a: self.render())
        e = tk.Entry(bar, textvariable=self.search, font=(FONT, 10), relief="flat",
                     highlightbackground=C["border"], highlightcolor=C["primary"], highlightthickness=1, width=28)
        e.pack(side="right", ipady=5)
        label(bar, "Qidirish:", 10, color=C["muted"], bg=C["bg"]).pack(side="right", padx=(0, 6))

        opts = tk.Frame(self, bg=C["bg"])
        opts.pack(fill="x", pady=(0, 6))
        self.hide_rt = tk.BooleanVar(value=True)
        self.hide_rt.trace_add("write", lambda *a: self.render())
        ttk.Checkbutton(opts, text="Runtime va Redistributable paketlarini yashirish", variable=self.hide_rt,
                        style="Bg.TCheckbutton").pack(side="left")
        self.count = label(opts, "", 9, color=C["muted"], bg=C["bg"])
        self.count.pack(side="right")

        wrap, self.tree = make_tree(self, [
            ("name", "Nomi", 300, "w"), ("ver", "Versiya", 110, "w"), ("pub", "Nashr qiluvchi", 200, "w"),
            ("date", "O'rnatilgan", 100, "w"), ("size", "Hajm", 90, "e")], height=14, stretch="name")
        wrap.pack(fill="both", expand=True)
        enable_sort(self.tree)
        self.tree.tag_configure("recent", background=C["recent_bg"])
        label(self, "Sariq fon: oxirgi 14 kunda o'rnatilgan. Sana yonidagi (~) belgisi taxminiy sana ekanini bildiradi.",
              9, color=C["muted"], bg=C["bg"], anchor="w").pack(fill="x", pady=(6, 0))

    def on_show(self):
        if self.app.store.get("programs") is None:
            self.reload()
        else:
            self.render()

    def reload(self):
        def done(res, err):
            self.app.store["programs"] = res or []
            self.render()
            self.app.pages["dashboard"].refresh()
        self.app.run_bg(collect_programs, done)

    def render(self):
        self.rows = {}
        out = []
        progs = self.app.store.get("programs") or []
        q = self.search.get().strip().lower()
        limit = datetime.datetime.now() - datetime.timedelta(days=14)
        progs = sorted(progs, key=lambda p: p["date"] or datetime.datetime(1900, 1, 1), reverse=True)
        n = 0
        for idx, p in enumerate(progs):
            if self.hide_rt.get() and p["runtime"]:
                continue
            if q and q not in (p["name"] + " " + p["publisher"]).lower():
                continue
            iid = str(idx)
            self.rows[iid] = p
            d = ""
            if p["date"]:
                d = p["date"].strftime("%Y-%m-%d") + (" ~" if p["approx"] else "")
            tags = ("recent",) if p["date"] and p["date"] >= limit else ()
            out.append((iid, (p["name"], p["version"], p["publisher"], d,
                              fmt_size(p["size"]) if p["size"] else ""), tags))
            n += 1
        fill_tree(self.tree, out)
        self.count.configure(text="%d ta dastur" % n)

    def uninstall(self):
        sel = [self.rows[i] for i in self.tree.selection() if i in self.rows]
        if not sel:
            messagebox.showinfo(APP_NAME, "Avval dasturni tanlang.")
            return
        p = sel[0]
        if not p["uninstall"]:
            messagebox.showinfo(APP_NAME, "Bu dastur uchun o'chirish buyrug'i topilmadi. "
                                          "Windows Sozlamalari orqali o'chiring.")
            return
        if messagebox.askyesno("Tasdiqlang", "\"%s\" ning o'z o'chirish dasturi ishga tushiriladi. Davom etamizmi?" % p["name"]):
            try:
                subprocess.Popen(p["uninstall"], shell=True)
                self.app.toast("O'chirish dasturi ochildi. Tugagach \"Yangilash\" ni bosing.")
            except Exception as exc:
                messagebox.showerror(APP_NAME, "Ishga tushirib bo'lmadi: %s" % exc)

    def open_loc(self):
        sel = [self.rows[i] for i in self.tree.selection() if i in self.rows]
        if sel and sel[0]["location"] and open_in_explorer(sel[0]["location"].strip('"')):
            return
        messagebox.showinfo(APP_NAME, "Papka joylashuvi ma'lum emas.")
