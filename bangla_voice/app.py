"""Bangla Voice Typing — small always-on-top window + global hotkey."""

from __future__ import annotations

import json
import os
import queue
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import keyboard

from .engine import VoiceEngine
from .inserter import ForegroundTracker, insert_text
from .text_processing import process_transcript, starts_with_closing_punctuation

APP_NAME = "Bangla Voice Typing"

LANGUAGES = {
    "বাংলা (বাংলাদেশ)": "bn-BD",
    "বাংলা (ভারত)": "bn-IN",
    "English (US)": "en-US",
    "English (India)": "en-IN",
}

INSERT_MODES = {
    "পেস্ট (প্রস্তাবিত)": "paste",
    "টাইপ (কী-স্ট্রোক)": "type",
}

DEFAULT_SETTINGS = {
    "language": "bn-BD",
    "insert_mode": "paste",
    "bangla_digits": True,
    "hotkey": "ctrl+shift+b",
    "always_on_top": True,
}

FONT = "Nirmala UI" if sys.platform == "win32" else "TkDefaultFont"

COLOR_IDLE = "#1f7a4d"
COLOR_LISTENING = "#c0392b"


def settings_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "BanglaVoiceTyping" / "settings.json"


def load_settings() -> dict:
    settings = dict(DEFAULT_SETTINGS)
    try:
        settings.update(json.loads(settings_path().read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return settings


def save_settings(settings: dict) -> None:
    path = settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


class App:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.events: queue.Queue[tuple] = queue.Queue()
        self.tracker = ForegroundTracker()
        self.trailing_space = False

        self.engine = VoiceEngine(
            on_text=lambda text: self.events.put(("text", text)),
            on_status=lambda kind, msg: self.events.put(("status", kind, msg)),
        )
        self.engine.language = self.settings["language"]

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.resizable(False, False)
        self.root.attributes("-topmost", bool(self.settings["always_on_top"]))
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self._build_ui()

        self.root.update_idletasks()
        if sys.platform == "win32":
            import ctypes

            self.tracker.own_hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())

        self._register_hotkey()
        self.root.after(50, self._pump)

    # ---------- UI ----------
    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 4}
        frame = ttk.Frame(self.root, padding=8)
        frame.grid(sticky="nsew")

        self.mic_button = tk.Button(
            frame,
            text="🎤  বলা শুরু করুন",
            font=(FONT, 14, "bold"),
            fg="white",
            bg=COLOR_IDLE,
            activebackground=COLOR_IDLE,
            activeforeground="white",
            relief="flat",
            width=20,
            height=2,
            cursor="hand2",
            command=self.toggle,
        )
        self.mic_button.grid(row=0, column=0, columnspan=2, sticky="ew", **pad)

        self.status_var = tk.StringVar(value="প্রস্তুত (Ready)")
        ttk.Label(frame, textvariable=self.status_var, font=(FONT, 10)).grid(
            row=1, column=0, columnspan=2, **pad
        )

        ttk.Label(frame, text="ভাষা:", font=(FONT, 10)).grid(row=2, column=0, sticky="w", **pad)
        self.lang_var = tk.StringVar(value=_key_for(LANGUAGES, self.settings["language"]))
        lang_box = ttk.Combobox(
            frame, textvariable=self.lang_var, values=list(LANGUAGES), state="readonly", width=18, font=(FONT, 10)
        )
        lang_box.grid(row=2, column=1, sticky="ew", **pad)
        lang_box.bind("<<ComboboxSelected>>", self._on_settings_changed)

        ttk.Label(frame, text="লেখার পদ্ধতি:", font=(FONT, 10)).grid(row=3, column=0, sticky="w", **pad)
        self.mode_var = tk.StringVar(value=_key_for(INSERT_MODES, self.settings["insert_mode"]))
        mode_box = ttk.Combobox(
            frame, textvariable=self.mode_var, values=list(INSERT_MODES), state="readonly", width=18, font=(FONT, 10)
        )
        mode_box.grid(row=3, column=1, sticky="ew", **pad)
        mode_box.bind("<<ComboboxSelected>>", self._on_settings_changed)

        self.digits_var = tk.BooleanVar(value=self.settings["bangla_digits"])
        ttk.Checkbutton(
            frame, text="সংখ্যা বাংলায় লিখুন (১২৩)", variable=self.digits_var, command=self._on_settings_changed
        ).grid(row=4, column=0, columnspan=2, sticky="w", **pad)

        self.top_var = tk.BooleanVar(value=self.settings["always_on_top"])
        ttk.Checkbutton(
            frame, text="সবসময় উপরে রাখুন", variable=self.top_var, command=self._on_settings_changed
        ).grid(row=5, column=0, columnspan=2, sticky="w", **pad)

        ttk.Separator(frame).grid(row=6, column=0, columnspan=2, sticky="ew", pady=6)

        ttk.Label(frame, text="সর্বশেষ লেখা:", font=(FONT, 9)).grid(row=7, column=0, columnspan=2, sticky="w", padx=10)
        self.last_var = tk.StringVar(value="—")
        ttk.Label(frame, textvariable=self.last_var, font=(FONT, 11), wraplength=280, foreground="#333").grid(
            row=8, column=0, columnspan=2, sticky="w", padx=10, pady=(0, 6)
        )

        hint = (
            f"শর্টকাট: {self.settings['hotkey'].upper()}\n"
            "কমান্ড: দাঁড়ি (।), কমা (,), প্রশ্নবোধক (?),\n"
            "বিস্ময়সূচক (!), নতুন লাইন, নতুন অনুচ্ছেদ"
        )
        ttk.Label(frame, text=hint, font=(FONT, 9), foreground="#666", justify="left").grid(
            row=9, column=0, columnspan=2, sticky="w", padx=10, pady=(0, 4)
        )

    def _on_settings_changed(self, _event=None) -> None:
        self.settings["language"] = LANGUAGES[self.lang_var.get()]
        self.settings["insert_mode"] = INSERT_MODES[self.mode_var.get()]
        self.settings["bangla_digits"] = bool(self.digits_var.get())
        self.settings["always_on_top"] = bool(self.top_var.get())
        self.engine.language = self.settings["language"]
        self.root.attributes("-topmost", self.settings["always_on_top"])
        save_settings(self.settings)

    # ---------- behaviour ----------
    def _register_hotkey(self) -> None:
        try:
            keyboard.add_hotkey(self.settings["hotkey"], lambda: self.events.put(("toggle",)), suppress=False)
        except (ValueError, ImportError, OSError) as exc:
            self.status_var.set(f"হটকি কাজ করছে না: {exc}")

    def toggle(self) -> None:
        self.trailing_space = False
        self.engine.toggle()

    def _pump(self) -> None:
        self.tracker.poll()
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "toggle":
                    self.toggle()
                elif kind == "status":
                    self._show_status(event[1], event[2])
                elif kind == "text":
                    self._handle_text(event[1])
        except queue.Empty:
            pass
        self.root.after(50, self._pump)

    def _show_status(self, kind: str, message: str) -> None:
        self.status_var.set(message)
        if kind == "listening":
            self.mic_button.config(text="⏹  থামান", bg=COLOR_LISTENING, activebackground=COLOR_LISTENING)
        elif kind in ("idle", "error") and not self.engine.is_listening:
            self.mic_button.config(text="🎤  বলা শুরু করুন", bg=COLOR_IDLE, activebackground=COLOR_IDLE)

    def _handle_text(self, raw: str) -> None:
        text = process_transcript(raw, self.settings["language"], self.settings["bangla_digits"])
        if not text:
            return
        backspace = self.trailing_space and starts_with_closing_punctuation(text)
        if not text.endswith("\n"):
            text += " "
        self.tracker.ensure_target_focused()
        insert_text(text, mode=self.settings["insert_mode"], backspace_first=backspace)
        self.trailing_space = text.endswith(" ")
        self.last_var.set(text.strip() or "↵")

    def quit(self) -> None:
        self.engine.stop()
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def _key_for(mapping: dict[str, str], value: str) -> str:
    for key, val in mapping.items():
        if val == value:
            return key
    return next(iter(mapping))


def main() -> None:
    try:
        App().run()
    except Exception as exc:  # show a dialog instead of a silent crash in the .exe
        messagebox.showerror(APP_NAME, f"একটি সমস্যা হয়েছে:\n{exc}")
        raise


if __name__ == "__main__":
    main()
