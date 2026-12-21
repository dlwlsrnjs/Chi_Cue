@echo off
setlocal
cd /d "%~dp0"
py -3.11 studio.py setup human || goto fail
py -3.11 studio.py test || goto fail
echo Ready. Use only the assigned scenario.
set "sid="
set /p "sid=Scenario (S01-S20): "
py -3.11 studio.py human "%sid%" || goto fail
pause
exit /b 0
:fail
echo Check Python 3.11, network, disk, permissions and scenario ID.
pause
exit /b 1
