"""Windows reestri bilan ishlash yordamchilari va .reg zaxira nusxalari."""

import datetime
import os
import re

from .system import BACKUP_DIR, run_hidden

try:
    import winreg
except ImportError:  # Windows bo'lmagan tizimda
    winreg = None


if winreg:
    RD = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    WR = winreg.KEY_SET_VALUE | winreg.KEY_CREATE_SUB_KEY | winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    WALL = winreg.KEY_ALL_ACCESS | winreg.KEY_WOW64_64KEY
else:
    RD = WR = WALL = 0


def hive(name):
    return winreg.HKEY_CURRENT_USER if name == "HKCU" else winreg.HKEY_LOCAL_MACHINE


def reg_values(h, path):
    out = []
    try:
        with winreg.OpenKey(hive(h), path, 0, RD) as k:
            i = 0
            while True:
                try:
                    out.append(winreg.EnumValue(k, i))
                    i += 1
                except OSError:
                    break
    except OSError:
        pass
    return out


def reg_subkeys(h, path):
    out = []
    try:
        with winreg.OpenKey(hive(h), path, 0, RD) as k:
            i = 0
            while True:
                try:
                    out.append(winreg.EnumKey(k, i))
                    i += 1
                except OSError:
                    break
    except OSError:
        pass
    return out


def reg_value(h, path, name):
    try:
        with winreg.OpenKey(hive(h), path, 0, RD) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def reg_key_mtime(h, path):
    try:
        with winreg.OpenKey(hive(h), path, 0, RD) as k:
            ticks = winreg.QueryInfoKey(k)[2]
        return datetime.datetime(1601, 1, 1) + datetime.timedelta(microseconds=ticks // 10)
    except Exception:
        return None


def reg_delete_value(h, path, name):
    with winreg.OpenKey(hive(h), path, 0, WR) as k:
        winreg.DeleteValue(k, name)


def reg_delete_tree(h, path):
    for sub in reg_subkeys(h, path):
        reg_delete_tree(h, path + "\\" + sub)
    parent, _, leaf = path.rpartition("\\")
    with winreg.OpenKey(hive(h), parent, 0, WALL) as pk:
        winreg.DeleteKeyEx(pk, leaf, winreg.KEY_WOW64_64KEY)


_backup_counter = [0]


def export_key(h, path, label):
    """Reestr kalitini .reg fayliga saqlaydi. Muvaffaqiyatli bo'lsa fayl yo'lini qaytaradi."""
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        _backup_counter[0] += 1
        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", label)[:40]
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        fn = os.path.join(BACKUP_DIR, "%s_%03d_%s.reg" % (stamp, _backup_counter[0], safe))
        cp = run_hidden(["reg", "export", "%s\\%s" % (h, path), fn, "/y"], 60)
        if cp.returncode == 0 and os.path.exists(fn):
            return fn
    except Exception:
        pass
    return None


def list_backups():
    try:
        files = [os.path.join(BACKUP_DIR, f) for f in os.listdir(BACKUP_DIR) if f.lower().endswith(".reg")]
        files.sort(reverse=True)
        return files
    except OSError:
        return []
