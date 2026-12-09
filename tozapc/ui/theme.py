"""Ranglar, shrift va ttk uslublari."""

import tkinter as tk
from tkinter import ttk

FONT = "Segoe UI"
C = {
    "bg": "#f1f5f9", "card": "#ffffff", "border": "#e2e8f0", "text": "#0f172a", "muted": "#64748b",
    "side": "#0b1220", "side_hover": "#162036", "side_active": "#1b2a4a", "accent": "#22c55e",
    "primary": "#2563eb", "primary_h": "#1d4ed8", "success": "#16a34a", "success_h": "#15803d",
    "danger": "#dc2626", "danger_h": "#b91c1c", "ghost": "#e2e8f0", "ghost_h": "#cbd5e1",
    "warn": "#d97706", "bad_bg": "#fee2e2", "recent_bg": "#fef9c3",
}
SCALE = [1.0]


def px(n):
    return int(n * SCALE[0])


def setup_styles(root):
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure("Treeview", background=C["card"], fieldbackground=C["card"], foreground=C["text"],
                 rowheight=px(30), font=(FONT, 10), borderwidth=0)
    st.configure("Treeview.Heading", background="#e8edf4", foreground=C["text"],
                 font=(FONT, 10, "bold"), relief="flat", padding=(8, 7))
    st.map("Treeview.Heading", background=[("active", "#dbe3ee")])
    st.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", C["text"])])
    st.configure("Card.TCheckbutton", background=C["card"], foreground=C["text"], font=(FONT, 10))
    st.map("Card.TCheckbutton", background=[("active", C["card"])])
    st.configure("Bg.TCheckbutton", background=C["bg"], foreground=C["text"], font=(FONT, 10))
    st.map("Bg.TCheckbutton", background=[("active", C["bg"])])
    st.configure("Horizontal.TProgressbar", troughcolor="#e2e8f0", background=C["accent"],
                 bordercolor="#e2e8f0", lightcolor=C["accent"], darkcolor=C["accent"], thickness=px(8))
    st.configure("Vertical.TScrollbar", background="#cbd5e1", troughcolor=C["card"], bordercolor=C["card"],
                 arrowcolor=C["muted"])
