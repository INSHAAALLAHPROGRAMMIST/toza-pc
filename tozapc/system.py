"""Windows bilan aloqa: muhit yo'llari, administrator huquqi, yashirin buyruqlar, jurnal."""

import ctypes
import datetime
import os
import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000


def env(name, default=""):
    return os.environ.get(name, default)


LOCAL = env("LOCALAPPDATA")
APPDATA = env("APPDATA")
WINDIR = env("SystemRoot", r"C:\Windows")
PROGRAMDATA = env("ProgramData", r"C:\ProgramData")

# Dastur o'z fayllarini (zaxira nusxalar, jurnal) shu yerda saqlaydi.
DATA_DIR = os.path.join(APPDATA or os.path.expanduser("~"), "TozaPC")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
JOURNAL_FILE = os.path.join(DATA_DIR, "tozapc.log")


def journal(message):
    """Dastur bajargan o'zgarishlarni jurnalga yozadi, shunda keyin nima o'chgani ma'lum bo'ladi.
    Jurnal yozilmasa ham asosiy ish to'xtamaydi."""
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(JOURNAL_FILE, "a", encoding="utf-8") as f:
            f.write("%s  %s\n" % (stamp, message))
    except OSError:
        pass


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    """Dasturni administrator huquqi bilan qayta ishga tushiradi (UAC so'rovi chiqadi).
    Tayyor .exe bo'lsa o'zini, aks holda `python -m tozapc` ni ochadi."""
    try:
        if getattr(sys, "frozen", False):
            exe, params, cwd = sys.executable, None, os.path.dirname(sys.executable)
        else:
            exe = sys.executable
            pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")  # konsolsiz variant
            if os.path.exists(pyw):
                exe = pyw
            params = "-m tozapc"
            cwd = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        res = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, cwd, 1)
        return res > 32
    except Exception:
        return False


def run_hidden(args, timeout=60):
    """Buyruqni qora oynasiz ishga tushiradi va natijasini (bytes) qaytaradi."""
    return subprocess.run(args, capture_output=True, timeout=timeout,
                          creationflags=CREATE_NO_WINDOW)


def powershell(script, timeout=90):
    """PowerShell skriptini ishga tushiradi. (qaytish kodi, stdout, stderr) matn ko'rinishida."""
    full = ("[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
            "$ProgressPreference='SilentlyContinue'; " + script)
    cp = run_hidden(["powershell", "-NoProfile", "-NonInteractive", "-Command", full], timeout)
    return (cp.returncode,
            cp.stdout.decode("utf-8", "replace"),
            cp.stderr.decode("utf-8", "replace"))


def ps_quote(s):
    """Matnni PowerShell uchun bitta tirnoqli qatorga aylantiradi."""
    return "'" + str(s).replace("'", "''") + "'"


def open_in_explorer(path):
    try:
        target = path if os.path.isdir(path) else os.path.dirname(path)
        if target and os.path.exists(target):
            os.startfile(target)
            return True
    except Exception:
        pass
    return False
