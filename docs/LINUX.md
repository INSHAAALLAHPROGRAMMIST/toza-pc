# TozaLinux: yo'riqnoma

TozaLinux Linux uchun reklamasiz tozalagich. Hech narsa o'rnatilmaydi: bitta `tozalinux.pyz` fayl, uni ishga tushirish kifoya. Internet kerak emas, hech qayerga ma'lumot yuborilmaydi.

![TozaLinux oynasi](ekran-linux.png)

## 1. Nima kerak

- Python 3.10 yoki yangisi (`python3 --version` bilan tekshiring). Ko'p tarqatmalarda u tayyor turadi.
- Faqat oynali rejim uchun Tk kutubxonasi. Buyruq qatori rejimida kerak emas.

Yangi o'rnatilgan Ubuntu yoki Debian'da (shu jumladan WSL'da) avval `sudo apt update` qiling, aks holda `python3-tk` topilmasligi mumkin.

| Tarqatma | Tk o'rnatish |
|---|---|
| Ubuntu, Debian, Mint | `sudo apt install python3-tk` |
| Fedora | `sudo dnf install python3-tkinter` |
| Arch, Manjaro | `sudo pacman -S tk` |
| openSUSE | `sudo zypper install python3-tk` |

## 2. Yuklab olish va tekshirish

[Releases](https://github.com/INSHAAALLAHPROGRAMMIST/toza-pc/releases) sahifasidan `v...-linux` tegli versiyadagi ikki faylni yuklang: `tozalinux.pyz` va `tozalinux.pyz.sha256`. Yuklangan fayl buzilmaganini tekshiring (natija `OK` bo'lishi kerak):

```bash
sha256sum -c tozalinux.pyz.sha256
```

Istasangiz, ishga tushiriladigan qilib qo'ying, shunda `python3` yozmasdan ishlaydi:

```bash
chmod +x tozalinux.pyz
./tozalinux.pyz --scan
```

## 3. Birinchi ishga tushirish: avval faqat ko'ring

Bu buyruq hech narsani o'chirmaydi, faqat har tur qancha joy olayotganini ko'rsatadi:

```bash
python3 tozalinux.pyz --scan
```

Natija taxminan shunday bo'ladi (raqamlar misol uchun):

```
O'tkazildi (root kerak, sudo bilan oching): APT yuklangan paketlari
O'tkazildi (root kerak, sudo bilan oching): Dastur nosozlik (core dump) fayllari
    1.3 GB  pip keshi
  210.4 MB  Google Chrome keshi
   ...
    1.6 GB  Jami
```

## 4. Tozalash

### Buyruq qatori

```bash
python3 tozalinux.pyz --clean
```

Dastur avval hajmlarni ko'rsatib, `O'chirilsinmi? (ha/yo'q)` deb so'raydi. Faqat `ha` desangiz o'chiradi. Turlarni o'zingiz tanlash uchun nomlarini yozing:

```bash
python3 tozalinux.pyz --clean pip thumbs chrome
```

Tasdiq so'ramasdan (skript yoki rejalashtirilgan vazifa uchun): oxiriga `--yes` qo'shing. Ehtiyot bo'ling: o'chirilgan fayl qaytmaydi.

### Oyna

```bash
python3 tozalinux.pyz
```

Turlarni belgilang, **Hajmini hisoblash** ni bosing, so'ng **Tozalash**. Dastur nimalar tozalanishini yana bir bor ko'rsatib, tasdiq so'raydi. Oyna ochilmasa, 7-bo'limga qarang.

## 5. Tozalash turlari

`python3 tozalinux.pyz --list` shu ro'yxatni ko'rsatadi.

| Nom | Nima tozalanadi | Standart |
|---|---|---|
| `tmp` | `/tmp`: faqat o'zingizning va kamida 1 kun oldingi fayllar | ha |
| `thumbs` | `~/.cache/thumbnails` (eskizlar) | ha |
| `mesa` | `~/.cache/mesa_shader_cache` (grafika keshi, keyin o'zi qayta tuziladi) | ha |
| `pip` | `~/.cache/pip` | ha |
| `chrome`, `chromium`, `brave`, `edge`, `firefox` | brauzer keshi (snap va flatpak versiyalari ham) | ha |
| `trash` | korzina (`~/.local/share/Trash`) | yo'q |
| `apt` | `/var/cache/apt/archives` dagi `.deb` fayllar | root kerak |
| `coredump` | `/var/lib/systemd/coredump` | root kerak |

**Tegilmaydigan narsalar:** hujjatlaringiz, `~/.config`, parollar, brauzer tarixi, `~/.cache` ichidagi ro'yxatda yo'q dasturlarning keshi. Brauzer keshini tozalash uchun brauzerni oldin yoping.

## 6. Root huquqi kerak bo'lgan turlar (`apt`, `coredump`)

Ularni oynasiz, `sudo` bilan va turini aniq yozib ishlating:

```bash
sudo python3 tozalinux.pyz --clean apt coredump
```

Tur nomini yozmasdan `sudo` ishlatmang: tarqatmaga qarab `sudo` ostida uy papkasi `/root` bo'lib qoladi va oddiy foydalanuvchi turlari sizning papkangizga emas, rootniki ustida ishlaydi. Oddiy foydalanuvchi turlarini `sudo`siz ishga tushiring.

## 7. Muammolar

**`Oyna ochilmadi` yoki `No module named tkinter`.** Tk o'rnatilmagan (1-bo'lim) yoki grafik muhit yo'q (masalan, SSH orqali kirgansiz). Yangi versiyalar bunda uzun xato o'rniga qisqa maslahat beradi. Buyruq qatori rejimi bunda ham ishlaydi.

**`Noma'lum tur`.** Tur nomini xato yozdingiz; to'g'risi `--list` da.

**Tur oxirida "N ta fayl o'tkazildi".** Ba'zi fayllarni o'chirib bo'lmadi (ruxsat yo'q yoki fayl band). Bu xato emas: dastur ularni o'tkazib yuboradi, qolganini tozalaydi.

**Tozalangandan keyin dastur sekin ochildi.** Shader va brauzer keshlari birinchi ochilishda qayta tuziladi. Bu bir martalik.

## 8. Jurnal va xavfsizlik

- Har tozalash `~/.local/state/tozalinux/tozalinux.log` fayliga yoziladi (qancha bo'shatilgani).
- Dastur faqat 5-bo'limdagi joylarga tegadi. Papka-havolalarga (symlink) va boshqa diskka kirmaydi, har faylni o'chirishdan oldin uning haqiqiy yo'lini tekshiradi.
- Dastur fayllarni korzinaga tashlamaydi, to'g'ridan-to'g'ri o'chiradi, qaytarib bo'lmaydi. Shubha bo'lsa, avval `--scan` qiling. Korzinaning o'zi (`trash`) standart holda tozalanmaydi.

## 9. Olib tashlash

Hech narsa o'rnatilmagani uchun `tozalinux.pyz` ni o'chirish kifoya. Jurnalni ham olib tashlash uchun: `rm -r ~/.local/state/tozalinux`.

## 10. Holat

Versiya 0.1.1 — dastlabki variant. Ubuntu'da avtomatik sinovlardan o'tgan (virtual ekranda oyna bilan), lekin haqiqiy ish stolida (GNOME, KDE) va root huquqidagi turlar qo'lda sinalmagan. Nima ishlamagani haqida repo'ning Issues sahifasiga yozing.
