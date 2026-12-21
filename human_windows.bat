@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.11 -m venv .venv || goto fail
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
.venv\Scripts\python.exe -m playwright install chromium || goto fail
set /p "sid=Scenario (S01-S20): "
.venv\Scripts\python.exe record.py human "%sid%" || goto fail
pause
exit /b 0
:fail
echo Check Python 3.11, network and scenario ID.
pause
exit /b 1
