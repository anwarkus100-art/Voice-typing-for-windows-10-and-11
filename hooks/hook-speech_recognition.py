# Overrides PyInstaller's stock hook, which bundles 38 MB of English offline
# models (pocketsphinx-data) that this app never uses. Keep only what the
# Google recogniser needs: the FLAC encoder and version.txt (read at import).
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files(
    "speech_recognition",
    excludes=["pocketsphinx-data/**", "flac-linux*", "flac-mac"],
)
