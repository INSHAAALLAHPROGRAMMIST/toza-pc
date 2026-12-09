@echo off
rem TozaPC ni bitta EXE fayl qilib yig'adi: dist\TozaPC.exe
rem Talab: Windows va Python 3.9+ (python.org dan, "Add python.exe to PATH" belgilangan).
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python topilmadi. python.org dan o'rnating va "Add python.exe to PATH" ni belgilang.
    goto fail
)

echo [1/4] Sinovlar ishga tushirilmoqda...
python -m pip install --quiet --upgrade pytest pyinstaller
if errorlevel 1 goto fail
python -m pytest -q
if errorlevel 1 (
    echo Sinovlar o'tmadi, EXE yig'ilmaydi.
    goto fail
)

echo [2/4] EXE yig'ilmoqda (bir necha daqiqa ketishi mumkin)...
rem --noupx: siqilmagan EXE antivirus tomonidan kamroq shubha uyg'otadi.
rem --uac-admin: Windows Temp, xizmatlar va HKLM reestri uchun administrator huquqi so'raladi.
python -m PyInstaller --noconfirm --clean --onefile --noconsole --noupx --uac-admin ^
    --name TozaPC --version-file packaging\version_info.txt ^
    --paths . run_tozapc.pyw
if errorlevel 1 goto fail

echo [3/4] Nazorat yig'indisi (SHA-256) yozilmoqda...
powershell -NoProfile -Command "(Get-FileHash 'dist\TozaPC.exe' -Algorithm SHA256).Hash.ToLower() + '  TozaPC.exe' | Set-Content -Encoding ascii 'dist\TozaPC.exe.sha256'"
if errorlevel 1 goto fail

echo [4/4] Tayyor: dist\TozaPC.exe
echo.
pause
exit /b 0

:fail
echo.
echo Xatolik yuz berdi. Yuqoridagi xabarni o'qing.
pause
exit /b 1
