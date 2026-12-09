"""Avtoyuklanish: Run kalitlari, Startup papkalari, xizmatlar va rejalashtirilgan vazifalar."""

import json
import os
import shutil
import time

from .registry import (
    WR,
    export_key,
    hive,
    reg_delete_value,
    reg_subkeys,
    reg_value,
    reg_values,
    winreg,
)
from .system import (
    APPDATA,
    BACKUP_DIR,
    PROGRAMDATA,
    WINDIR,
    journal,
    powershell,
    ps_quote,
)
from .util import command_path, is_abs_missing

RUN_LOCATIONS = [
    ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Run", "HKCU Run",
     r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"),
    ("HKLM", r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKLM Run",
     r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"),
    ("HKLM", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "HKLM Run (32-bit)",
     r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run32"),
]
STARTUP_FOLDERS = [
    ("HKCU", os.path.join(APPDATA, r"Microsoft\Windows\Start Menu\Programs\Startup"),
     r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder", "Startup papka (foydalanuvchi)"),
    ("HKLM", os.path.join(PROGRAMDATA, r"Microsoft\Windows\Start Menu\Programs\StartUp"),
     r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder", "Startup papka (hamma)"),
]
SERVICES_ROOT = r"SYSTEM\CurrentControlSet\Services"

KIND_LABEL = {"reg": "Reestr (Run)", "folder": "Startup papka", "task": "Vazifa rejalashtiruvchi", "service": "Xizmat"}

SYSTEM_HINTS = ("microsoft", "windows", "onedrive", "securityhealth", "nvidia", "realtek", "intel",
                "synaptics", "bluetooth", "ctfmon")
JUNK_HINTS = ("cleanpro", "360", "wps", "yandex", "opera", "mailru", "mail.ru", "amigo", "updater",
              "update", "helper", "speedup", "optimizer", "driverbooster", "iobit", "toolbar", "bundle")


class StartupItem:
    """Avtoyuklanishdagi bitta yozuv. kind: reg | folder | task | service.
    flag: "" (oddiy), "bad" (yetim/shubhali), "junk" (ko'pincha keraksiz), "sys" (tizim, tegmaslik tavsiya)."""

    def __init__(self, kind, name, command, source, enabled=True, **ctx):
        self.kind = kind
        self.name = name
        self.command = command or ""
        self.source = source
        self.enabled = enabled
        self.ctx = ctx
        self.flag, self.note = classify_startup(self)


def classify_startup(it):
    """Yozuvga belgi (flag) va izoh beradi. Faqat maslahat: hech narsa o'zi o'chmaydi."""
    cmd = it.command or ""
    p = command_path(cmd)
    low = (it.name + " " + cmd).lower()
    if it.kind in ("reg", "folder", "service") and is_abs_missing(p):
        return "bad", "Fayl topilmadi (yetim yozuv)"
    pl = p.lower().replace("/", "\\")
    if "\\temp\\" in pl or "\\downloads\\" in pl:
        return "bad", "Vaqtinchalik/Yuklamalar papkasidan ishlaydi"
    if any(h in low for h in SYSTEM_HINTS):
        return "sys", "Tizim yoki drayver: tegmaslik tavsiya"
    if any(h in low for h in JUNK_HINTS):
        return "junk", "Yangilovchi/yordamchi: ko'pincha kerak emas"
    return "", ""


def approved_enabled(h, apath, name):
    v = reg_value(h, apath, name)
    if isinstance(v, (bytes, bytearray)) and len(v) > 0:
        return v[0] % 2 == 0
    return True


def set_approved(h, apath, name, enabled):
    """Task Manager ishlatadigan StartupApproved belgisini yozadi: yozuvning o'zi saqlanadi, faqat o'chib turadi."""
    if enabled:
        data = bytes([2, 0, 0, 0]) + bytes(8)
    else:
        ft = int((time.time() + 11644473600) * 10000000)
        data = bytes([3, 0, 0, 0]) + ft.to_bytes(8, "little")
    with winreg.CreateKeyEx(hive(h), apath, 0, WR) as k:
        winreg.SetValueEx(k, name, 0, winreg.REG_BINARY, data)


def collect_registry_startup():
    items = []
    for h, path, label, apath in RUN_LOCATIONS:
        for name, data, _ in reg_values(h, path):
            if not name:
                continue
            items.append(StartupItem("reg", name, str(data), label,
                                     approved_enabled(h, apath, name), hive=h, path=path, apath=apath))
    for h, folder, apath, label in STARTUP_FOLDERS:
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for fn in names:
            if fn.lower() == "desktop.ini":
                continue
            full = os.path.join(folder, fn)
            if os.path.isfile(full):
                items.append(StartupItem("folder", fn, full, label,
                                         approved_enabled(h, apath, fn), hive=h, apath=apath, file=full))
    return items


def collect_services():
    items = []
    for sub in reg_subkeys("HKLM", SERVICES_ROOT):
        kp = SERVICES_ROOT + "\\" + sub
        vals = {n: v for n, v, _ in reg_values("HKLM", kp)}
        typ, start, img = vals.get("Type"), vals.get("Start"), vals.get("ImagePath")
        if typ not in (0x10, 0x20, 0x110, 0x120) or start not in (2, 4) or not isinstance(img, str):
            continue
        low = os.path.expandvars(img).lower().replace("/", "\\")
        if (WINDIR.lower() in low or "\\microsoft\\" in low or "\\windows defender\\" in low
                or "\\windowsapps\\" in low or "svchost.exe" in low):
            continue
        disp = vals.get("DisplayName")
        if not isinstance(disp, str) or disp.startswith("@"):
            disp = sub
        items.append(StartupItem("service", disp, img, "Xizmat", start == 2, key=sub))
    return items


def collect_tasks():
    script = (
        "Get-ScheduledTask | Where-Object { $_.TaskPath -notlike '\\Microsoft\\*' } | "
        "ForEach-Object { [pscustomobject]@{ Name=$_.TaskName; Path=$_.TaskPath; State=[string]$_.State; "
        "Action=(($_.Actions | ForEach-Object { ($_.Execute + ' ' + $_.Arguments).Trim() }) -join ' | '); "
        "Trigger=(($_.Triggers | ForEach-Object { $_.CimClass.CimClassName -replace 'MSFT_Task','' "
        "-replace 'Trigger','' }) -join ',') } } | ConvertTo-Json -Compress"
    )
    try:
        rc, out, _ = powershell(script, 90)
        out = out.strip()
        if rc != 0 or not out:
            return []
        data = json.loads(out)
    except Exception:
        return []
    if isinstance(data, dict):
        data = [data]
    items = []
    for d in data:
        trig = d.get("Trigger") or "-"
        items.append(StartupItem("task", d.get("Name", "?"), d.get("Action") or "",
                                 "Vazifa [%s]" % trig, d.get("State") != "Disabled",
                                 tname=d.get("Name", ""), path=d.get("Path", "\\")))
    return items


def collect_startup_all():
    items = collect_registry_startup() + collect_services() + collect_tasks()
    return items


def set_startup_state(it, enable):
    if it.kind in ("reg", "folder"):
        key = it.name
        set_approved(it.ctx["hive"], it.ctx["apath"], key, enable)
    elif it.kind == "service":
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, SERVICES_ROOT + "\\" + it.ctx["key"], 0, WR) as k:
            winreg.SetValueEx(k, "Start", 0, winreg.REG_DWORD, 2 if enable else 4)
    elif it.kind == "task":
        verb = "Enable" if enable else "Disable"
        cmd = "%s-ScheduledTask -TaskName %s -TaskPath %s -ErrorAction Stop | Out-Null" % (
            verb, ps_quote(it.ctx["tname"]), ps_quote(it.ctx["path"]))
        rc, _, err = powershell(cmd, 60)
        if rc != 0:
            raise OSError(err.strip() or "Vazifani o'zgartirib bo'lmadi")
    it.enabled = enable
    journal("Avtoyuklanish [%s] %s: %s" % (it.kind, "yoqildi" if enable else "o'chirib qo'yildi", it.name))


def delete_startup_item(it):
    """Yozuvni butunlay o'chiradi (reestr va papka yozuvlari oldin zaxiralanadi). Xizmatlar o'chirilmaydi."""
    if it.kind == "reg":
        bk = export_key(it.ctx["hive"], it.ctx["path"], "run_" + it.name)
        if not bk:
            raise OSError("Zaxira nusxa olib bo'lmadi, o'chirish bekor qilindi")
        reg_delete_value(it.ctx["hive"], it.ctx["path"], it.name)
    elif it.kind == "folder":
        os.makedirs(os.path.join(BACKUP_DIR, "startup_files"), exist_ok=True)
        shutil.copy2(it.ctx["file"], os.path.join(BACKUP_DIR, "startup_files", it.name))
        os.remove(it.ctx["file"])
    elif it.kind == "task":
        cmd = "Unregister-ScheduledTask -TaskName %s -TaskPath %s -Confirm:$false -ErrorAction Stop" % (
            ps_quote(it.ctx["tname"]), ps_quote(it.ctx["path"]))
        rc, _, err = powershell(cmd, 60)
        if rc != 0:
            raise OSError(err.strip() or "Vazifani o'chirib bo'lmadi")
    else:
        raise OSError("Xizmatni o'chirmaymiz: faqat o'chirib qo'yish mumkin")
    journal("Avtoyuklanish [%s] butunlay o'chirildi: %s" % (it.kind, it.name))
