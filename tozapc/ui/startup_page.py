"""Avtoyuklanish sahifasi."""

import tkinter as tk
from tkinter import messagebox, ttk

from .. import APP_NAME
from ..startup import collect_startup_all, delete_startup_item, set_startup_state
from ..system import open_in_explorer
from ..util import command_path
from .theme import C
from .widgets import Btn, Page, enable_sort, fill_tree, label, make_tree


class StartupPage(Page):
    title = "Avtoyuklanish"
    subtitle = "Windows bilan birga ishga tushadigan dasturlar, xizmatlar va vazifalar"

    def __init__(self, app, parent):
        super().__init__(app, parent)
        self.items = []
        self.loading = False
        self.map = {}

        bar = tk.Frame(self, bg=C["bg"])
        bar.pack(fill="x", pady=(0, 8))
        Btn(bar, "Yangilash", self.reload, "ghost").pack(side="left")
        Btn(bar, "O'chirib qo'yish", lambda: self.toggle(False), "primary").pack(side="left", padx=8)
        Btn(bar, "Yoqish", lambda: self.toggle(True), "ghost").pack(side="left")
        Btn(bar, "Butunlay o'chirish", self.delete, "danger").pack(side="left", padx=8)
        Btn(bar, "Papkani ochish", self.open_loc, "ghost").pack(side="left")

        opts = tk.Frame(self, bg=C["bg"])
        opts.pack(fill="x", pady=(0, 6))
        self.hide_sys = tk.BooleanVar(value=True)
        self.hide_sys.trace_add("write", lambda *a: self.render())
        ttk.Checkbutton(opts, text="Tizim va drayver yozuvlarini yashirish", variable=self.hide_sys,
                        style="Bg.TCheckbutton").pack(side="left")
        self.count_lbl = label(opts, "", 9, color=C["muted"], bg=C["bg"])
        self.count_lbl.pack(side="right")

        wrap, self.tree = make_tree(self, [
            ("state", "Holat", 100, "w"), ("name", "Nomi", 210, "w"), ("source", "Manba", 170, "w"),
            ("cmd", "Buyruq / yo'l", 380, "w"), ("note", "Izoh", 260, "w")], height=14, stretch="cmd")
        wrap.pack(fill="both", expand=True)
        enable_sort(self.tree)
        self.tree.tag_configure("off", foreground="#94a3b8")
        self.tree.tag_configure("bad", foreground=C["danger"], background="#fff1f2")
        self.tree.tag_configure("junk", foreground=C["warn"])

        self.status = label(self, "", 9, color=C["muted"], bg=C["bg"], anchor="w")
        self.status.pack(fill="x", pady=(6, 0))

    def on_show(self):
        if self.app.store.get("startup") is None and not self.loading:
            self.reload()
        else:
            self.items = self.app.store.get("startup") or []
            self.render()

    def reload(self):
        if self.loading:
            return
        self.loading = True
        self.status.configure(text="Yuklanmoqda (rejalashtirilgan vazifalar bir necha soniya oladi)...")

        def done(res, err):
            self.loading = False
            self.items = res or []
            self.app.store["startup"] = self.items
            self.status.configure(text="" if not err else "Xatolik: %s" % err)
            self.render()
            self.app.pages["dashboard"].refresh()

        self.app.run_bg(collect_startup_all, done)

    def render(self):
        self.map = {}
        rows = []
        shown = 0
        for idx, it in enumerate(self.items):
            if self.hide_sys.get() and it.flag == "sys":
                continue
            tags = []
            if not it.enabled:
                tags.append("off")
            elif it.flag in ("bad", "junk"):
                tags.append(it.flag)
            iid = str(idx)
            self.map[iid] = it
            rows.append((iid, ("Yoqilgan" if it.enabled else "O'chirilgan", it.name, it.source, it.command, it.note), tags))
            shown += 1
        fill_tree(self.tree, rows)
        self.count_lbl.configure(text="%d ta yozuv ko'rsatilmoqda (jami %d)" % (shown, len(self.items)))

    def selected(self):
        return [self.map[i] for i in self.tree.selection() if i in self.map]

    def toggle(self, enable):
        sel = self.selected()
        if not sel:
            messagebox.showinfo(APP_NAME, "Avval jadvaldan yozuvni tanlang.")
            return
        if not enable and any(i.flag == "sys" for i in sel):
            if not messagebox.askyesno("Ehtiyot bo'ling",
                                       "Tanlanganlar orasida tizim yoki drayver yozuvlari bor. "
                                       "Ularni o'chirib qo'yish noqulaylik tug'dirishi mumkin. Davom etamizmi?"):
                return
        if any(i.kind == "service" or i.ctx.get("hive") == "HKLM" for i in sel) and not self.app.admin:
            messagebox.showwarning(APP_NAME, "Bu yozuvlarni o'zgartirish uchun administrator huquqi kerak.")
            return

        def work():
            fails = []
            for it in sel:
                try:
                    set_startup_state(it, enable)
                except Exception as exc:
                    fails.append("%s: %s" % (it.name, exc))
            return fails

        def done(fails, err):
            self.render()
            self.app.pages["dashboard"].refresh()
            if err:
                messagebox.showerror(APP_NAME, str(err))
            elif fails:
                messagebox.showwarning(APP_NAME, "Ba'zilarini o'zgartirib bo'lmadi:\n\n" + "\n".join(fails[:8]))
            else:
                self.app.toast("Bajarildi. Xizmatlardagi o'zgarish kompyuter qayta yoqilganda kuchga kiradi.")

        self.app.run_bg(work, done)

    def delete(self):
        sel = self.selected()
        if not sel:
            messagebox.showinfo(APP_NAME, "Avval jadvaldan yozuvni tanlang.")
            return
        if any(i.kind == "service" for i in sel):
            messagebox.showinfo(APP_NAME, "Xizmatlarni butunlay o'chirmaymiz, faqat \"O'chirib qo'yish\" mumkin.")
            return
        if not messagebox.askyesno("Tasdiqlang",
                                   "%d ta yozuv butunlay o'chiriladi (zaxira nusxasi olinadi).\n\n"
                                   "Odatda \"O'chirib qo'yish\" yetarli va xavfsizroq. Davom etamizmi?" % len(sel)):
            return

        def work():
            fails, removed = [], []
            for it in sel:
                try:
                    delete_startup_item(it)
                    removed.append(it)
                except Exception as exc:
                    fails.append("%s: %s" % (it.name, exc))
            return removed, fails

        def done(res, err):
            if err:
                messagebox.showerror(APP_NAME, str(err))
                return
            removed, fails = res
            self.items = [i for i in self.items if i not in removed]
            self.app.store["startup"] = self.items
            self.render()
            self.app.pages["dashboard"].refresh()
            if fails:
                messagebox.showwarning(APP_NAME, "Ba'zilarini o'chirib bo'lmadi:\n\n" + "\n".join(fails[:8]))
            else:
                self.app.toast("O'chirildi: %d ta yozuv" % len(removed))

        self.app.run_bg(work, done)

    def open_loc(self):
        sel = self.selected()
        if not sel:
            return
        p = command_path(sel[0].command)
        if not open_in_explorer(p):
            messagebox.showinfo(APP_NAME, "Fayl joylashuvini ochib bo'lmadi.")
