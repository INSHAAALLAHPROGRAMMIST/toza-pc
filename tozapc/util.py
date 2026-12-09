"""Sof yordamchilar: hajm formati, buyruq qatoridan fayl yo'lini ajratish. Windowsga bog'liq emas."""

import os
import re


def fmt_size(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return ("%.0f B" % n) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024


def parse_size_text(text):
    m = re.match(r"^\s*([\d.,]+)\s*(B|KB|MB|GB|TB)\s*$", text or "")
    if not m:
        return None
    mult = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4}[m.group(2)]
    try:
        return float(m.group(1).replace(",", ".")) * mult
    except ValueError:
        return None


def command_path(cmd):
    """Buyruq qatoridan ishga tushiriladigan fayl yo'lini ajratib oladi."""
    if not cmd:
        return ""
    cmd = os.path.expandvars(str(cmd).strip())
    if cmd.startswith('"'):
        end = cmd.find('"', 1)
        return cmd[1:end] if end > 0 else cmd[1:]
    m = re.match(r"^(.*?\.(?:exe|bat|cmd|com|lnk|msi|vbs|js|ps1))(?:\s|$)", cmd, re.I)
    if m:
        return m.group(1)
    return cmd.split(" ")[0]


def is_abs_missing(path):
    """Mutlaq yo'l ko'rsatilgan va fayl yo'q bo'lsa True. Ehtiyotkor: noaniq holatda False."""
    p = (path or "").strip().strip('"')
    if len(p) > 2 and p[1] == ":" and p[2] in "\\/":
        if not os.path.exists(p[:3]):  # uzilgan flesh/disk bo'lishi mumkin
            return False
        return not os.path.exists(p)
    return False
