"""O'rnatilgan dasturlar ro'yxati (reestrdagi "Uninstall" bo'limidan)."""

import datetime
import re

from .registry import reg_key_mtime, reg_subkeys, reg_values

UNINSTALL_ROOTS = [
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
]
RUNTIME_WORDS = ("redistributable", "visual c++", "runtime", ".net", "vcredist", "update health",
                 "tcl/tk", "python 3.")


def parse_install_date(v):
    if isinstance(v, str) and re.fullmatch(r"\d{8}", v.strip()):
        try:
            return datetime.datetime.strptime(v.strip(), "%Y%m%d")
        except ValueError:
            return None
    return None


def collect_programs():
    """O'rnatilgan dasturlar (yangilanishlar va tizim komponentlarisiz), takrorlanmasdan."""
    seen = set()
    out = []
    for h, path in UNINSTALL_ROOTS:
        for sub in reg_subkeys(h, path):
            kp = path + "\\" + sub
            vals = {n: v for n, v, _ in reg_values(h, kp)}
            name = vals.get("DisplayName")
            if not isinstance(name, str) or not name.strip():
                continue
            if vals.get("SystemComponent") == 1 or vals.get("ParentKeyName"):
                continue
            if vals.get("ReleaseType") in ("Update", "Hotfix", "Security Update", "Update Rollup", "Service Pack"):
                continue
            ver = vals.get("DisplayVersion") if isinstance(vals.get("DisplayVersion"), str) else ""
            sig = (name.strip().lower(), ver)
            if sig in seen:
                continue
            seen.add(sig)
            date = parse_install_date(vals.get("InstallDate"))
            approx = False
            if date is None:
                date = reg_key_mtime(h, kp)
                approx = date is not None
            size_kb = vals.get("EstimatedSize") if isinstance(vals.get("EstimatedSize"), int) else 0
            uninstall = vals.get("UninstallString")
            out.append({
                "name": name.strip(), "version": ver,
                "publisher": vals.get("Publisher") if isinstance(vals.get("Publisher"), str) else "",
                "date": date, "approx": approx, "size": size_kb * 1024,
                "uninstall": uninstall if isinstance(uninstall, str) else "",
                "location": vals.get("InstallLocation") if isinstance(vals.get("InstallLocation"), str) else "",
                "runtime": any(w in name.lower() for w in RUNTIME_WORDS),
            })
    return out
