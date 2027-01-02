@echo off
rem Starts Muse Studio with the first Python 3 that is found.
cd /d "%~dp0muse"
set "P="
for /d %%d in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%d\pythonw.exe" set "P=%%d\pythonw.exe"
if not defined P for %%x in (pythonw.exe) do set "P=%%~$PATH:x"
if not defined P (
  echo Python 3 was not found. See README.md, "Set it up".
  pause
  exit /b 1
)
"%P%" -c "import PIL, numpy, av" || (
  echo Python lacks add-ons. In this folder run:  python -m pip install -r requirements.txt
  pause
  exit /b 1
)
start "" "%P%" -B "..\launch_studio.py"
