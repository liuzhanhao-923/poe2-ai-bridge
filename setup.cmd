@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -X utf8 scripts\setup.py
) else (
  py -3.12 -X utf8 scripts\setup.py
)
if errorlevel 1 echo Setup failed. Check Python 3.12 and network access.
pause
