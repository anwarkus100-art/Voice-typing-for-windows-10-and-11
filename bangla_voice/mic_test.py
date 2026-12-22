"""The microphone test in Settings: "can the app hear me well here?" (T1.27 step 4)

Pure: ``MicTest`` collects what the microphone delivers for a few seconds, ``verdict`` turns it
into one plain sentence. The recording itself happens in ``engine.VoiceEngine.test_microphone``;
nothing is kept or sent anywhere.
"""

from __future__ import annotations

from .voice_detect import SpeechGate

SECONDS = 6.0  # long enough for one sentence
SILENT_LEVEL = 25.0  # a microphone that delivers less than this is switched off or muted
WEAK_VOICE = 350.0  # the user's voice should be stronger than this
METER_FULL = 4000.0  # this level fills the bar

SILENT = "silent"
NO_VOICE = "no_voice"
NOISY = "noisy"
WEAK = "weak"
GOOD = "good"

# The "মাইক্রোফোন" part of the Settings window.
WINDOWS_CHOICE = "Windows যেটা বেছে রেখেছে"
READY_TEXT = "আপনার গলা কতটা স্পষ্ট শোনা যায়, একবার দেখে নিন"
START_TEXT = "এখন স্বাভাবিক গলায় একটা বাক্য বলুন…"
TEXTS = {
    SILENT: "মাইক থেকে কোনো শব্দ আসছে না। অন্য মাইক বেছে আবার দেখুন, মিউট আছে কিনাও দেখুন।",
    NO_VOICE: "গলা শোনা যায়নি। মাইকের একটু কাছে গিয়ে আবার বলুন, বা অন্য মাইক বাছুন।",
    NOISY: "গলা শোনা যাচ্ছে, কিন্তু চারপাশে শব্দ বেশি। মাইকের কাছে আসুন, অথবা হেডসেট লাগান।",
    WEAK: "গলা আস্তে আসছে। মাইকের একটু কাছে এসে বলুন।",
    GOOD: "খুব ভালো! আপনার গলা পরিষ্কার শোনা যাচ্ছে।",
}


def choices(names: list[str], chosen: str) -> list[str]:
    """The microphones to offer besides Windows' own choice ("" in the settings).

    "Microsoft Sound Mapper" is just another name for Windows' choice. A chosen microphone that is
    unplugged now stays in the list, so the user sees why another one is being used.
    """
    found = [name for name in names if name and not name.startswith("Microsoft Sound Mapper")]
    if chosen and chosen not in found:
        found.append(chosen)
    return found


class MicTest:
    def __init__(self, chunk_seconds: float) -> None:
        self.gate = SpeechGate(chunk_seconds)
        self.loudest = 0.0
        self.hearing = False

    def feed(self, level: float, voice: float | None) -> None:
        self.loudest = max(self.loudest, level)
        self.hearing = self.gate.decide(level, voice, self.hearing)

    def meter(self, level: float) -> float:
        """How full the bar is (0–1); the square root, because hearing works that way too."""
        return min(1.0, max(0.0, level / METER_FULL)) ** 0.5

    def verdict(self) -> str:
        if self.loudest < SILENT_LEVEL:
            return SILENT
        if not self.gate.own_level:
            return NO_VOICE
        if self.gate.own_level < WEAK_VOICE:
            return WEAK  # also in a quiet room, where a soft voice hardly stands out either
        return NOISY if self.gate.noisy() else GOOD
