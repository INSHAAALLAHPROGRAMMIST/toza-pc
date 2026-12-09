"""Vaqtinchalik fayllar va brauzer keshini tozalash."""

import ctypes
import os

from .system import APPDATA, LOCAL, PROGRAMDATA, WINDIR, env, journal


class Target:
    """Tozalanadigan papka. prefix/suffix berilsa, faqat mos nomli fayllar olinadi (masalan, thumbcache_*.db)."""

    def __init__(self, path, prefix=None, suffix=None, recursive=True):
        self.path = path
        self.prefix = prefix
        self.suffix = suffix
        self.recursive = recursive

    def match(self, filename):
        low = filename.lower()
        if self.prefix and not low.startswith(self.prefix):
            return False
        if self.suffix and not low.endswith(self.suffix):
            return False
        return True


def chromium_targets(user_data_dir):
    res = []
    if not user_data_dir or not os.path.isdir(user_data_dir):
        return res
    try:
        profiles = os.listdir(user_data_dir)
    except OSError:
        return res
    for prof in profiles:
        if prof == "Default" or prof.startswith("Profile "):
            for sub in ("Cache", "Code Cache", "GPUCache"):
                res.append(Target(os.path.join(user_data_dir, prof, sub)))
    return res


def firefox_targets():
    res = []
    base = os.path.join(LOCAL, "Mozilla", "Firefox", "Profiles")
    if os.path.isdir(base):
        try:
            for prof in os.listdir(base):
                res.append(Target(os.path.join(base, prof, "cache2")))
        except OSError:
            pass
    return res


def _cat(name, note, admin, default, targets):
    return {"name": name, "note": note, "admin": admin, "default": default, "targets": targets}


# Tozalash turlari. "admin" - administrator huquqi kerakmi, "default" - oyna ochilganda belgilanganmi.
# Faqat shu yerda sanalgan joylarga tegiladi: hujjatlar, parollar, brauzer tarixi tozalanmaydi.
CATEGORIES = {
    "user_temp": _cat("Foydalanuvchi vaqtinchalik fayllari", "%TEMP% papkasi", False, True,
                      [Target(env("TEMP") or os.path.join(LOCAL, "Temp"))]),
    "win_temp": _cat("Windows vaqtinchalik fayllari", r"C:\Windows\Temp", True, True,
                     [Target(os.path.join(WINDIR, "Temp"))]),
    "wu_cache": _cat("Windows Update yuklangan fayllari", "SoftwareDistribution\\Download", True, True,
                     [Target(os.path.join(WINDIR, "SoftwareDistribution", "Download"))]),
    "thumbs": _cat("Eskizlar keshi", "Explorer thumbcache", False, True,
                   [Target(os.path.join(LOCAL, "Microsoft", "Windows", "Explorer"),
                           prefix="thumbcache_", suffix=".db", recursive=False)]),
    "dumps": _cat("Xatolik hisobotlari va dump fayllar", "CrashDumps, Minidump, WER", False, True,
                  [Target(os.path.join(LOCAL, "CrashDumps")),
                   Target(os.path.join(WINDIR, "Minidump")),
                   Target(os.path.join(PROGRAMDATA, "Microsoft", "Windows", "WER", "ReportQueue")),
                   Target(os.path.join(PROGRAMDATA, "Microsoft", "Windows", "WER", "ReportArchive"))]),
    "recent": _cat("Oxirgi ochilgan fayllar ro'yxati", "Faqat yorliqlar (.lnk), fayllarning o'zi emas", False, False,
                   [Target(os.path.join(APPDATA, "Microsoft", "Windows", "Recent"),
                           suffix=".lnk", recursive=False)]),
    "chrome": _cat("Google Chrome keshi", "Faqat kesh; parol va tarixga tegilmaydi", False, True,
                   chromium_targets(os.path.join(LOCAL, "Google", "Chrome", "User Data"))),
    "edge": _cat("Microsoft Edge keshi", "Faqat kesh", False, True,
                 chromium_targets(os.path.join(LOCAL, "Microsoft", "Edge", "User Data"))),
    "yandex": _cat("Yandex Browser keshi", "Faqat kesh", False, True,
                   chromium_targets(os.path.join(LOCAL, "Yandex", "YandexBrowser", "User Data"))),
    "brave": _cat("Brave keshi", "Faqat kesh", False, True,
                  chromium_targets(os.path.join(LOCAL, "BraveSoftware", "Brave-Browser", "User Data"))),
    "firefox": _cat("Firefox keshi", "Faqat kesh", False, True, firefox_targets()),
    "recycle": _cat("Korzina", "Diqqat: fayllar butunlay o'chadi", False, False, []),
}
BROWSER_KEYS = ("chrome", "edge", "yandex", "brave", "firefox")


def is_safe_root(path):
    """Tozalanadigan papka disk ildizi yoki muhim tizim/foydalanuvchi papkasining o'zi bo'lmasligini
    tekshiradi (masalan, TEMP o'zgaruvchisi noto'g'ri sozlangan bo'lsa, butun diskka tegib ketmaslik uchun)."""
    if not path:
        return False
    p = os.path.normcase(os.path.abspath(path)).rstrip("\\")
    if not [x for x in os.path.splitdrive(p)[1].split("\\") if x]:
        return False  # disk ildizi
    protected = (os.path.expanduser("~"), WINDIR, PROGRAMDATA, LOCAL, APPDATA,
                 env("ProgramFiles"), env("ProgramFiles(x86)"), os.path.join(env("SystemDrive", "C:") + os.sep, "Users"))
    return p not in {os.path.normcase(os.path.abspath(x)).rstrip("\\") for x in protected if x}


def iter_files(target):
    """Fayllarni (yo'l, hajm) ko'rinishida beradi. scandir tezroq; symlinklarga kirmaydi."""
    root = target.path
    if not root or not os.path.isdir(root) or os.path.islink(root) or not is_safe_root(root):
        return
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for e in entries:
                    try:
                        if e.is_symlink():
                            continue
                        if e.is_dir(follow_symlinks=False):
                            if target.recursive:
                                stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            if target.recursive or target.match(e.name):
                                yield e.path, e.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue


class SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong),
                ("i64Size", ctypes.c_longlong),
                ("i64NumItems", ctypes.c_longlong)]


def recycle_size():
    try:
        info = SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(SHQUERYRBINFO)
        if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) == 0:
            return int(info.i64Size)
    except Exception:
        pass
    return 0


def empty_recycle():
    try:
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7)  # 1|2|4: sokin rejim
        return True
    except Exception:
        return False


def scan_category(key):
    if key == "recycle":
        return recycle_size()
    total = 0
    for t in CATEGORIES[key]["targets"]:
        for _, size in iter_files(t):
            total += size
    return total


def clean_category(key):
    if key == "recycle":
        before = recycle_size()
        empty_recycle()
        freed = max(before - recycle_size(), 0)
        journal("Tozalash [recycle]: %d bayt bo'shatildi" % freed)
        return freed, 0
    freed = skipped = 0
    for t in CATEGORIES[key]["targets"]:
        for path, size in list(iter_files(t)):
            try:
                os.remove(path)
                freed += size
            except OSError:
                skipped += 1
        if t.recursive and t.path and os.path.isdir(t.path):
            for dirpath, _, _ in os.walk(t.path, topdown=False, followlinks=False):
                if os.path.normcase(dirpath) == os.path.normcase(t.path):
                    continue
                try:
                    os.rmdir(dirpath)
                except OSError:
                    pass
    journal("Tozalash [%s]: %d bayt bo'shatildi, %d ta fayl o'tkazib yuborildi" % (key, freed, skipped))
    return freed, skipped
