@echo off
setlocal
set "ROOT=%~dp0"
set "WEB=%ROOT%web"

if not exist "%WEB%\index.html" (
  echo Folder web tidak ditemukan di "%WEB%".
  pause
  exit /b 1
)

where python >nul 2>nul
if errorlevel 1 goto psserver

start "Server Diorama Tiwah" /d "%WEB%" cmd /k python -m http.server 8000
timeout /t 2 /nobreak >nul
goto buka

:psserver
echo Python tidak ditemukan, memakai server PowerShell ^(serve.ps1^).
start "Server Diorama Tiwah (PowerShell)" cmd /k powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%serve.ps1"
timeout /t 3 /nobreak >nul

:buka
start "" "http://localhost:8000/"
