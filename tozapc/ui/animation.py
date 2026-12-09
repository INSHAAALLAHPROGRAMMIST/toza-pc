"""Silliq o'tishlar: rang aralashtirish, qiymat animatsiyasi, matnning paydo bo'lishi."""

import time
import tkinter as tk

from .theme import C


def _hex_rgb(c):
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def lerp_color(a, b, p):
    p = 0.0 if p < 0 else (1.0 if p > 1 else p)
    ar, ag, ab = _hex_rgb(a)
    br, bg_, bb = _hex_rgb(b)
    return "#%02x%02x%02x" % (int(ar + (br - ar) * p), int(ag + (bg_ - ag) * p), int(ab + (bb - ab) * p))


def ease_out(p):
    return 1 - (1 - p) ** 3


def cancel_tween(widget, key="_tw"):
    setattr(widget, key, getattr(widget, key, 0) + 1)


def tween(widget, start, end, ms, apply, key="_tw", on_done=None, ease=ease_out):
    """Qiymatni start dan end gacha silliq o'zgartiradi. Bir vidjetda bir kalit uchun
    yangi animatsiya eskisini bekor qiladi."""
    token = getattr(widget, key, 0) + 1
    setattr(widget, key, token)
    t0 = time.time()

    def step():
        if getattr(widget, key, 0) != token:
            return
        p = min(1.0, (time.time() - t0) * 1000.0 / max(ms, 1))
        try:
            apply(start + (end - start) * ease(p))
            if p < 1.0:
                widget.after(15, step)
            elif on_done:
                on_done()
        except tk.TclError:
            pass
    step()


def animate_number(lbl, start, end, formatter, ms=520):
    tween(lbl, float(start), float(end), ms, lambda v: lbl.configure(text=formatter(v)), key="_num")


def reveal(widget, final_fg, delay=0, bg=None):
    """Matnni orqa fondan asta-sekin paydo qiladi."""
    bg = bg or C["card"]
    try:
        widget.configure(fg=bg)
    except tk.TclError:
        return

    def go():
        tween(widget, 0.0, 1.0, 280, lambda p: widget.configure(fg=lerp_color(bg, final_fg, p)), key="_rv")
    widget.after(delay, go)
