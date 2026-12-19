"""Tk oynasi: turlarni belgilab, hajmini ko'rib, tozalash."""

import os
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from . import __version__
from .categories import build
from .cleaner import clean, is_admin, scan
from .journal import log_path
from .util import fmt_size


class App(tk.Tk):
    def __init__(self, categories=None, home=None):
        super().__init__()
        self.title(f"TozaLinux {__version__}")
        self.minsize(560, 420)
        self.home = home or os.path.expanduser("~")
        self.categories = categories or build(self.home)
        self.admin = is_admin()
        self.busy = False
        self.events = queue.Queue()
        self.checks, self.size_labels = {}, {}

        ttk.Label(self, text="TozaLinux", font=("TkDefaultFont", 16, "bold")).pack(anchor="w", padx=14, pady=(12, 0))
        note = "Faqat ro'yxatdagi joylar tozalanadi; hujjatlar, parollar va brauzer tarixiga tegilmaydi."
        ttk.Label(self, text=note, wraplength=520, foreground="#666").pack(anchor="w", padx=14, pady=(0, 8))

        rows = ttk.Frame(self)
        rows.pack(fill="both", expand=True, padx=14)
        for key, cat in self.categories.items():
            blocked = cat.admin and not self.admin
            self.checks[key] = tk.BooleanVar(value=cat.default and not blocked)
            row = ttk.Frame(rows)
            row.pack(fill="x", pady=2)
            check = ttk.Checkbutton(row, text=cat.name, variable=self.checks[key], command=self.refresh)
            check.pack(side="left")
            check.state(["disabled"] if blocked else [])
            self.size_labels[key] = ttk.Label(row, text="root kerak" if blocked else "-", width=12, anchor="e")
            self.size_labels[key].pack(side="right")

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=14, pady=10)
        self.scan_button = ttk.Button(bar, text="Hajmini hisoblash", command=self.start_scan)
        self.scan_button.pack(side="left")
        self.clean_button = ttk.Button(bar, text="Tozalash", command=self.start_clean)
        self.clean_button.pack(side="left", padx=8)
        self.status = ttk.Label(self, text="Tayyor.", anchor="w")
        self.status.pack(fill="x", padx=14, pady=(0, 10))
        self.after(100, self._poll)

    def selected(self):
        return [c for k, c in self.categories.items() if self.checks[k].get() and not (c.admin and not self.admin)]

    def refresh(self):
        state = ["disabled"] if self.busy else ["!disabled"]
        self.scan_button.state(state)
        self.clean_button.state(["disabled"] if self.busy or not self.selected() else ["!disabled"])

    def _run(self, text, job, done):
        if self.busy:
            return
        self.busy = True
        self.status.configure(text=text)
        self.refresh()

        def work():
            try:
                result, error = job(), None
            except Exception as exc:  # xato oynada ko'rsatiladi
                result, error = None, exc
            self.events.put(lambda: self._finish(done, result, error))

        threading.Thread(target=work, daemon=True).start()

    def _finish(self, done, result, error):
        self.busy = False
        if error is not None:
            self.status.configure(text=f"Xato: {error}")
        else:
            done(result)
        self.refresh()

    def _poll(self):
        try:
            while True:
                self.events.get_nowait()()
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def start_scan(self):
        chosen = self.selected()
        self._run("Hisoblanmoqda...", lambda: {c.key: scan(c, self.home) for c in chosen}, self._scanned)

    def _scanned(self, sizes):
        for key, size in sizes.items():
            self.size_labels[key].configure(text=fmt_size(size))
        self.status.configure(text=f"Jami: {fmt_size(sum(sizes.values()))}")

    def start_clean(self):
        chosen = self.selected()
        names = "\n".join("- " + c.name for c in chosen)
        if not messagebox.askyesno("Tozalash", f"Quyidagilar tozalanadi:\n{names}\n\nDavom etilsinmi?"):
            return
        self._run("Tozalanmoqda...", lambda: {c.key: clean(c, self.home)[0] for c in chosen}, self._cleaned)

    def _cleaned(self, freed):
        for key, size in freed.items():
            self.size_labels[key].configure(text="0 B")
        self.status.configure(text=f"Bo'shatildi: {fmt_size(sum(freed.values()))}. Jurnal: {log_path()}")


def main():
    try:
        app = App()
    except tk.TclError as error:
        print(f"Oyna ochilmadi ({error}). Buyruq qatoridan foydalaning: tozalinux --list", flush=True)
        return 2
    app.mainloop()
    return 0
