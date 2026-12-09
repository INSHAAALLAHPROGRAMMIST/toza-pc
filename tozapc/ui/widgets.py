"""Umumiy vidjetlar: tugma, kartochka, jadval, yon menyu bandi, sahifa asosi."""

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from ..util import parse_size_text
from .animation import cancel_tween, lerp_color, tween
from .theme import FONT, C, px


def round_rect(cv, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


class Btn(tk.Canvas):
    """Yumaloq burchakli tugma: bosganda va ustiga kelganda rang silliq o'zgaradi."""
    KINDS = {
        "primary": (C["primary"], C["primary_h"], "#ffffff"),
        "success": (C["success"], C["success_h"], "#ffffff"),
        "danger": (C["danger"], C["danger_h"], "#ffffff"),
        "ghost": (C["ghost"], C["ghost_h"], C["text"]),
    }

    def __init__(self, parent, text, command, kind="primary"):
        self.base, self.hover, self.fg = self.KINDS[kind]
        self.command = command
        self.enabled = True
        font = tkfont.Font(family=FONT, size=10, weight="bold")
        w = font.measure(text) + px(36)
        h = font.metrics("linespace") + px(18)
        try:
            pbg = parent.cget("bg")
        except tk.TclError:
            pbg = C["bg"]
        super().__init__(parent, width=w, height=h, bg=pbg, highlightthickness=0, bd=0, cursor="hand2")
        self._bw, self._bh, self._bfont = w, h, font
        self._cur = self.base
        self._shape = round_rect(self, 1, 1, w - 1, h - 1, px(9), fill=self.base, outline=self.base)
        self._txt = self.create_text(w // 2, h // 2, text=text, fill=self.fg, font=font)
        self.bind("<Enter>", lambda e: self.enabled and self._go(self.hover))
        self.bind("<Leave>", lambda e: self.enabled and self._go(self.base))
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _paint(self, col):
        self._cur = col
        self.itemconfigure(self._shape, fill=col, outline=col)

    def _go(self, target):
        start = self._cur
        tween(self, 0.0, 1.0, 130, lambda p: self._paint(lerp_color(start, target, p)))

    def _on_press(self, _e):
        if self.enabled:
            cancel_tween(self)
            self._paint(lerp_color(self.hover, "#000000", 0.14))

    def _on_release(self, e):
        if not self.enabled:
            return
        inside = 0 <= e.x <= self._bw and 0 <= e.y <= self._bh
        self._go(self.hover if inside else self.base)
        if inside and self.command:
            self.command()

    def set_enabled(self, enabled):
        self.enabled = enabled
        if enabled:
            self.itemconfigure(self._txt, fill=self.fg)
            self.configure(cursor="hand2")
            self._go(self.base)
        else:
            self.itemconfigure(self._txt, fill="#94a3b8")
            self.configure(cursor="arrow")
            self._go("#cbd5e1")


def card(parent, **kw):
    return tk.Frame(parent, bg=C["card"], highlightbackground=C["border"], highlightthickness=1, **kw)


def label(parent, text, size=10, bold=False, color=None, bg=None, **kw):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                    fg=color or C["text"], bg=bg or C["card"], **kw)


def make_tree(parent, cols, height=10, stretch=None):
    wrap = tk.Frame(parent, bg=C["card"], highlightbackground=C["border"], highlightthickness=1)
    ids = [c[0] for c in cols]
    tree = ttk.Treeview(wrap, columns=ids, show="headings", selectmode="extended", height=height)
    for cid, title, width, anchor in cols:
        tree.heading(cid, text=title)
        tree.column(cid, width=px(width), anchor=anchor, stretch=(cid == (stretch or cols[-1][0])))
    vs = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vs.set)
    tree.pack(side="left", fill="both", expand=True)
    vs.pack(side="right", fill="y")
    return wrap, tree


def fill_tree(tree, rows, chunk=40):
    """Jadvalni bo'laklab to'ldiradi: katta ro'yxatda ham oyna qotib qolmaydi."""
    token = getattr(tree, "_fill", 0) + 1
    tree._fill = token
    tree.delete(*tree.get_children())

    def step(i):
        if getattr(tree, "_fill", 0) != token:
            return
        try:
            for iid, values, tags in rows[i:i + chunk]:
                tree.insert("", "end", iid=iid, values=values, tags=tags)
            if i + chunk < len(rows):
                tree.after(6, lambda: step(i + chunk))
        except tk.TclError:
            pass
    step(0)


def enable_sort(tree):
    def sort_by(col, reverse):
        rows = [(tree.set(i, col), i) for i in tree.get_children("")]

        def key(x):
            n = parse_size_text(x[0])
            return (0, n, "") if n is not None else (1, 0, x[0].lower())
        rows.sort(key=key, reverse=reverse)
        for idx, (_, iid) in enumerate(rows):
            tree.move(iid, "", idx)
        tree.heading(col, command=lambda: sort_by(col, not reverse))
    for c in tree["columns"]:
        tree.heading(c, command=lambda c=c: sort_by(c, False))


class NavItem(tk.Frame):
    def __init__(self, parent, icon, text, command):
        super().__init__(parent, bg=C["side"], cursor="hand2")
        self.command = command
        self.bar = tk.Frame(self, width=4, bg=C["side"])
        self.bar.pack(side="left", fill="y")
        self.lbl = tk.Label(self, text="  %s   %s" % (icon, text), bg=C["side"], fg="#cbd5e1",
                            font=(FONT, 11), anchor="w", padx=10, pady=11, cursor="hand2")
        self.lbl.pack(side="left", fill="x", expand=True)
        self.active = False
        self._now = (C["side"], "#cbd5e1", C["side"])
        for w in (self, self.lbl, self.bar):
            w.bind("<Enter>", lambda e: self._paint(True))
            w.bind("<Leave>", lambda e: self._paint(False))
            w.bind("<Button-1>", lambda e: self.command())

    def _targets(self, hover):
        if self.active:
            return C["side_active"], "#ffffff", C["accent"]
        if hover:
            return C["side_hover"], "#ffffff", C["side_hover"]
        return C["side"], "#cbd5e1", C["side"]

    def _paint(self, hover):
        tb, tf, tr = self._targets(hover)
        sb, sf, sr = self._now

        def apply(p):
            b, f, r = lerp_color(sb, tb, p), lerp_color(sf, tf, p), lerp_color(sr, tr, p)
            self._now = (b, f, r)
            self.configure(bg=b)
            self.lbl.configure(bg=b, fg=f)
            self.bar.configure(bg=r)
        tween(self, 0.0, 1.0, 150, apply)

    def set_active(self, active):
        self.active = active
        self._paint(False)


class Page(tk.Frame):
    title = ""
    subtitle = ""

    def __init__(self, app, parent):
        super().__init__(parent, bg=C["bg"])
        self.app = app

    def on_show(self):
        pass
