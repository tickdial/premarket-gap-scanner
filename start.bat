@echo off
rem Double-click this file to install what the scanner needs and start it.
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (set PY=py) else (set PY=python)
echo Checking the Python libraries (only slow the first time)...
%PY% -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo.
  echo Could not install the libraries. Is Python installed with "Add python.exe to PATH" ticked?
  pause
  exit /b 1
)
%PY% scan.py --loop 3 %*
echo.
pause
