# Third-party software in Baklipi.exe

The app bundles the following third-party software. Each component keeps its own licence. This file ships with
every build artifact and release. Audited 2026-11-27 (T1.08); updated 2026-12-10 for 1.2.0 (T1.10: GPL FLAC removed)
2026-12-22 for 1.5.0 (T1.27: Silero VAD) and 2026-12-24 for 1.6.0 (T1.37: own build of PyAudio and PortAudio).

| Component | Version (CI) | Licence | Use in the app | Note |
|---|---|---|---|---|
| Python runtime | 3.12 | PSF-2.0 | runs the app | permissive |
| Tcl/Tk (tkinter) | 8.6 | Tcl/Tk licence (BSD-style) | floating panel | permissive |
| SpeechRecognition | 3.18.0 | BSD-3-Clause | microphone, Google request | permissive |
| PyAudio | 0.2.14 | MIT, © Hubert Pham | microphone input | permissive; built from its source in CI (T1.37) |
| PortAudio | 19.7.0 | MIT, © Ross Bencina, Phil Burk | microphone input, inside PyAudio | permissive; built from its source with only MME switched on (`tools/build_pyaudio.py`) |
| pyperclip | 1.11 | BSD-3-Clause | clipboard | permissive |
| pystray | 0.19.5 | **LGPL-3.0** | tray icon and menu | unmodified, used as a library; licence: https://www.gnu.org/licenses/lgpl-3.0.html, source: https://github.com/moses-palmer/pystray |
| Pillow | 13.0.0 | MIT-CMU (HPND) | tray icon and smooth panel drawing | permissive |
| silero-vad-lite | 0.4.0 | MIT | runs the voice detector (T1.27) | permissive; https://github.com/daanzu/py-silero-vad-lite |
| Silero VAD model (`silero_vad.onnx`) | inside silero-vad-lite | MIT, © Silero Team | tells a human voice from noise, on the user's computer | permissive; its licence file is bundled in the exe |
| ONNX Runtime | inside silero-vad-lite | MIT, © Microsoft Corporation | runs the model | permissive |
| six, typing-extensions, audioop-lts, standard-aifc | — | MIT / PSF-2.0 | library dependencies | permissive |

Speech recognition itself runs on Google's servers (an online service, not bundled software). See README → প্রাইভেসি.

**Not included (since 1.2.0):** SpeechRecognition ships `flac-win32.exe` (FLAC encoder, **GPL-2.0**). The app no longer
uses it (audio is sent as raw PCM, `bangla_voice/google_speech.py`), and our PyInstaller hook keeps it out of the exe.
CI checks the built exe for it on every build. The microphone glyph comes from Windows' own icon font (Segoe Fluent
Icons / Segoe MDL2 Assets) already installed with Windows; the font is not bundled.

How to re-check: `pip install -r requirements.txt` then
`python -c "import importlib.metadata as m; [print(d.metadata['Name'], d.metadata.get('License-Expression') or d.metadata.get('License')) for d in m.distributions()]"`.
