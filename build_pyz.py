"""TozaLinux'ni bitta fayl qilib yig'adi: dist/tozalinux.pyz

Ishga tushirish: python3 tozalinux.pyz (oyna uchun python3-tk kerak). Windows'da ham, Linux'da ham yig'iladi."""

import hashlib
import shutil
import tempfile
import zipapp
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = "import sys\n\nfrom tozalinux.cli import main\n\nsys.exit(main())\n"


def build():
    out = ROOT / "dist" / "tozalinux.pyz"
    out.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(ROOT / "tozalinux", Path(tmp) / "tozalinux", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (Path(tmp) / "__main__.py").write_text(ENTRY, encoding="utf-8")
        zipapp.create_archive(tmp, out, interpreter="/usr/bin/env python3")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (out.parent / "tozalinux.pyz.sha256").write_text(f"{digest}  tozalinux.pyz\n", encoding="ascii")
    return out


if __name__ == "__main__":
    print(build())
