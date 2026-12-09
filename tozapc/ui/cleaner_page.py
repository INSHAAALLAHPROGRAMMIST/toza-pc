"""Tozalash sahifasi."""

import tkinter as tk
from tkinter import messagebox, ttk

from .. import APP_NAME
from ..cleaner import BROWSER_KEYS, CATEGORIES, clean_category, scan_category
from ..util import fmt_size
from .animation import animate_number
from .theme import FONT, C
from .widgets import Btn, Page, card, label


class CleanerPage(Page):
    title = "Tozalash"
    subtitle = "Vaqtinchalik fayllar va kesh. Faqat siz belgilaganlar o'chadi"

    def __init__(self, app, parent):
        super().__init__(app, parent)
        self.vars, self.size_labels, self.sizes = {}, {}, {}
        self.busy = False

        box = card(self)
        box.pack(fill="x")
        for key, c in CATEGORIES.items():
            row = tk.Frame(box, bg=C["card"])
            row.pack(fill="x", padx=14, pady=2)
            disabled = c["admin"] and not app.admin
            var = tk.BooleanVar(value=c["default"] and not disabled)
            var.trace_add("write", lambda *a: self.update_total())
            self.vars[key] = var
            cb = ttk.Checkbutton(row, text=c["name"], variable=var, style="Card.TCheckbutton")
            cb.pack(side="left")
            if disabled:
                cb.state(["disabled"])
            lbl = label(row, "-", 10, True, width=12, anchor="e")
            lbl.pack(side="right")
            self.size_labels[key] = lbl
            label(row, "   " + c["note"], 8, color=C["muted"]).pack(side="left")

        bar = tk.Frame(self, bg=C["bg"])
        bar.pack(fill="x", pady=(10, 4))
        self.btn_scan = Btn(bar, "Qayta skanerlash", self.start_scan, "ghost")
        self.btn_scan.pack(side="left")
        self.btn_clean = Btn(bar, "Tanlanganlarni tozalash", self.start_clean, "success")
        self.btn_clean.pack(side="left", padx=8)
        self.total_lbl = label(bar, "", 11, True, bg=C["bg"])
        self.total_lbl.pack(side="right")

        self.progress = ttk.Progressbar(self, mode="indeterminate")
        self.progress.pack(fill="x", pady=4)
        self.log = tk.Text(self, height=5, state="disabled", wrap="word", bg=C["card"], relief="flat",
                           font=(FONT, 9), highlightbackground=C["border"], highlightthickness=1)
        self.log.pack(fill="both", expand=True, pady=(4, 0))

    def on_show(self):
        if "scanned" not in self.sizes:
            self.start_scan()

    def write(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_busy(self, busy):
        self.busy = busy
        self.btn_scan.set_enabled(not busy)
        self.btn_clean.set_enabled(not busy)
        self.progress.start(12) if busy else self.progress.stop()

    def selected(self):
        return [k for k, v in self.vars.items() if v.get()]

    def update_total(self):
        total = sum(self.sizes.get(k, 0) for k in self.selected() if isinstance(self.sizes.get(k, 0), (int, float)))
        start = getattr(self, "_total_shown", 0)
        self._total_shown = total
        animate_number(self.total_lbl, start, total, lambda v: "Tanlangan: %s" % fmt_size(v), 380)

    def start_scan(self):
        if self.busy:
            return
        self.set_busy(True)
        self.write("Skanerlanmoqda...")
        for lbl in self.size_labels.values():
            lbl.configure(text="...")

        def work():
            for key, c in CATEGORIES.items():
                if c["admin"] and not self.app.admin:
                    self.app.post(lambda k=key: self._set_size(k, None))
                    continue
                try:
                    size = scan_category(key)
                except Exception:
                    size = 0
                self.app.post(lambda k=key, s=size: self._set_size(k, s))

        def done(_res, _err):
            self.sizes["scanned"] = True
            self.set_busy(False)
            self.update_total()
            self.write("Skanerlash tugadi.")
            self.app.store["clean_total"] = sum(v for k, v in self.sizes.items()
                                                if k != "scanned" and isinstance(v, (int, float)))
            self.app.pages["dashboard"].refresh()

        self.app.run_bg(work, done)

    def _set_size(self, key, size):
        if size is None:
            self.size_labels[key].configure(text="admin kerak")
            self.sizes[key] = 0
        else:
            self.sizes[key] = size
            animate_number(self.size_labels[key], 0, size, fmt_size, 450)

    def start_clean(self):
        if self.busy:
            return
        keys = self.selected()
        if not keys:
            messagebox.showinfo(APP_NAME, "Hech narsa tanlanmagan.")
            return
        names = "\n".join("- " + CATEGORIES[k]["name"] for k in keys)
        extra = ""
        if any(k in keys for k in BROWSER_KEYS):
            extra += "\n\nBrauzer keshi tanlangan: brauzerlarni oldin yoping."
        if "recycle" in keys:
            extra += "\n\nKorzina butunlay bo'shatiladi, fayllarni qaytarib bo'lmaydi."
        if not messagebox.askyesno("Tasdiqlang", "Quyidagilar tozalanadi:\n\n%s%s\n\nDavom etamizmi?" % (names, extra)):
            return
        self.set_busy(True)
        self.write("Tozalash boshlandi...")

        def work():
            total = 0
            for key in keys:
                try:
                    freed, skipped = clean_category(key)
                except Exception as exc:
                    self.app.post(lambda k=key, e=exc: self.write("%s: xatolik (%s)" % (CATEGORIES[k]["name"], e)))
                    continue
                total += freed
                msg = "%s: %s bo'shatildi" % (CATEGORIES[key]["name"], fmt_size(freed))
                if skipped:
                    msg += " (%d ta fayl band, o'tkazib yuborildi)" % skipped
                self.app.post(lambda m=msg: self.write(m))
            self.app.post(lambda t=total: self.write("\nJami bo'shatildi: %s" % fmt_size(t)))
            return total

        def done(res, _err):
            self.set_busy(False)
            self.sizes.pop("scanned", None)
            if res is not None:
                self.app.toast("Jami bo'shatildi: %s" % fmt_size(res))
            self.start_scan()

        self.app.run_bg(work, done)
