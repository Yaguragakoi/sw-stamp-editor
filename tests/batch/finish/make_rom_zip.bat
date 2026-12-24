@echo off
cd /d "%~dp0.."
if not exist "data\tiles" goto bad
echo Making izu_rom.zip (a few minutes) ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make_rom_zip.ps1" -Root "%CD%"
if errorlevel 1 goto fail
pause
exit /b 0
:bad
echo ERROR: put this file in mods\izu\_write
pause
exit /b 1
:fail
echo ERROR: the zip was not made.
pause
exit /b 1
