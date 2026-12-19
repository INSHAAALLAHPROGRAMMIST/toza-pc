"""TozaLinux sinovlari. Hammasi pytest bergan vaqtinchalik papkalarda ishlaydi: haqiqiy uy papkasi va /tmp'ga tegilmaydi."""

import os
import subprocess
import sys
import time

import pytest

from tozalinux import cleaner, cli
from tozalinux.categories import build
from tozalinux.cleaner import Category, Target, clean, scan, walk
from tozalinux.safety import is_inside, is_safe_root


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Jurnal va uy papkasi sinov papkasiga yo'naltiriladi."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    return home


@pytest.fixture
def home(isolated):
    return isolated


def write(path, size=100):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return path


def cats(home, tmp_path):
    return build(str(home), tmp=str(tmp_path / "tmp"))


def link_dir(link, target):
    """Papka-havola: Linux'da symlink, Windows'da (ruxsat yo'q bo'lsa) junction."""
    try:
        os.symlink(target, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        if sys.platform != "win32":
            raise
        done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        if done.returncode != 0:
            pytest.skip("havola yaratib bo'lmadi")


def victim(tmp_path):
    folder = tmp_path / "victim"
    write(folder / "v1.txt")
    write(folder / "deep" / "v2.txt")
    return folder


def names(folder):
    return sorted(os.path.relpath(os.path.join(d, f), folder) for d, _, fs in os.walk(folder) for f in fs)


# ---------- xavfsizlik ----------

def test_dangerous_roots_are_refused(home):
    for bad in ("/", str(home), str(home / ".cache"), str(home / ".local" / "share"), "/home", "/usr", "/etc", "/var", ""):
        assert not is_safe_root(bad, str(home)), bad
    assert is_safe_root(str(home / ".cache" / "pip"), str(home))
    assert is_safe_root("/tmp", str(home))


def test_is_inside(tmp_path):
    root = tmp_path / "root"
    write(root / "a.txt")
    write(root / "sub" / "b.txt")
    assert is_inside(str(root / "a.txt"), str(root))
    assert is_inside(str(root / "sub" / "b.txt"), str(root))
    assert not is_inside(str(tmp_path / "other.txt"), str(root))
    assert not is_inside(str(tmp_path / "root2" / "a.txt"), str(root))  # nomi o'xshash boshqa papka


def test_link_to_other_folder_is_not_entered(home, tmp_path):
    folder = victim(tmp_path)
    root = home / ".cache" / "pip"
    write(root / "a.whl")
    link_dir(root / "link", folder)
    cat = cats(home, tmp_path)["pip"]
    link_size = os.lstat(root / "link").st_size  # havolaning o'zi ham (o'zi, ortidagisi emas) hisoblanadi
    assert scan(cat, str(home)) == 100 + link_size  # a.whl va havola; qurbon papka kirmaydi
    clean(cat, str(home))
    assert names(folder) == ["deep\\v2.txt".replace("\\", os.sep), "v1.txt"]  # qurbon papka butun
    assert not (root / "a.whl").exists()


def test_last_line_of_defense_blocks_path_found_through_link(home, tmp_path, monkeypatch):
    """Skaner xato qilib havola ichidagi faylni ro'yxatga qo'shsa ham, o'chirishdan oldingi tekshiruv to'xtatadi."""
    folder = victim(tmp_path)
    root = home / ".cache" / "pip"
    root.mkdir(parents=True)
    link_dir(root / "link", folder)
    monkeypatch.setattr(cleaner, "walk", lambda target, home, now=None: iter([("file", str(root / "link" / "v1.txt"), 100)]))
    assert clean(cats(home, tmp_path)["pip"], str(home)) == (0, 1)
    assert (folder / "v1.txt").exists()


def test_other_device_is_not_entered(home, tmp_path, monkeypatch):
    """Boshqa diskka (mount) o'tgan ichki papkaga kirilmaydi."""
    root = home / ".cache" / "pip"
    write(root / "top.whl")
    write(root / "mounted" / "inner.whl")
    real_lstat = os.lstat

    class Fake:
        def __init__(self, info):
            self._info = info
            self.st_dev = info.st_dev + 1  # ildiz boshqa diskda deb ko'rinadi

        def __getattr__(self, name):
            return getattr(self._info, name)


    def lstat(path, *args, **kwargs):
        info = real_lstat(path, *args, **kwargs)
        return Fake(info) if str(path) == str(root) else info

    monkeypatch.setattr(cleaner.os, "lstat", lstat)
    clean(cats(home, tmp_path)["pip"], str(home))
    assert not (root / "top.whl").exists()
    assert (root / "mounted" / "inner.whl").exists()


# ---------- tozalash ----------

def test_clean_removes_files_and_empty_dirs_but_keeps_root(home, tmp_path):
    root = home / ".cache" / "pip"
    write(root / "a.whl", 300)
    write(root / "http" / "x" / "b.whl", 200)
    (root / "empty").mkdir()
    cat = cats(home, tmp_path)["pip"]
    assert scan(cat, str(home)) == 500
    assert clean(cat, str(home)) == (500, 0)
    assert root.is_dir() and list(root.iterdir()) == []


def test_only_listed_places_are_touched(home, tmp_path):
    keep = [write(home / "Documents" / "hujjat.txt"), write(home / ".config" / "app" / "parol.db"),
            write(home / ".cache" / "boshqa-dastur" / "model.bin"), write(home / ".local" / "share" / "x.dat")]
    write(home / ".cache" / "thumbnails" / "t.png")
    for key in ("thumbs", "pip", "trash"):
        clean(cats(home, tmp_path)[key], str(home))
    assert all(p.exists() for p in keep)


def test_trash_is_not_default_and_has_both_folders(home, tmp_path):
    trash = cats(home, tmp_path)["trash"]
    assert not trash.default
    write(home / ".local" / "share" / "Trash" / "files" / "a.txt")
    write(home / ".local" / "share" / "Trash" / "info" / "a.txt.trashinfo", 50)
    assert clean(trash, str(home)) == (150, 0)


def test_tmp_keeps_fresh_files(home, tmp_path):
    tmp = tmp_path / "tmp"
    old, fresh = write(tmp / "old.txt"), write(tmp / "fresh" / "new.txt")
    cat = cats(home, tmp_path)["tmp"]
    assert clean(cat, str(home), now=time.time()) == (0, 0)  # hammasi yangi
    assert old.exists() and fresh.exists()
    assert clean(cat, str(home), now=time.time() + 3 * 24 * 3600)[0] == 200  # 3 kundan keyin eski hisoblanadi
    assert not old.exists() and not fresh.exists() and tmp.is_dir()


def test_tmp_skips_other_users_files(home, tmp_path, monkeypatch):
    tmp = tmp_path / "tmp"
    mine = write(tmp / "mine.txt")
    cat = cats(home, tmp_path)["tmp"]
    later = time.time() + 3 * 24 * 3600
    uid = os.stat(mine).st_uid
    monkeypatch.setattr(os, "geteuid", lambda: uid + 1000, raising=False)  # fayl boshqa foydalanuvchiniki
    assert clean(cat, str(home), now=later) == (0, 0) and mine.exists()
    monkeypatch.setattr(os, "geteuid", lambda: uid, raising=False)
    assert clean(cat, str(home), now=later) == (100, 0) and not mine.exists()


def test_suffix_target_touches_only_matching_files(tmp_path, home):
    root = tmp_path / "apt"
    write(root / "a.deb", 10)
    write(root / "lock", 10)
    write(root / "partial" / "b.deb", 10)
    cat = Category("t", "t", "", False, True, [Target(str(root), suffix=".deb", recursive=False)])
    assert clean(cat, str(home)) == (10, 0)
    assert (root / "lock").exists() and (root / "partial" / "b.deb").exists()


def test_firefox_profiles_are_found(home, tmp_path):
    write(home / ".cache" / "mozilla" / "firefox" / "abc.default" / "cache2" / "entries" / "e1", 70)
    write(home / ".cache" / "mozilla" / "firefox" / "abc.default" / "prefs.js", 5)  # sozlama: tegilmaydi
    cat = cats(home, tmp_path)["firefox"]
    assert clean(cat, str(home)) == (70, 0)
    assert (home / ".cache" / "mozilla" / "firefox" / "abc.default" / "prefs.js").exists()


def test_admin_categories_are_marked(home, tmp_path):
    categories = cats(home, tmp_path)
    assert {k for k, c in categories.items() if c.admin} == {"apt", "coredump"}
    assert all(c.key == k for k, c in categories.items())


def test_journal_is_written(home, tmp_path):
    write(home / ".cache" / "pip" / "a.whl")
    clean(cats(home, tmp_path)["pip"], str(home))
    log = (tmp_path / "state" / "tozalinux" / "tozalinux.log").read_text(encoding="utf-8")
    assert "[pip]" in log and "100 bayt" in log


def test_walk_does_nothing_for_missing_or_unsafe_root(home):
    assert list(walk(Target(str(home / "yoq")), str(home))) == []
    assert list(walk(Target(str(home)), str(home))) == []


# ---------- buyruq qatori ----------

def run(args):
    lines = []
    code = cli.main(args, out=lines.append)
    return code, "\n".join(lines)


def test_cli_list_and_version(capsys):
    assert run(["--list"])[0] == 0
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0 and "TozaLinux" in capsys.readouterr().out


def test_cli_scan_does_not_delete(home):
    f = write(home / ".cache" / "pip" / "a.whl", 2048)
    code, text = run(["--scan", "pip"])
    assert code == 0 and "2.0 KB" in text and f.exists()


def test_cli_clean_asks_confirmation(home, monkeypatch):
    f = write(home / ".cache" / "pip" / "a.whl")
    monkeypatch.setattr("builtins.input", lambda prompt="": "yo'q")
    assert run(["--clean", "pip"])[0] == 1 and f.exists()
    monkeypatch.setattr("builtins.input", lambda prompt="": "ha")
    assert run(["--clean", "pip"])[0] == 0 and not f.exists()


def test_cli_clean_yes(home):
    f = write(home / ".cache" / "pip" / "a.whl")
    code, text = run(["--clean", "pip", "--yes"])
    assert code == 0 and not f.exists() and "bo'shatildi" in text


def test_cli_unknown_key_and_admin_skip(monkeypatch):
    with pytest.raises(SystemExit, match="Noma'lum tur"):
        run(["--scan", "yoq"])
    monkeypatch.setattr(cli, "is_admin", lambda: False)
    assert "root kerak" in run(["--scan", "apt"])[1]


# ---------- oyna ----------

def test_missing_tkinter_gives_short_hint(monkeypatch):
    monkeypatch.setitem(sys.modules, "tozalinux.gui", None)  # import ImportError beradi
    code, text = run([])
    assert code == 2 and "python3-tk" in text and "Traceback" not in text


def test_window_scans_and_cleans(home, tmp_path, monkeypatch):
    tk = pytest.importorskip("tkinter")
    from tozalinux import gui

    f = write(home / ".cache" / "pip" / "a.whl", 4096)
    try:
        app = gui.App(categories=cats(home, tmp_path), home=str(home))
    except tk.TclError:
        pytest.skip("ekran yo'q")

    def wait():
        end = time.time() + 20
        app.update()
        while app.busy and time.time() < end:
            app.update()
            time.sleep(0.02)
        app.update()

    try:
        for key, var in app.checks.items():
            var.set(key == "pip")
        app.start_scan()
        wait()
        assert app.size_labels["pip"].cget("text") == "4.0 KB"
        monkeypatch.setattr(gui.messagebox, "askyesno", lambda *a, **k: True)
        app.start_clean()
        wait()
        assert not f.exists() and "Bo'shatildi: 4.0 KB" in app.status.cget("text")
    finally:
        app.destroy()
