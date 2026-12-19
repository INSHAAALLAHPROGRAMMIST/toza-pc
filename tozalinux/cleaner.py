"""Fayllarni topish (skanerlash) va o'chirish."""

import os
import time
from dataclasses import dataclass

from .journal import journal
from .safety import is_inside, is_safe_root


@dataclass
class Target:
    """Tozalanadigan papka. prefix/suffix berilsa, faqat mos nomli fayllar olinadi."""

    path: str
    prefix: str = ""
    suffix: str = ""
    recursive: bool = True
    min_age: int = 0  # soniya: undan yangi fayllarga tegilmaydi
    own_only: bool = False  # faqat shu foydalanuvchining fayllari

    def match(self, name):
        low = name.lower()
        return low.startswith(self.prefix) and low.endswith(self.suffix)


@dataclass
class Category:
    key: str
    name: str
    note: str
    admin: bool  # root huquqi kerakmi
    default: bool  # oyna ochilganda belgilanganmi
    targets: list


def is_admin():
    return hasattr(os, "geteuid") and os.geteuid() == 0


def _allowed(target, st, now):
    if target.min_age and now - max(st.st_mtime, st.st_ctime) < target.min_age:
        return False
    return not (target.own_only and hasattr(os, "geteuid") and st.st_uid != os.geteuid())


def walk(target, home, now=None):
    """("dir", yo'l, 0) va ("file", yo'l, hajm) beradi.

    Papka-havolalarga va boshqa diskka (mount) kirilmaydi. Havolaning o'zi "file" sifatida beriladi:
    uni o'chirish faqat havolani yo'qotadi, ortidagisiga tegmaydi."""
    now = time.time() if now is None else now
    root = target.path
    if not root or os.path.islink(root) or not os.path.isdir(root) or not is_safe_root(root, home):
        return
    root_device = os.lstat(root).st_dev
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        info = entry.stat(follow_symlinks=False)
                        if entry.is_symlink() or entry.is_file(follow_symlinks=False):
                            if (target.recursive or target.match(entry.name)) and _allowed(target, info, now):
                                yield "file", entry.path, info.st_size
                        elif entry.is_dir(follow_symlinks=False) and target.recursive and os.lstat(entry.path).st_dev == root_device:
                            stack.append(entry.path)
                            if _allowed(target, info, now):
                                yield "dir", entry.path, 0
                    except OSError:
                        continue
        except OSError:
            continue


def scan(category, home, now=None):
    return sum(size for t in category.targets for kind, _, size in walk(t, home, now) if kind == "file")


def clean(category, home, now=None):
    """(bo'shatilgan bayt, o'tkazib yuborilgan fayllar soni)."""
    freed = skipped = 0
    for target in category.targets:
        found = list(walk(target, home, now))
        for kind, path, size in found:
            if kind != "file":
                continue
            try:
                if not is_inside(path, target.path):
                    skipped += 1
                    continue
                os.unlink(path)
                freed += size
            except OSError:
                skipped += 1
        for kind, path, _ in reversed(found):  # ichkaridagi bo'sh papkalar avval
            if kind == "dir":
                try:
                    if not os.path.islink(path) and is_inside(path, target.path):
                        os.rmdir(path)  # bo'sh bo'lmasa o'chmaydi
                except OSError:
                    pass
    journal(f"Tozalash [{category.key}]: {freed} bayt bo'shatildi, {skipped} ta fayl o'tkazib yuborildi")
    return freed, skipped
