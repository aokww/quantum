@echo off
setlocal

rem ================= SETTINGS (edit these) =================
rem WINDOW=fullscreen : real full screen, no title bar (Windows Terminal, built into Windows 11)
rem WINDOW=maximized  : maximized window with a title bar
rem WINDOW=custom     : window of COLS x ROWS characters
rem WINDOW=current    : run in this window as it is
set WINDOW=fullscreen
set COLS=120
set ROWS=30
rem =========================================================
rem Optional: run  quantum.bat 140 40  to start a custom COLS x ROWS window for one launch

if "%~1"=="--inner" goto run
if not "%~2"=="" set COLS=%~1& set ROWS=%~2& set WINDOW=custom
if "%WINDOW%"=="current" goto run
if "%WINDOW%"=="fullscreen" goto fullscreen
if "%WINDOW%"=="maximized" start "Quantum" /max conhost.exe cmd /c ""%~f0" --inner"
if "%WINDOW%"=="custom" start "Quantum" conhost.exe cmd /c ""%~f0" --inner"
exit /b

:fullscreen
rem Windows Terminal can start in real full screen with the -F flag
where wt >nul 2>&1
if errorlevel 1 goto fullscreen_classic
start "" wt.exe -w new -F cmd /c "%~f0" --inner
exit /b

:fullscreen_classic
rem no Windows Terminal: classic console, main.py presses Alt+Enter to go full screen
set QUANTUM_FULLSCREEN=1
start "Quantum" /max conhost.exe cmd /c ""%~f0" --inner"
exit /b

:run
cd /d "%~dp0"
if "%WINDOW%"=="custom" mode con: cols=%COLS% lines=%ROWS% >nul 2>&1
chcp 65001 >nul
set PYTHONUTF8=1
title Quantum

rem find Python: your uv install first, then the py launcher, then python in PATH
set PY=
if exist "%USERPROFILE%\.local\bin\python3.15.exe" set PY="%USERPROFILE%\.local\bin\python3.15.exe"
if not defined PY where py >nul 2>&1 && set PY=py -3
if not defined PY where python >nul 2>&1 && set PY=python
if not defined PY goto nopython

%PY% main.py
if errorlevel 1 pause
exit /b

:nopython
echo Python was not found. Install it from https://www.python.org/downloads/
pause
exit /b 1