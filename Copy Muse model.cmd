@echo off
rem Takes the model Muse works with to a drive, or sets it up on this computer from a drive.
set "P="
for /d %%d in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%d\python.exe" set "P=%%d\python.exe"
if not defined P for %%x in (python.exe) do set "P=%%~$PATH:x"
if not defined P (
  echo Python 3 was not found. See README.md, "Set it up".
  pause
  exit /b 1
)
"%P%" "%~dp0muse\model_copy.py"
pause
