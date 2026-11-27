@echo off
REM Builds dist\BanglaVoiceTyping.exe (a single file you can share; no Python needed to run it).
cd /d "%~dp0"
python -m pip install -r requirements-dev.txt
python -m PyInstaller --noconfirm --onefile --windowed --name BanglaVoiceTyping run.pyw
echo.
echo Built: dist\BanglaVoiceTyping.exe
pause
