"""Dastur bajargan o'zgarishlar jurnali: ~/.local/state/tozalinux/tozalinux.log"""

import os
import time
from pathlib import Path


def log_path():
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return Path(base) / "tozalinux" / "tozalinux.log"


def journal(message):
    """Jurnal yozilmasa ham asosiy ish to'xtamaydi."""
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as log:
            log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {message}\n")
    except OSError:
        pass
