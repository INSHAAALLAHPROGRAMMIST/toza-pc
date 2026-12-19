"""Xavfsizlik tekshiruvlari: tozalanadigan papka va o'chiriladigan yo'l.

Qoida: faqat dastur ro'yxatidagi papkalarga tegiladi, havolalar (symlink) ortidagi va boshqa disk
(mount) dagi fayllarga kirilmaydi."""

import os


def _norm(path):
    return os.path.normcase(os.path.abspath(path)).rstrip("\\/") or os.sep


def protected_dirs(home):
    """O'zi hech qachon tozalanmaydigan papkalar (ichidagi aniq joylar tozalanishi mumkin)."""
    fixed = ("/", "/home", "/root", "/var", "/var/cache", "/var/lib", "/var/log", "/usr", "/etc", "/bin", "/sbin",
             "/lib", "/lib32", "/lib64", "/opt", "/boot", "/dev", "/proc", "/sys", "/run", "/mnt", "/media", "/srv")
    user = [home] + [os.path.join(home, p) for p in (".cache", ".config", ".local", ".local/share", ".local/state")]
    return {_norm(p) for p in (*fixed, *user)}


def is_safe_root(path, home):
    """Tozalanadigan papka disk ildizi yoki muhim tizim/foydalanuvchi papkasining o'zi emasligini tekshiradi
    (masalan, yo'l noto'g'ri sozlangan bo'lsa, butun uy papkasiga tegib ketmaslik uchun)."""
    if not path:
        return False
    normal = _norm(path)
    return normal != os.path.dirname(normal) and normal not in protected_dirs(home)


def is_inside(path, root):
    """path (havolalar ochilgandan keyin) root ichida turibdimi. Har o'chirish oldidan tekshiriladi."""
    root_real = os.path.normcase(os.path.realpath(root)).rstrip("\\/") + os.sep
    parent_real = os.path.normcase(os.path.realpath(os.path.dirname(path))).rstrip("\\/") + os.sep
    return parent_real.startswith(root_real)
