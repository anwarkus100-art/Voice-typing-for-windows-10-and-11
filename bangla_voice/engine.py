"""Microphone capture + speech recognition running in background threads."""

from __future__ import annotations

import queue
import threading
from typing import Callable

import speech_recognition as sr

StatusCallback = Callable[[str, str], None]  # (kind, message)
TextCallback = Callable[[str], None]


class VoiceEngine:
    """Listens continuously and hands every recognised phrase to ``on_text``.

    Audio is captured by ``Recognizer.listen_in_background`` and pushed to a
    queue; a single worker thread recognises phrases in order, so you can keep
    speaking while the previous phrase is still being recognised.
    """

    def __init__(self, on_text: TextCallback, on_status: StatusCallback) -> None:
        self.on_text = on_text
        self.on_status = on_status
        self.language = "bn-BD"
        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = 0.8
        self.recognizer.dynamic_energy_threshold = True
        self._stop_listening: Callable[..., None] | None = None
        self._audio_queue: queue.Queue[sr.AudioData | None] = queue.Queue()
        self._worker: threading.Thread | None = None

    @property
    def is_listening(self) -> bool:
        return self._stop_listening is not None

    def start(self) -> None:
        if self.is_listening:
            return
        try:
            mic = sr.Microphone()
            with mic as source:
                self.on_status("info", "শব্দ মাপা হচ্ছে… (Calibrating)")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.6)
        except (OSError, AttributeError) as exc:
            self.on_status("error", f"মাইক্রোফোন পাওয়া যায়নি: {exc}")
            return

        self._audio_queue = queue.Queue()
        self._worker = threading.Thread(target=self._recognise_loop, args=(self._audio_queue,), daemon=True)
        self._worker.start()
        self._stop_listening = self.recognizer.listen_in_background(
            mic, self._on_audio, phrase_time_limit=15
        )
        self.on_status("listening", "শুনছি… বলুন (Listening)")

    def stop(self) -> None:
        if self._stop_listening is None:
            return
        self._stop_listening(wait_for_stop=False)
        self._stop_listening = None
        self._audio_queue.put(None)  # finish pending phrases, then exit worker
        self.on_status("idle", "বন্ধ (Stopped)")

    def toggle(self) -> None:
        if self.is_listening:
            self.stop()
        else:
            self.start()

    def _on_audio(self, _recognizer: sr.Recognizer, audio: sr.AudioData) -> None:
        self._audio_queue.put(audio)

    def _recognise_loop(self, audio_queue: "queue.Queue[sr.AudioData | None]") -> None:
        while True:
            audio = audio_queue.get()
            if audio is None:
                return
            language = self.language
            try:
                text = self.recognizer.recognize_google(audio, language=language)
            except sr.UnknownValueError:
                continue  # silence / unclear speech
            except sr.RequestError as exc:
                self.on_status("error", f"ইন্টারনেট সংযোগ সমস্যা: {exc}")
                continue
            if text:
                self.on_text(text)
