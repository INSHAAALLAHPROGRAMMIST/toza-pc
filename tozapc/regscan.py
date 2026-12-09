"""Reestrdagi eskirgan yozuvlarni topish va zaxira bilan o'chirish (faqat ishonchli turlar)."""

import os

from .programs import UNINSTALL_ROOTS
from .registry import (
    export_key,
    reg_delete_tree,
    reg_delete_value,
    reg_subkeys,
    reg_value,
    reg_values,
)
from .startup import RUN_LOCATIONS
from .system import journal, powershell
from .util import command_path, is_abs_missing


class RegIssue:
    def __init__(self, cat, hive_name, key, value, reason):
        self.cat, self.hive, self.key, self.value, self.reason = cat, hive_name, key, value, reason
        self.checked = True

    @property
    def location(self):
        loc = "%s\\%s" % (self.hive, self.key)
        return loc if self.value is None else "%s  ->  %s" % (loc, self.value)


APP_PATHS_ROOTS = [
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\App Paths"),
    ("HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
    ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths"),
]
MUICACHE = r"Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache"
COMPAT_STORE = r"Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Compatibility Assistant\Store"


def scan_registry(admin):
    """Faqat 5 ta ishonchli turdagi eskirgan yozuvni topadi; hech narsani o'zgartirmaydi."""
    issues = []

    # 1) O'chirilgan dasturlarning "Dasturlar va komponentlar" yozuvlari
    for h, path in UNINSTALL_ROOTS:
        for sub in reg_subkeys(h, path):
            kp = path + "\\" + sub
            vals = {n: v for n, v, _ in reg_values(h, kp)}
            if not isinstance(vals.get("DisplayName"), str) or vals.get("SystemComponent") == 1:
                continue
            if vals.get("WindowsInstaller") == 1:
                continue
            us = vals.get("UninstallString") or vals.get("QuietUninstallString")
            if not isinstance(us, str) or not us.strip() or "msiexec" in us.lower():
                continue
            if not is_abs_missing(command_path(us)):
                continue
            loc = vals.get("InstallLocation")
            if isinstance(loc, str) and loc.strip() and os.path.exists(loc.strip().strip('"')):
                continue
            issues.append(RegIssue("Yo'q dastur yozuvi", h, kp, None,
                                   "%s: o'chirish fayli topilmadi" % vals["DisplayName"]))

    # 2) Yo'q faylga ishora qiluvchi avtoyuklanish yozuvlari
    for h, path, _, _ in RUN_LOCATIONS:
        for name, data, _ in reg_values(h, path):
            if name and is_abs_missing(command_path(str(data))):
                issues.append(RegIssue("Yetim avtoyuklanish", h, path, name,
                                       "Fayl topilmadi: %s" % command_path(str(data))))

    # 3) Eskirgan App Paths
    for h, root in APP_PATHS_ROOTS:
        for sub in reg_subkeys(h, root):
            kp = root + "\\" + sub
            default = reg_value(h, kp, "")
            if isinstance(default, str) and default.strip() and is_abs_missing(default):
                issues.append(RegIssue("Eskirgan dastur yo'li", h, kp, None,
                                       "Fayl topilmadi: %s" % default.strip().strip('"')))

    # 4) MUICache: yo'q dasturlarning nomlar keshi
    for name, _, _ in reg_values("HKCU", MUICACHE):
        base = name
        for suf in (".FriendlyAppName", ".ApplicationCompany"):
            if base.endswith(suf):
                base = base[:-len(suf)]
        if is_abs_missing(base):
            issues.append(RegIssue("Eski nomlar keshi", "HKCU", MUICACHE, name, "Fayl topilmadi: %s" % base))

    # 5) Moslik yordamchisi keshi
    for name, _, _ in reg_values("HKCU", COMPAT_STORE):
        if is_abs_missing(name):
            issues.append(RegIssue("Moslik keshi", "HKCU", COMPAT_STORE, name, "Fayl topilmadi: %s" % name))

    for it in issues:
        it.checked = admin or it.hive == "HKCU"
    return issues


def create_restore_point():
    try:
        rc, _, _ = powershell("Checkpoint-Computer -Description 'TozaPC' "
                              "-RestorePointType 'MODIFY_SETTINGS' -ErrorAction Stop", 150)
        return rc == 0
    except Exception:
        return False


def fix_registry(issues, restore_point, log):
    """Belgilangan yozuvlarni o'chiradi. Har bir kalit oldin .reg fayliga zaxiralanadi; zaxira olinmasa, o'tkazib yuboriladi."""
    if restore_point:
        log("Tizimni tiklash nuqtasi tayyorlanmoqda...")
        if create_restore_point():
            log("Tiklash nuqtasi tayyorlandi.")
        else:
            log("Tiklash nuqtasini tayyorlab bo'lmadi (tiklash tizimi o'chiq yoki administrator emas). "
                "Baribir .reg zaxiralar olinadi.")
    groups = {}
    for it in issues:
        groups.setdefault((it.hive, it.key, it.value is None), []).append(it)
    ok = failed = 0
    for (h, key, is_key), its in groups.items():
        bk = export_key(h, key, its[0].cat)
        if not bk:
            failed += len(its)
            log("Zaxira olinmadi, o'tkazib yuborildi: %s\\%s" % (h, key))
            continue
        for it in its:
            try:
                if it.value is None:
                    reg_delete_tree(h, key)
                else:
                    reg_delete_value(h, key, it.value)
                ok += 1
                journal("Reestr: o'chirildi %s" % it.location)
            except OSError:
                failed += 1
    return ok, failed
