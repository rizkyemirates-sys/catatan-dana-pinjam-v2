# Skrip Peluncur Otomatis Catatan Dana Pinjam untuk PowerShell
$Host.UI.RawUI.WindowTitle = "Catatan Dana Pinjam"
Set-Location -Path $PSScriptRoot

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "       MEMBUKA APLIKASI CATATAN DANA PINJAM" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host ""

if (Test-Path ".venv\Scripts\python.exe") {
    Write-Host "[OK] Virtual Environment (.venv) ditemukan." -ForegroundColor Green
    Write-Host "Menjalankan aplikasi Streamlit..." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "💻 Akses Laptop : http://localhost:8501" -ForegroundColor White
    Write-Host "📱 Akses HP     : http://192.168.1.111:8501 (Wi-Fi sama)" -ForegroundColor White
    Write-Host ""
    Write-Host "Tekan Ctrl+C untuk menghentikan aplikasi." -ForegroundColor Gray
    Write-Host "========================================================" -ForegroundColor Cyan
    Write-Host ""
    & ".\.venv\Scripts\python.exe" -m streamlit run app.py
    exit
}

Write-Host "Menjalankan antarmuka Streamlit menggunakan Python sistem..." -ForegroundColor Yellow
streamlit run app.py
