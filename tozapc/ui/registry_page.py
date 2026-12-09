"""Reestr sahifasi."""

import os
import tkinter as tk
from tkinter import messagebox, ttk

from .. import APP_NAME
from ..registry import list_backups
from ..regscan import fix_registry, scan_registry
from ..system import BACKUP_DIR, open_in_explorer, run_hidden
from .theme import FONT, C, px
from .widgets import Btn, Page, card, fill_tree, label, make_tree


class RegistryPage(Page):
    title = "Reestr"
    subtitle = "Faqat ishonchli turdagi eskirgan yozuvlar. Har safar .reg zaxira olinadi"

    def __init__(self, app, parent):
        super().__init__(app, parent)
        self.issues = []
        self.busy = False

        note = card(self)
        note.pack(fill="x", pady=(0, 8))
        label(note, "Eslatma: reestrni tozalash kompyuterni tezlashtirmaydi, faqat chiqindi yozuvlarni "
                    "olib tashlaydi. Dastur noaniq yozuvlarga tegmaydi va o'chirishdan oldin zaxira oladi.",
              9, color=C["muted"], wraplength=px(820), justify="left").pack(anchor="w", padx=14, pady=10)

        bar = tk.Frame(self, bg=C["bg"])
        bar.pack(fill="x", pady=(0, 8))
        self.btn_scan = Btn(bar, "Muammolarni qidirish", self.scan, "primary")
        self.btn_scan.pack(side="left")
        self.btn_fix = Btn(bar, "Tanlanganlarni tuzatish", self.fix, "success")
        self.btn_fix.pack(side="left", padx=8)
        Btn(bar, "Hammasini belgilash", lambda: self.mark_all(True), "ghost").pack(side="left")
        Btn(bar, "Belgini olish", lambda: self.mark_all(False), "ghost").pack(side="left", padx=8)
        Btn(bar, "Zaxiralar", self.show_backups, "ghost").pack(side="right")

        self.rp = tk.BooleanVar(value=True)
        ttk.Checkbutton(self, text="Tuzatishdan oldin tizimni tiklash nuqtasini tayyorlash (tavsiya etiladi, administrator kerak)",
                        variable=self.rp, style="Bg.TCheckbutton").pack(anchor="w", pady=(0, 6))

        wrap, self.tree = make_tree(self, [
            ("chk", "", 40, "center"), ("cat", "Turi", 180, "w"), ("loc", "Joylashuv", 430, "w"),
            ("why", "Sabab", 280, "w")], height=11, stretch="loc")
        wrap.pack(fill="both", expand=True)
        self.tree.bind("<Button-1>", self._on_click)
        self.status = label(self, "Hali skanerlanmagan.", 9, color=C["muted"], bg=C["bg"], anchor="w")
        self.status.pack(fill="x", pady=(6, 0))
        self.progress = ttk.Progressbar(self, mode="indeterminate")

    def _sym(self, it):
        return "\u2611" if it.checked else "\u2610"

    def render(self):
        rows = [(str(idx), (self._sym(it), it.cat, it.location, it.reason), ())
                for idx, it in enumerate(self.issues)]
        fill_tree(self.tree, rows)

    def _on_click(self, event):
        if self.tree.identify("region", event.x, event.y) != "cell":
            return
        if self.tree.identify_column(event.x) != "#1":
            return
        iid = self.tree.identify_row(event.y)
        if iid:
            it = self.issues[int(iid)]
            it.checked = not it.checked
            self.tree.set(iid, "chk", self._sym(it))
            return "break"

    def mark_all(self, value):
        for it in self.issues:
            it.checked = value
        self.render()

    def set_busy(self, busy):
        self.busy = busy
        self.btn_scan.set_enabled(not busy)
        self.btn_fix.set_enabled(not busy)
        if busy:
            self.progress.pack(fill="x", pady=(4, 0))
            self.progress.start(12)
        else:
            self.progress.stop()
            self.progress.pack_forget()

    def scan(self):
        if self.busy:
            return
        self.set_busy(True)
        self.status.configure(text="Qidirilmoqda...")

        def done(res, err):
            self.set_busy(False)
            if err:
                self.status.configure(text="Xatolik: %s" % err)
                return
            self.issues = res or []
            self.render()
            self.status.configure(text="%d ta muammo topildi." % len(self.issues) if self.issues
                                  else "Muammo topilmadi. Reestr toza.")

        self.app.run_bg(lambda: scan_registry(self.app.admin), done)

    def fix(self):
        if self.busy:
            return
        chosen = [i for i in self.issues if i.checked]
        if not chosen:
            messagebox.showinfo(APP_NAME, "Hech narsa belgilanmagan.")
            return
        if not self.app.admin and any(i.hive == "HKLM" for i in chosen):
            messagebox.showwarning(APP_NAME, "HKLM yozuvlarini tuzatish uchun administrator huquqi kerak.")
            return
        if not messagebox.askyesno("Tasdiqlang",
                                   "%d ta yozuv o'chiriladi. Avval .reg zaxira nusxalari olinadi "
                                   "(\"Zaxiralar\" tugmasi orqali tiklash mumkin).\n\nDavom etamizmi?" % len(chosen)):
            return
        self.set_busy(True)
        self.status.configure(text="Tuzatilmoqda...")
        restore = self.rp.get() and self.app.admin

        def work():
            return fix_registry(chosen, restore, lambda m: self.app.post(lambda: self.status.configure(text=m)))

        def done(res, err):
            self.set_busy(False)
            if err:
                messagebox.showerror(APP_NAME, str(err))
                return
            ok, failed = res
            self.status.configure(text="Tuzatildi: %d, bajarilmadi: %d. Zaxiralar: %s" % (ok, failed, BACKUP_DIR))
            self.app.toast("Tuzatildi: %d ta%s" % (ok, (", bajarilmadi: %d" % failed) if failed else ""),
                           "warn" if failed else "ok")
            self.scan()

        self.app.run_bg(work, done)

    def show_backups(self):
        win = tk.Toplevel(self.app)
        win.title("Reestr zaxiralari")
        win.configure(bg=C["bg"])
        win.geometry("%dx%d" % (px(620), px(380)))
        label(win, "Zaxira nusxalar (.reg). Tiklash uchun tanlab, \"Tiklash\" ni bosing.", 10, bg=C["bg"]).pack(
            anchor="w", padx=14, pady=(12, 6))
        lb = tk.Listbox(win, font=(FONT, 9), activestyle="none", selectmode="browse",
                        highlightbackground=C["border"], relief="flat")
        lb.pack(fill="both", expand=True, padx=14)
        files = list_backups()
        for f in files:
            lb.insert("end", os.path.basename(f))
        if not files:
            lb.insert("end", "(zaxira yo'q)")

        def restore():
            sel = lb.curselection()
            if not sel or not files:
                return
            f = files[sel[0]]
            if messagebox.askyesno("Tiklash", "%s faylidagi yozuvlar reestrga qayta qo'shiladi. Davom etamizmi?"
                                   % os.path.basename(f), parent=win):
                cp = run_hidden(["reg", "import", f], 60)
                if cp.returncode == 0:
                    messagebox.showinfo(APP_NAME, "Tiklandi.", parent=win)
                else:
                    messagebox.showerror(APP_NAME, "Tiklab bo'lmadi (HKLM uchun administrator kerak bo'lishi mumkin).",
                                         parent=win)

        row = tk.Frame(win, bg=C["bg"])
        row.pack(fill="x", padx=14, pady=10)
        Btn(row, "Tiklash", restore, "primary").pack(side="left")
        Btn(row, "Papkani ochish", lambda: open_in_explorer(BACKUP_DIR + "\\") if os.path.isdir(BACKUP_DIR) else None,
            "ghost").pack(side="left", padx=8)
