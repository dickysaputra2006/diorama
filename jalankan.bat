@echo off
setlocal
set "ROOT=%~dp0"
set "WEB=%ROOT%web"

if /i "%~1"=="--server" goto server

if not exist "%WEB%\index.html" (
  echo Folder web tidak ditemukan di "%WEB%".
  pause
  exit /b 1
)

start "Server Diorama Tiwah" "%~f0" --server
powershell -NoProfile -Command "for ($i = 0; $i -lt 20; $i++) { try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://localhost:8000/' -TimeoutSec 1; if ($r.StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Milliseconds 250 }; exit 1"
if errorlevel 1 (
  echo Server belum bisa dibuka. Lihat pesan di jendela server.
  pause
  exit /b 1
)
start "" "http://localhost:8000/"
exit /b 0

:server
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%serve.ps1"
if not errorlevel 1 exit /b 0
where python >nul 2>nul
if errorlevel 1 (
  echo Python tidak ditemukan.
  pause
  exit /b 1
)
echo Server PowerShell gagal dimulai. Mencoba Python.
cd /d "%WEB%"
python -m http.server 8000
if errorlevel 1 pause
