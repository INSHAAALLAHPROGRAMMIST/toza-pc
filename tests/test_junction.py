"""Junction (mklink /J) xavfsizligi: tozalagich havola ortidagi papkaga tegmasligi kerak.

Sinovlar faqat pytest bergan vaqtinchalik papkalarda ishlaydi (tmp_path). Haqiqiy %TEMP% yoki tizim
papkalari o'chirilmaydi: CATEGORIES ga faqat shu vaqtinchalik papka qo'yiladi.
"""

import os
import subprocess
import sys

import pytest

from tozapc import cleaner
from tozapc.cleaner import Target, is_inside, is_link_dir, iter_files

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="junction faqat Windows'da")


def make_junction(link, target):
    result = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, text=True)
    if result.returncode != 0:
        pytest.skip("mklink /J ishlamadi: " + result.stdout + result.stderr)


def write(path, data="x" * 100):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data)


@pytest.fixture
def scene(tmp_path):
    """root/ (tozalanadi) ichida junction; victim/ (tegilmasligi kerak) papkasiga olib boradi."""
    root, victim = tmp_path / "root", tmp_path / "victim"
    write(root / "a.txt")
    write(root / "sub" / "b.txt")
    (root / "empty_dir").mkdir()
    write(victim / "v1.txt")
    write(victim / "deep" / "v2.txt")
    make_junction(root / "link", victim)
    return root, victim


def probe(monkeypatch, path, **kwargs):
    monkeypatch.setitem(cleaner.CATEGORIES, "probe", {"targets": [Target(str(path), **kwargs)]})
    monkeypatch.setattr(cleaner, "journal", lambda message: None)


def victim_files(victim):
    return sorted(os.path.relpath(os.path.join(d, f), victim) for d, _, fs in os.walk(victim) for f in fs)


def test_premise_junction_is_not_a_symlink(scene):
    """Eski kod faqat is_symlink() ga qarardi, bu esa junction uchun False. Xatoning sababi shu."""
    root, _ = scene
    assert not os.path.islink(root / "link")
    assert is_link_dir(str(root / "link"))


def test_clean_leaves_junction_target_alone(scene, monkeypatch):
    root, victim = scene
    probe(monkeypatch, root)
    freed, skipped = cleaner.clean_category("probe")
    assert victim_files(victim) == ["deep\\v2.txt", "v1.txt"]  # qurbon papka butun
    assert not (root / "a.txt").exists() and not (root / "sub").exists()  # oddiy fayllar va bo'sh papkalar ketgan
    assert not (root / "empty_dir").exists()
    assert os.path.isdir(root / "link")  # havolaning o'zi ham, ortidagisi ham joyida
    assert (freed, skipped) == (200, 0)  # faqat root ichidagi 2 ta fayl hisoblangan


def test_scan_does_not_count_junction_target(scene):
    root, _ = scene
    assert sorted(os.path.basename(p) for p, _ in iter_files(Target(str(root)))) == ["a.txt", "b.txt"]


def test_junction_as_root_is_skipped(scene, monkeypatch):
    root, victim = scene
    assert list(iter_files(Target(str(root / "link")))) == []
    probe(monkeypatch, root / "link")
    assert cleaner.clean_category("probe") == (0, 0)
    assert victim_files(victim) == ["deep\\v2.txt", "v1.txt"]


def test_non_recursive_target_ignores_junction(scene, monkeypatch):
    root, victim = scene
    probe(monkeypatch, root, suffix=".txt", recursive=False)
    cleaner.clean_category("probe")
    assert not (root / "a.txt").exists()
    assert (root / "sub" / "b.txt").exists()
    assert victim_files(victim) == ["deep\\v2.txt", "v1.txt"]


def test_is_inside_catches_escape_through_junction(scene):
    root, victim = scene
    assert is_inside(str(root / "a.txt"), str(root))
    assert is_inside(str(root / "sub" / "b.txt"), str(root))
    assert not is_inside(str(root / "link" / "v1.txt"), str(root))
    assert not is_inside(str(victim / "v1.txt"), str(root))


def test_last_line_of_defense_blocks_file_found_through_junction(scene, monkeypatch):
    """Skaner xato qilib junction ichidagi faylni ro'yxatga qo'shsa ham, o'chirishdan oldingi tekshiruv to'xtatadi."""
    root, victim = scene
    probe(monkeypatch, root)
    leaked = str(root / "link" / "v1.txt")
    monkeypatch.setattr(cleaner, "_walk", lambda target: iter([("file", leaked, 100)]))
    assert cleaner.clean_category("probe") == (0, 1)
    assert victim_files(victim) == ["deep\\v2.txt", "v1.txt"]
