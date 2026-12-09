"""Bosh sahifa: disk holati, yangi dasturlar, avtoyuklanish ogohlantirishlari."""

import datetime
import shutil
import tkinter as tk
from tkinter import ttk

from ..startup import KIND_LABEL
from ..system import env
from ..util import fmt_size
from .animation import animate_number, reveal, tween
from .theme import C
from .widgets import Btn, Page, card, label


class DashboardPage(Page):
    title = "Bosh sahifa"
    subtitle = "Kompyuteringiz holatining qisqacha ko'rinishi"

    def __init__(self, app, parent):
        super().__init__(app, parent)
        row = tk.Frame(self, bg=C["bg"])
        row.pack(fill="x")
        self.stats = {}
        self._shown = {}
        self._sig = None
        for i, (key, cap) in enumerate((("disk", "Tizim diskida bo'sh joy"), ("clean", "Tozalanishi mumkin"),
                                        ("startup", "Avtoyuklanishdagi dasturlar"),
                                        ("programs", "O'rnatilgan dasturlar"))):
            c = card(row)
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            row.columnconfigure(i, weight=1, uniform="s")
            v = label(c, "...", 22, True)
            v.pack(anchor="w", padx=16, pady=(14, 0))
            label(c, cap, 9, color=C["muted"]).pack(anchor="w", padx=16, pady=(0, 14))
            self.stats[key] = v

        self.disk_bar = ttk.Progressbar(self, mode="determinate", maximum=100)
        self.disk_bar.pack(fill="x", pady=(10, 12))

        bottom = tk.Frame(self, bg=C["bg"])
        bottom.pack(fill="both", expand=True)
        bottom.columnconfigure(0, weight=1, uniform="b")
        bottom.columnconfigure(1, weight=1, uniform="b")
        bottom.rowconfigure(0, weight=1)

        self.recent_card = card(bottom)
        self.recent_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.warn_card = card(bottom)
        self.warn_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        actions = tk.Frame(self, bg=C["bg"])
        actions.pack(fill="x", pady=(12, 0))
        Btn(actions, "Tozalashga o'tish", lambda: app.show("cleaner"), "success").pack(side="left")
        Btn(actions, "Avtoyuklanishni ko'rish", lambda: app.show("startup"), "primary").pack(side="left", padx=8)
        Btn(actions, "Dasturlar ro'yxati", lambda: app.show("programs"), "ghost").pack(side="left")

    def on_show(self):
        self.refresh()

    def _set_stat(self, key, value, fmt):
        if value is None:
            return
        old = self._shown.get(key)
        if old == value:
            return
        self._shown[key] = value
        animate_number(self.stats[key], 0 if old is None else old, value, fmt, 520)

    def refresh(self):
        def as_int(v):
            return str(int(round(v)))

        try:
            drive = env("SystemDrive", "C:") + "\\"
            total, used, free = shutil.disk_usage(drive)
            self._set_stat("disk", free, fmt_size)
            target = used * 100.0 / total if total else 0
            cur = float(self.disk_bar["value"])
            if abs(cur - target) > 0.05:
                tween(self.disk_bar, cur, target, 650, lambda v: self.disk_bar.configure(value=v), key="_bar")
        except Exception:
            self.stats["disk"].configure(text="?")
        self._set_stat("clean", self.app.store.get("clean_total"), fmt_size)
        st = self.app.store.get("startup")
        if st is not None:
            self._set_stat("startup", sum(1 for i in st if i.enabled), as_int)
        pr = self.app.store.get("programs")
        if pr is not None:
            self._set_stat("programs", len(pr), as_int)

        recent = None
        if pr is not None:
            limit = datetime.datetime.now() - datetime.timedelta(days=14)
            recent = sorted([p for p in pr if p["date"] and p["date"] >= limit and not p["runtime"]],
                            key=lambda p: p["date"], reverse=True)
        flagged = None
        if st is not None:
            flagged = [i for i in st if i.enabled and i.flag in ("bad", "junk")]
        sig = (tuple((p["name"], p["date"]) for p in recent[:9]) if recent is not None else None,
               tuple((i.name, i.flag, i.kind) for i in flagged[:9]) if flagged is not None else None)
        if sig == self._sig:
            return
        self._sig = sig

        for frame in (self.recent_card, self.warn_card):
            for w in frame.winfo_children():
                w.destroy()

        label(self.recent_card, "Oxirgi 14 kunda o'rnatilgan dasturlar", 11, True).pack(anchor="w", padx=16, pady=(14, 6))
        if recent is None:
            label(self.recent_card, "Yuklanmoqda...", 10, color=C["muted"]).pack(anchor="w", padx=16)
        else:
            if not recent:
                label(self.recent_card, "Yangi dastur topilmadi.", 10, color=C["muted"]).pack(anchor="w", padx=16)
            for n, p in enumerate(recent[:9]):
                r = tk.Frame(self.recent_card, bg=C["card"])
                r.pack(fill="x", padx=16, pady=1)
                a = label(r, p["name"][:44], 10)
                a.pack(side="left")
                b = label(r, p["date"].strftime("%Y-%m-%d"), 9, color=C["muted"])
                b.pack(side="right")
                reveal(a, C["text"], 40 * n)
                reveal(b, C["muted"], 40 * n)
            label(self.recent_card, "O'zingiz o'rnatmagan bo'lsa, \"Dasturlar\" bo'limidan o'chiring.", 9,
                  color=C["muted"]).pack(anchor="w", padx=16, pady=(8, 0))

        label(self.warn_card, "Avtoyuklanish ogohlantirishlari", 11, True).pack(anchor="w", padx=16, pady=(14, 6))
        if flagged is None:
            label(self.warn_card, "Yuklanmoqda...", 10, color=C["muted"]).pack(anchor="w", padx=16)
        else:
            if not flagged:
                label(self.warn_card, "Shubhali yozuv topilmadi.", 10, color=C["muted"]).pack(anchor="w", padx=16)
            for n, i in enumerate(flagged[:9]):
                r = tk.Frame(self.warn_card, bg=C["card"])
                r.pack(fill="x", padx=16, pady=1)
                col = C["danger"] if i.flag == "bad" else C["warn"]
                a = label(r, i.name[:34], 10, color=col)
                a.pack(side="left")
                b = label(r, KIND_LABEL.get(i.kind, ""), 9, color=C["muted"])
                b.pack(side="right")
                reveal(a, col, 40 * n)
                reveal(b, C["muted"], 40 * n)
