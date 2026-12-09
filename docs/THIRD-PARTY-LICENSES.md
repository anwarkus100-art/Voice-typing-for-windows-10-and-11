# Third-party software in BanglaVoiceTyping.exe

The app bundles the following third-party software. Each component keeps its own licence. This file ships with
every build artifact and release. Audited 2026-11-27 (T1.08).

| Component | Version (CI) | Licence | Use in the app | Note |
|---|---|---|---|---|
| Python runtime | 3.12 | PSF-2.0 | runs the app | permissive |
| Tcl/Tk (tkinter) | 8.6 | Tcl/Tk licence (BSD-style) | floating panel | permissive |
| SpeechRecognition | 3.17.0 | BSD-3-Clause | microphone, Google request | permissive |
| **`flac-win32.exe`** (inside SpeechRecognition) | 1.3.x | **GPL-2.0** | compresses audio before sending | ⚠️ separate program run as a subprocess (aggregation). Owner rule: "no GPL/AGPL". Replacement planned (PLAN.md 🐞 গ-১১, T1.10). Source: https://xiph.org/flac/ |
| PyAudio (+ PortAudio) | 0.2.14 | MIT | microphone input | permissive |
| pyperclip | 1.11 | BSD-3-Clause | clipboard | permissive |
| pystray | 0.19.5 | **LGPL-3.0** | tray icon and menu | unmodified, used as a library; licence: https://www.gnu.org/licenses/lgpl-3.0.html, source: https://github.com/moses-palmer/pystray |
| Pillow | 13.0 | MIT-CMU (HPND) | tray icon drawing | permissive |
| six, typing-extensions, audioop-lts, standard-aifc | — | MIT / PSF-2.0 | library dependencies | permissive |

Speech recognition itself runs on Google's servers (an online service, not bundled software). See README → প্রাইভেসি.

How to re-check: `pip install -r requirements.txt` then
`python -c "import importlib.metadata as m; [print(d.metadata['Name'], d.metadata.get('License-Expression') or d.metadata.get('License')) for d in m.distributions()]"`.
