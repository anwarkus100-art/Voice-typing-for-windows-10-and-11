"""The app's real microphone code with a real Windows sound device (T1.36, T1.37).

GitHub's Windows machines have no microphone, so the workflow mic-test.yml first installs a virtual one: what is
played on its speaker arrives at its microphone. Then this test speaks (Windows text-to-speech), and checks:
  1. the whole way: microphone → phrase → Google → text;
  2. Enter ends a session at once;
  3. Windows' sound service stops in the middle of a session (like an unplugged headset or a sleeping laptop): the
     session ends by itself, the microphone is closed and the next session works;
  4. the microphone list, without and with starting the sound system afresh.
Run: python tools/real_mic_test.py speech.wav
"""

import pathlib
import queue
import subprocess
import sys
import threading
import time
import winsound

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace", line_buffering=True)

from bangla_voice import engine
from bangla_voice.segmenter import Timing

WAV = sys.argv[1]
events: queue.Queue = queue.Queue()
app = engine.VoiceEngine(events.put)
began = time.monotonic()  # of the current part


def until(wanted: tuple, seconds: float) -> list[tuple]:
    """Collect events until one starts like ``wanted``; fail after ``seconds``."""
    seen, end = [], time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            event = events.get(timeout=0.2)
        except queue.Empty:
            continue
        if event[0] != "level":
            seen.append(event)
            print(f"      {time.monotonic() - began:6.2f} s  {event[0]} {event[2:]}")
        if event[: len(wanted)] == wanted:
            return seen
    raise AssertionError(f"no {wanted} within {seconds} s; saw {seen}")


def say(title: str) -> None:
    global began
    began = time.monotonic()
    print(f"\n{title}")


def service(*command: str) -> None:
    done = subprocess.run(["net", *command], capture_output=True, text=True, check=False)  # noqa: S603, S607
    print("      net", *command, "→", (done.stdout + done.stderr).strip().replace("\n", " ")[:120])


def play() -> None:
    threading.Thread(target=winsound.PlaySound, args=(WAV, winsound.SND_FILENAME), daemon=True).start()


say("1. microphone list, twice as Settings opens it and once as 'বদলান' does")
engine.warm_up()
for fresh in (False, False, True):
    app.list_microphones(fresh)
    names = until(("mics",), 15)[-1][1]
assert names, "Windows offers no microphone: the virtual one was not installed"

say("2. speech from the microphone to text")
session = app.start("en-US", Timing())
until(("state", session.id, "listening"), 15)
play()
seen = until(("done", session.id), 40)
texts = " ".join(event[2] for event in seen if event[0] == "text").lower()
assert "voice typing" in texts or "hello world" in texts, f"heard: {texts!r}"
assert not [event for event in seen if event[0] == "error"], seen

say("3. Enter ends the session at once")
session = app.start("en-US", Timing())
until(("state", session.id, "listening"), 15)
pressed = time.monotonic()
app.finish()
until(("done", session.id), 5)
print(f"      ended {time.monotonic() - pressed:.2f} s after Enter")
assert time.monotonic() - pressed < 2

say("4. the sound service stops while the app listens")
session = app.start("en-US", Timing())
until(("state", session.id, "listening"), 15)
service("stop", "Audiosrv", "/y")
stopped = time.monotonic()
seen = until(("done", session.id), 20)
assert ("error", session.id, engine.MIC_STALLED) in seen, "the wrong message"
took = time.monotonic() - stopped
print(f"      the session ended {took:.1f} s after the sound stopped")
assert [event for event in seen if event[0] == "error"], "the user was not told"
assert not engine._MIC_LOCK.locked(), "the microphone was not closed"

say("5. … and works again when the sound is back")
service("start", "Audiosrv")
time.sleep(3)
session = app.start("en-US", Timing())
until(("state", session.id, "listening"), 15)
play()
seen = until(("done", session.id), 40)
assert [event for event in seen if event[0] == "text"], "nothing recognised after the sound came back"
print("\nAll real-microphone checks passed.")
