@echo off
setlocal
cd /d "%~dp0"
python -X utf8 --version >nul 2>&1
if errorlevel 1 goto launcher
python -X utf8 demo.py
goto done
:launcher
py -3 -X utf8 demo.py
:done
if errorlevel 1 pause
