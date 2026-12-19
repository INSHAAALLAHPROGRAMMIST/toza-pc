"""Buyruq qatori. Argumentsiz ishga tushirilsa, oyna ochiladi."""

import argparse
import os
import sys

from . import __version__
from .categories import build
from .cleaner import clean, is_admin, scan
from .journal import log_path
from .util import fmt_size


def _parser():
    parser = argparse.ArgumentParser(
        prog="tozalinux", description="Linux uchun reklamasiz tozalagich. Argumentsiz bo'lsa, oyna ochiladi.")
    parser.add_argument("keys", nargs="*", help="tozalash turlari (bo'sh bo'lsa, standart belgilanganlar)")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--list", action="store_true", help="turlar ro'yxatini ko'rsatish")
    action.add_argument("--scan", action="store_true", help="hech narsani o'chirmasdan hajmini hisoblash")
    action.add_argument("--clean", action="store_true", help="tanlangan turlarni tozalash")
    parser.add_argument("--yes", action="store_true", help="--clean da tasdiq so'ramaslik")
    parser.add_argument("--version", action="version", version=f"TozaLinux {__version__}")
    return parser


def _select(categories, keys, admin):
    """Tanlangan turlar va o'tkazib yuborilgan (root kerak) turlar."""
    unknown = [k for k in keys if k not in categories]
    if unknown:
        raise SystemExit(f"Noma'lum tur: {', '.join(unknown)}. Ro'yxat: tozalinux --list")
    chosen = [categories[k] for k in keys] if keys else [c for c in categories.values() if c.default]
    return [c for c in chosen if admin or not c.admin], [c for c in chosen if c.admin and not admin]


def main(argv=None, out=print):
    args = _parser().parse_args(argv)
    categories, admin = build(), is_admin()

    if args.list:
        for c in categories.values():
            tags = ("root" if c.admin else "") + (" standart" if c.default else "")
            out(f"{c.key:10} {c.name}  [{tags.strip() or '-'}]")
        return 0

    if args.scan or args.clean:
        chosen, skipped = _select(categories, args.keys, admin)
        for c in skipped:
            out(f"O'tkazildi (root kerak, sudo bilan oching): {c.name}")
        home = os.path.expanduser("~")
        sizes = {c.key: scan(c, home) for c in chosen}
        for c in chosen:
            out(f"{fmt_size(sizes[c.key]):>10}  {c.name}")
        out(f"{fmt_size(sum(sizes.values())):>10}  Jami")
        if args.scan or not chosen:
            return 0
        if not args.yes and input("O'chirilsinmi? (ha/yo'q): ").strip().lower() not in ("ha", "h", "yes", "y"):
            out("Bekor qilindi.")
            return 1
        freed = 0
        for c in chosen:
            amount, left = clean(c, home)
            freed += amount
            out(f"Tozalandi: {c.name}: {fmt_size(amount)}" + (f" ({left} ta fayl o'tkazildi)" if left else ""))
        out(f"Jami bo'shatildi: {fmt_size(freed)}. Jurnal: {log_path()}")
        return 0

    try:
        from .gui import main as gui_main  # tkinter faqat oyna kerak bo'lganda yuklanadi
    except ImportError:
        out("Oyna uchun tkinter kerak (masalan: sudo apt install python3-tk). Buyruq qatori: tozalinux --list")
        return 2
    return gui_main()


if __name__ == "__main__":
    sys.exit(main())
