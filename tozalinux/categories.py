"""Tozalash turlari. Faqat shu yerda sanalgan joylarga tegiladi: hujjatlar, parollar, brauzer tarixi tegilmaydi."""

import glob
import os

from .cleaner import Category, Target

DAY = 24 * 3600


def build(home=None, tmp="/tmp"):
    home = home or os.path.expanduser("~")
    cache = os.path.join(home, ".cache")
    trash = os.path.join(home, ".local", "share", "Trash")

    def cat(key, name, note, targets, admin=False, default=True):
        return Category(key, name, note, admin, default, targets)

    def firefox():
        patterns = (
            os.path.join(cache, "mozilla", "firefox", "*", "cache2"),
            os.path.join(home, "snap", "firefox", "common", ".cache", "mozilla", "firefox", "*", "cache2"),
            os.path.join(home, ".var", "app", "org.mozilla.firefox", "cache", "mozilla", "firefox", "*", "cache2"),
        )
        return [Target(p) for pattern in patterns for p in sorted(glob.glob(pattern))]

    return {c.key: c for c in (
        cat("tmp", "Vaqtinchalik fayllar (/tmp)", "Faqat o'zingizniki va kamida 1 kun oldingi fayllar",
            [Target(tmp, min_age=DAY, own_only=True)]),
        cat("thumbs", "Eskizlar keshi", "~/.cache/thumbnails", [Target(os.path.join(cache, "thumbnails"))]),
        cat("mesa", "Grafika (shader) keshi", "~/.cache/mesa_shader_cache; keyingi ishga tushirishda qayta tuziladi",
            [Target(os.path.join(cache, "mesa_shader_cache"))]),
        cat("pip", "pip keshi", "~/.cache/pip", [Target(os.path.join(cache, "pip"))]),
        cat("chrome", "Google Chrome keshi", "Faqat kesh; parol va tarixga tegilmaydi",
            [Target(os.path.join(cache, "google-chrome")),
             Target(os.path.join(home, ".var", "app", "com.google.Chrome", "cache", "google-chrome"))]),
        cat("chromium", "Chromium keshi", "Faqat kesh",
            [Target(os.path.join(cache, "chromium")),
             Target(os.path.join(home, "snap", "chromium", "common", ".cache", "chromium"))]),
        cat("brave", "Brave keshi", "Faqat kesh", [Target(os.path.join(cache, "BraveSoftware"))]),
        cat("edge", "Microsoft Edge keshi", "Faqat kesh", [Target(os.path.join(cache, "microsoft-edge"))]),
        cat("firefox", "Firefox keshi", "Faqat kesh (cache2)", firefox()),
        cat("trash", "Korzina", "Diqqat: fayllar butunlay o'chadi",
            [Target(os.path.join(trash, "files")), Target(os.path.join(trash, "info"))], default=False),
        cat("apt", "APT yuklangan paketlari", "/var/cache/apt/archives/*.deb (root kerak)",
            [Target("/var/cache/apt/archives", suffix=".deb", recursive=False)], admin=True),
        cat("coredump", "Dastur nosozlik (core dump) fayllari", "/var/lib/systemd/coredump (root kerak)",
            [Target("/var/lib/systemd/coredump")], admin=True),
    )}
