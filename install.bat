@echo off
REM Installs the Python packages this app needs. Requires Python 3.9+ from python.org
cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo.
echo Done. Double-click start.bat to run Baklipi (Bangla voice typing).
pause
