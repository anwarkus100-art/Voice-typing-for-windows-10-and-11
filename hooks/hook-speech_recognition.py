# Overrides PyInstaller's stock hook, which bundles 38 MB of English offline
# models (pocketsphinx-data) and the FLAC encoders. The app sends raw PCM to
# Google (bangla_voice/google_speech.py), so it needs no FLAC program; in
# particular the GPL-2.0 flac-win32.exe must not ship (T1.10, risk R15).
# Keep only version.txt, which speech_recognition reads at import.
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("speech_recognition", includes=["version.txt"])
