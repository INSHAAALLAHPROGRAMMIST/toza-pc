"""TozaPC - reklamasiz, internetsiz Windows tozalagichi.

Dastur nima qiladi:
  * Tozalash      - vaqtinchalik fayllar, brauzer keshi, eskizlar, dump fayllar, korzina (cleaner.py)
  * Avtoyuklanish - Windows bilan ishga tushadigan dasturlar, xizmatlar, vazifalarni
                    o'chirib qo'yish yoki olib tashlash (startup.py)
  * Reestr        - faqat ishonchli turdagi eskirgan yozuvlarni zaxira bilan tozalash (regscan.py)
  * Dasturlar     - o'rnatilgan dasturlar ro'yxati, sana bo'yicha saralash, o'chirish (programs.py)

Qoidalari: internetga ulanmaydi, hech narsa yuklamaydi va o'rnatmaydi, o'chirishdan oldin
tasdiq so'raydi, reestrga tegishdan oldin .reg zaxira oladi, qilgan ishini jurnalga yozadi.

Qatlamlar: mantiq (util, system, registry, cleaner, startup, programs, regscan) oynadan mustaqil;
oyna (ui/) faqat shu mantiqni chaqiradi.
"""

APP_NAME = "TozaPC"
VERSION = "2.2.0"
