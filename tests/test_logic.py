"""Oynasiz mantiq sinovlari. Ishga tushirish:  python -m pytest

Bu sinovlar reestrga yoki fayllarga hech narsa yozmaydi/o'chirmaydi: faqat sof funksiyalar va
vaqtinchalik papkadagi fayllar bilan ishlaydi."""

import os

import pytest

from tozapc.cleaner import Target, is_safe_root, iter_files
from tozapc.startup import StartupItem, classify_startup
from tozapc.util import command_path, fmt_size, is_abs_missing, parse_size_text

# --- fmt_size / parse_size_text -------------------------------------------------------------

@pytest.mark.parametrize("n, text", [(0, "0 B"), (1023, "1023 B"), (1024, "1.0 KB"),
                                     (1536, "1.5 KB"), (1024 ** 2, "1.0 MB"), (5 * 1024 ** 3, "5.0 GB")])
def test_fmt_size(n, text):
    assert fmt_size(n) == text


def test_parse_size_roundtrip():
    assert parse_size_text("1.5 KB") == 1536
    assert parse_size_text("2,0 MB") == 2 * 1024 ** 2
    assert parse_size_text("admin kerak") is None
    assert parse_size_text("") is None
    assert parse_size_text(None) is None


# --- command_path ---------------------------------------------------------------------------

@pytest.mark.parametrize("cmd, expected", [
    (r'"C:\Program Files\App\app.exe" --silent', r"C:\Program Files\App\app.exe"),
    (r"C:\Tools\run.exe /min", r"C:\Tools\run.exe"),
    (r"C:\Program Files\App\app.exe -x", r"C:\Program Files\App\app.exe"),
    (r"C:\a\b.bat", r"C:\a\b.bat"),
    ("", ""),
    (None, ""),
])
def test_command_path(cmd, expected):
    assert command_path(cmd) == expected


def test_is_abs_missing(tmp_path):
    f = tmp_path / "bor.exe"
    f.write_text("x")
    assert not is_abs_missing(str(f))
    assert is_abs_missing(str(tmp_path / "yoq.exe"))
    # nisbiy yo'l va bo'sh qiymat: noaniq, shuning uchun "yo'q" deb hisoblanmaydi
    assert not is_abs_missing("notepad.exe")
    assert not is_abs_missing("")
    # mavjud bo'lmagan disk (uzilgan flesh bo'lishi mumkin): ehtiyotkorlik bilan False
    free = next((c for c in "ZYXWVUTSR" if not os.path.exists(c + ":\\")), None)
    if free:
        assert not is_abs_missing(free + ":\\papka\\fayl.exe")


# --- avtoyuklanish belgilari ----------------------------------------------------------------

def _item(name, cmd, kind="reg"):
    return StartupItem(kind, name, cmd, "test")


def test_classify_orphan_is_bad(tmp_path):
    it = _item("Yetim", str(tmp_path / "yoq.exe"))
    assert it.flag == "bad"


def test_classify_temp_and_downloads_are_bad(tmp_path):
    f = tmp_path / "Temp" / "x.exe"
    f.parent.mkdir()
    f.write_text("x")
    assert classify_startup(_item("X", str(f)))[0] == "bad"


def test_classify_system_and_junk(monkeypatch):
    # Fayl "mavjud" deb hisoblansin, shunda yetim yozuv (bad) belgisi aralashmaydi.
    monkeypatch.setattr("tozapc.startup.is_abs_missing", lambda p: False)
    path = r"D:\Apps\ok.exe"
    assert _item("OneDrive", path).flag == "sys"
    assert _item("SomeUpdater", path).flag == "junk"
    assert _item("Mening dasturim", path).flag == ""


# --- tozalash xavfsizligi -------------------------------------------------------------------

def test_is_safe_root_blocks_dangerous_paths():
    assert not is_safe_root("")
    assert not is_safe_root(None)
    assert not is_safe_root(os.path.abspath(os.sep))  # disk ildizi
    assert not is_safe_root(os.path.expanduser("~"))  # foydalanuvchi papkasi
    assert not is_safe_root(os.environ.get("SystemRoot", r"C:\Windows"))


def test_is_safe_root_allows_temp(tmp_path):
    assert is_safe_root(str(tmp_path))


def test_iter_files_refuses_unsafe_root():
    assert list(iter_files(Target(os.path.abspath(os.sep)))) == []


def test_iter_files_recursive_and_filtered(tmp_path):
    (tmp_path / "a.txt").write_text("12345")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.db").write_text("12")
    found = {os.path.basename(p): size for p, size in iter_files(Target(str(tmp_path)))}
    assert found == {"a.txt": 5, "b.db": 2}

    flat = Target(str(tmp_path), suffix=".db", recursive=False)
    assert list(iter_files(flat)) == []  # .db faqat ichki papkada, rekursiya o'chiq

    only_db = Target(str(tmp_path / "sub"), suffix=".db", recursive=False)
    assert [os.path.basename(p) for p, _ in iter_files(only_db)] == ["b.db"]
