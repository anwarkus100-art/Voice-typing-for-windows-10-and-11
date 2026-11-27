@echo off
REM Builds dist\BanglaVoiceTyping.exe (a single file you can share; no Python needed to run it).
cd /d "%~dp0"
python -m pip install -r requirements-dev.txt
python -c "from bangla_voice.icon import save_ico; save_ico('icon.ico')"
python -m PyInstaller --noconfirm --onefile --windowed --name BanglaVoiceTyping --icon icon.ico --additional-hooks-dir hooks run.pyw
echo.
echo Built: dist\BanglaVoiceTyping.exe
pause
