@echo off
title Catatan Dana Pinjam
chcp 65001 >nul
echo ========================================================
echo        MEMBUKA APLIKASI CATATAN DANA PINJAM
echo ========================================================
echo.

cd /d "%~dp0"

REM Prioritaskan Python dari Virtual Environment .venv
if exist ".venv\Scripts\python.exe" (
    echo [OK] Virtual Environment (.venv) ditemukan.
    echo Menjalankan aplikasi Streamlit...
    echo.
    echo Akses Laptop : http://localhost:8501
    echo Akses HP     : http://192.168.1.111:8501 (Wi-Fi sama)
    echo.
    echo Tekan Ctrl+C di jendela ini untuk menghentikan aplikasi.
    echo ========================================================
    echo.
    ".venv\Scripts\python.exe" -m streamlit run app.py
    pause
    exit /b
)

REM Fallback jika .venv belum dibuat
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [PERINGATAN] Python belum terdeteksi di sistem Anda.
    echo Silakan jalankan instalasi Python 3.10+ terlebih dahulu.
    pause
    exit /b
)

echo Menjalankan Streamlit menggunakan Python global...
streamlit run app.py
pause
