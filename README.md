# TozaPC

**Reklamasiz, internetsiz Windows tozalagichi.** Vaqtinchalik fayllar va brauzer keshini tozalaydi, Windows bilan birga ishga tushadigan keraksiz dasturlarni topadi, eskirgan reestr yozuvlarini zaxira bilan olib tashlaydi va o'rnatilgan dasturlar ro'yxatini ko'rsatadi.

Sahifasi: [asqotar.uz/ilova/toza-pc](https://asqotar.uz/ilova/toza-pc/) · Linux varianti: [asqotar.uz/ilova/toza-linux](https://asqotar.uz/ilova/toza-linux/)

![TozaPC: Tozalash sahifasi](docs/ekran-tozalash.png)

## Nega bu dastur bor

Tozalagich dasturlarning ko'pi reklama ko'rsatadi, "kompyuteringiz xavf ostida" deb qo'rqitadi, qo'shimcha dastur o'rnatishga undaydi, to'liq imkoniyati esa pullik. Pullik versiyani sotib olish hammaga ham oson yoki arzon emas. TozaPC shu muammo uchun tuzilgan: bitta oyna, reklama yo'q, hisob ochish yo'q, to'lov yo'q.

Dastur **internetga ulanmaydi**, hech narsa yuklamaydi va o'rnatmaydi, kompyuteringizdan hech qaerga ma'lumot yubormaydi. Kodning hammasi shu repoda, o'qib chiqish mumkin.

## Imkoniyatlar

| Sahifa | Nima qiladi |
|---|---|
| **Bosh sahifa** | Disk holati, so'nggi 14 kunda o'rnatilgan dasturlar, avtoyuklanishdagi shubhali yozuvlar |
| **Tozalash** | `%TEMP%`, Windows Temp, Windows Update yuklamalari, eskizlar keshi, xatolik hisobotlari, Chrome/Edge/Yandex/Brave/Firefox keshi, korzina |
| **Avtoyuklanish** | Run kalitlari, Startup papkalari, rejalashtirilgan vazifalar va uchinchi tomon xizmatlari: o'chirib qo'yish, qayta yoqish yoki butunlay olib tashlash |
| **Reestr** | Faqat 5 ta ishonchli turdagi eskirgan yozuv (yo'q dasturlarning izlari). Har safar `.reg` zaxira olinadi, zaxiradan qayta tiklash mumkin |
| **Dasturlar** | O'rnatilgan dasturlar ro'yxati, sana va hajm bo'yicha saralash, qidirish, dasturning o'z o'chirgichini ishga tushirish |

## Xavfsizlik qoidalari

Tozalagich noto'g'ri ishlasa, kompyuterga zarar yetkazishi mumkin, shuning uchun dastur ehtiyotkor yozilgan:

- Hech narsa o'z-o'zidan o'chmaydi: har bir amal oldidan nima o'chishi ko'rsatilib, tasdiq so'raladi.
- Faqat ro'yxatdagi aniq joylarga tegiladi (`tozapc/cleaner.py`dagi `CATEGORIES`). Hujjatlar, parollar va brauzer tarixi tozalanmaydi.
- Tozalanadigan papka disk ildizi, foydalanuvchi papkasi yoki Windows papkasining o'zi bo'lsa, dastur uni rad etadi (masalan, `TEMP` noto'g'ri sozlangan bo'lsa).
- Havola papkalarga (junction, symlink va mount point) kirilmaydi va ular o'chirilmaydi, chunki havola ortida boshqa joydagi fayllar turishi mumkin. Tozalanadigan papkaning o'zi havola bo'lsa (masalan, `%TEMP%` junction bo'lsa), tozalash o'tkazib yuboriladi.
- Har bir faylni o'chirishdan oldin uning haqiqiy yo'li havolalar ochilgandan keyin ham tozalanayotgan papka ichida ekani tekshiriladi.
- Reestr kaliti o'chirilishidan oldin `.reg` fayliga saqlanadi; zaxira olinmasa, o'sha yozuv o'tkazib yuboriladi.
- Avtoyuklanishda odatda "o'chirib qo'yish" yetarli: Task Manager bilan bir xil usulda ishlaydi va istalgan payt qaytariladi. Xizmatlar butunlay o'chirilmaydi.
- Aniq bo'lmagan yozuvlarga tegilmaydi. Tizim va drayver yozuvlari "tegmaslik tavsiya" deb belgilanadi.
- Har bir o'zgarish `%APPDATA%\TozaPC\tozapc.log` jurnaliga yoziladi, zaxiralar `%APPDATA%\TozaPC\backups` papkasida turadi.

Muhim: reestrni tozalash kompyuterni tezlashtirmaydi, faqat chiqindi yozuvlarni olib tashlaydi. Reestr sahifasida tuzatishdan oldin Windows tiklash nuqtasini tayyorlash belgisi standart holda yoqilgan.

## Yuklab olish va ishga tushirish

**Tayyor dastur:** [Releases](../../releases) sahifasidan `TozaPC.exe` ni yuklab oling. Yonidagi `TozaPC.exe.sha256` fayli bilan yuklab olingan fayl butunligini tekshirish mumkin:

```powershell
(Get-FileHash .\TozaPC.exe -Algorithm SHA256).Hash.ToLower()
```

Dastur o'rnatishni talab qilmaydi. U administrator huquqini so'raydi, chunki Windows Temp, xizmatlar va umumiy reestr bo'limlariga faqat shunda tegish mumkin.

> **Ogohlantirish:** EXE raqamli imzosiz, shuning uchun Windows SmartScreen "noma'lum nashriyotchi" deb ogohlantirishi, ba'zi antiviruslar esa PyInstaller bilan yig'ilgan dasturga shubha bilan qarashi mumkin. Ishonmasangiz, quyidagi tartibda kodni o'qib, EXE ni o'zingiz yig'ing.

**Manbadan ishga tushirish** (Python 3.9+ kerak, qo'shimcha kutubxonalar yo'q):

```powershell
git clone https://github.com/INSHAAALLAHPROGRAMMIST/toza-pc.git
cd toza-pc
python -m tozapc
```

## EXE ni o'zingiz yig'ish

`build_exe.bat` ni ikki marta bosing. U sinovlarni ishga tushiradi, so'ng PyInstaller bilan `dist\TozaPC.exe` va uning `.sha256` faylini tayyorlaydi. Python o'rnatilgan va PATH ga qo'shilgan bo'lishi kerak.

## TozaLinux: Linux uchun

![TozaLinux oynasi](docs/ekran-linux.png)

Shu repoda Linux uchun alohida `tozalinux/` paketi bor. U Windows kodiga (`tozapc/`) bog'liq emas, chunki Windows'dagi reestr, avtoyuklanish va dasturlar bo'limlari Linux'da boshqacha. Hozircha faqat tozalash bor, o'sha xavfsizlik qoidalari bilan: faqat ro'yxatdagi joylarga tegiladi, havola (symlink) papkalarga va boshqa diskka kirilmaydi, har o'chirishdan oldin yo'l tekshiriladi.

| Tur | Joy | Izoh |
|---|---|---|
| Vaqtinchalik fayllar | `/tmp` | faqat o'zingizniki va kamida 1 kun oldingi |
| Eskizlar, shader, pip keshi | `~/.cache/...` | |
| Chrome, Chromium, Brave, Edge, Firefox keshi | `~/.cache/...`, snap va flatpak | faqat kesh |
| Korzina | `~/.local/share/Trash` | standart o'chiq |
| APT paketlari, core dump | `/var/cache/apt/archives`, `/var/lib/systemd/coredump` | root kerak |

```bash
python3 tozalinux.pyz --list          # turlar
python3 tozalinux.pyz --scan          # hajmini hisoblash, hech narsa o'chmaydi
python3 tozalinux.pyz --clean         # tasdiq so'rab tozalash
sudo python3 tozalinux.pyz --clean apt coredump --yes
python3 tozalinux.pyz                 # oyna (python3-tk kerak)
```

`tozalinux.pyz` ni Releases sahifasidan (`v...-linux` teglari) yuklang yoki o'zingiz yig'ing: `python build_pyz.py`. Jurnal: `~/.local/state/tozalinux/tozalinux.log`. Linux sinovlari GitHub Actions'da Ubuntu'da ishlaydi (`.github/workflows/linux.yml`).

Batafsil yo'riqnoma: [docs/LINUX.md](docs/LINUX.md). Holat: 0.1.1, dastlabki variant. Oyna haqiqiy ish stolida (GNOME, KDE) hali qo'lda sinalmagan.

## Kod tuzilishi

Mantiq oynadan mustaqil, oyna esa faqat mantiqni chaqiradi. Shuning uchun har qismni alohida o'qish va sinash mumkin.

```
tozapc/
  system.py      Windows bilan aloqa: yo'llar, administrator huquqi, PowerShell, jurnal
  util.py        Sof yordamchilar: hajm formati, buyruq qatoridan fayl yo'lini ajratish
  registry.py    Reestrni o'qish/o'chirish va .reg zaxira nusxalari
  cleaner.py     Tozalash turlari (CATEGORIES) va fayllarni o'chirish
  startup.py     Avtoyuklanish yozuvlarini yig'ish, belgilash, o'chirib qo'yish/olib tashlash
  programs.py    O'rnatilgan dasturlar ro'yxati
  regscan.py     Eskirgan reestr yozuvlarini topish va zaxira bilan tuzatish
  ui/            Tkinter oynasi: tema, animatsiya, vidjetlar, har sahifa alohida fayl
tozalinux/       Linux versiyasi (tozapc'ga bog'liq emas): safety, cleaner, categories, cli, gui
tests/           Oynasiz mantiq sinovlari (pytest); test_linux_*.py Linux uchun
packaging/       EXE ga yoziladigan versiya ma'lumoti
build_exe.bat    EXE yig'ish
build_pyz.py     Linux uchun tozalinux.pyz yig'ish
```

Sinovlar (`python -m pytest`) reestrga yoki fayllarga yozmaydi: ular faqat sof funksiyalar va vaqtinchalik papka bilan ishlaydi. O'chirish amallarining o'zi (haqiqiy tizimga tegadigani) avtomatik sinovga kiritilmagan; ular qo'lda va tasdiq bilan ishlatiladi. Dastur Windows 10 va Python 3.14 da sinalgan.

## Litsenziya

[Hippocratic License 3.0](LICENSE) (Copyleft va Military Activities modullari) va muallifning qo'shimcha shartlari. Bu **ochiq manba (open source) litsenziyasi emas**: kod bepul va ochiq ko'rish uchun, lekin ba'zi sohalarda ishlatilmaydi. O'zbekcha tushuntirish: [LICENSE-uz.md](LICENSE-uz.md); huquqiy kuchi inglizcha matnda.

Tayyor EXE ichida Python (PSF litsenziyasi) va Tcl/Tk bor.

---

## In English

**TozaPC** is an ad-free, offline Windows cleaner: it clears temp files and browser caches, finds unneeded startup items, removes stale registry entries with `.reg` backups, and lists installed programs. It never connects to the internet, asks for confirmation before every action, and logs every change to `%APPDATA%\TozaPC\tozapc.log`. Download `TozaPC.exe` from Releases, or run `python -m tozapc` (Python 3.9+, no extra packages). The UI is in Uzbek. Licensed under the Hippocratic License 3.0 plus additional terms (not an OSI open-source license).
