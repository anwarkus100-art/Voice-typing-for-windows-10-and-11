"""Which audio should Google get when the room is noisy? Measured, not guessed (T1.27 step 3).

Mixes real Bangla recordings (FLEURS, CC-BY 4.0) with real noises (Speech Commands, CC-BY 4.0),
prepares each phrase in several ways, sends it to Google exactly like the app does and compares
the answer with what was really said. Prints the word error rate per noise and per way
(lower is better). Started by hand only (.github/workflows/noise-test.yml): it downloads
several hundred MB and makes a few hundred requests. Nothing it downloads is kept in the repository.

Needs numpy (test only; the app itself does not use it).
"""

from __future__ import annotations

import collections
import concurrent.futures
import os
import re
import sys
import tarfile
import time
import unicodedata
import urllib.request

import numpy as np

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace", line_buffering=True)

import speech_recognition as sr  # noqa: E402

from bangla_voice import audio_prep, google_speech  # noqa: E402

SPEECH = "https://storage.googleapis.com/xtreme_translations/FLEURS102/bn_in.tar.gz"
NOISES = "https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_v0.01.tar.gz"
RATE = 16000
PHRASES = int(os.environ.get("PHRASES", "24"))
CONDITIONS = [("quiet room", None), ("fan", 10), ("dishes", 5), ("tap", 5), ("television", 10)]


def wav_samples(data: bytes) -> np.ndarray:
    """16-bit or float WAV → float samples on the 16-bit scale."""
    fmt = data.find(b"fmt ")
    kind = int.from_bytes(data[fmt + 8 : fmt + 10], "little")
    start = data.find(b"data", fmt) + 8
    dtype = np.dtype("<f4") if kind == 3 else np.dtype("<i2")
    raw = data[start:]
    samples = np.frombuffer(raw[: len(raw) // dtype.itemsize * dtype.itemsize], dtype).astype(float)
    return samples * 32768 if kind == 3 else samples


def download() -> tuple[list[tuple[np.ndarray, str]], list[np.ndarray], dict[str, np.ndarray]]:
    """(phrases with their text, other speakers for the television, noises)."""
    audio, order, texts = {}, [], {}
    with (
        urllib.request.urlopen(SPEECH, timeout=120) as response,  # noqa: S310 (fixed https address)
        tarfile.open(fileobj=response, mode="r|gz") as archive,
    ):
        for member in archive:
            if "/dev/" in member.name and member.name.endswith(".wav") and len(order) < PHRASES * 6:
                name = member.name.rsplit("/", 1)[-1]
                audio[name] = archive.extractfile(member).read()
                order.append(name)
            elif member.name.endswith("dev.tsv"):
                for line in archive.extractfile(member).read().decode("utf-8").splitlines():
                    fields = line.split("\t")
                    texts[fields[1]] = fields[2]
            if texts and len(order) >= PHRASES * 6:
                break
    known = [name for name in order if name in texts]
    seen, phrases, others = set(), [], []
    for name in known:  # different sentences; the rest of the speakers play the television
        if texts[name] not in seen and len(phrases) < PHRASES:
            seen.add(texts[name])
            phrases.append((wav_samples(audio[name]), texts[name]))
        elif len(others) < 12:
            others.append(wav_samples(audio[name]))
    noises = {}
    with (
        urllib.request.urlopen(NOISES, timeout=120) as response,  # noqa: S310
        tarfile.open(fileobj=response, mode="r|gz") as archive,
    ):
        for member in archive:
            if "_background_noise_" in member.name and member.name.endswith(".wav"):
                noises[member.name.rsplit("/", 1)[-1][:-4]] = wav_samples(archive.extractfile(member).read())
                if {"doing_the_dishes", "running_tap", "pink_noise"} <= set(noises):
                    break
    return phrases, others, noises


def loudness(samples: np.ndarray) -> float:
    frames = samples[: len(samples) // 512 * 512].reshape(-1, 512)
    energy = (frames**2).mean(1)
    return float(np.sqrt(energy[energy >= np.median(energy)].mean()))


def mixed(speech: np.ndarray, noise: np.ndarray | None, snr: float, rng: np.random.Generator) -> np.ndarray:
    speech = np.concatenate([np.zeros(RATE // 2), speech / loudness(speech) * 2000, np.zeros(RATE * 2 // 5)])
    if noise is None:
        return speech
    piece = np.resize(np.roll(noise, -int(rng.integers(len(noise)))), len(speech))
    return speech + piece / loudness(piece) * 2000 / 10 ** (snr / 20)


def pcm(samples: np.ndarray) -> bytes:
    return np.clip(samples, -32768, 32767).astype("<i2").tobytes()


def denoised(data: bytes) -> bytes:
    """A plain spectral gate: every frequency that is not clearly above its own noise is turned down."""
    x = np.frombuffer(data, "<i2").astype(float)
    size, hop = 512, 128
    window = np.hanning(size)
    padded = np.concatenate([np.zeros(size), x, np.zeros(size * 2)])
    starts = range(0, len(padded) - size, hop)
    spectrum = np.array([np.fft.rfft(padded[s : s + size] * window) for s in starts])
    power = np.abs(spectrum)
    noise = np.percentile(power[4:-8], 20, axis=0) * 1.5
    gain = np.clip(1 - 1.5 * noise / np.maximum(power, 1e-9), 0.12, 1.0)
    out, weight = np.zeros(len(padded)), np.zeros(len(padded))
    for start, frame in zip(starts, spectrum * gain, strict=True):
        out[start : start + size] += np.fft.irfft(frame, size) * window
        weight[start : start + size] += window**2
    return pcm((out / np.maximum(weight, 1e-3))[size : size + len(x)])


WAYS = {
    "as recorded": lambda data: data,
    "app 1.4.0 (filter + boost)": lambda data: audio_prep.prepare(audio_prep.HighPass(RATE).process(data), RATE),
    "noise removed + boost": lambda data: audio_prep.prepare(denoised(data), RATE),
}


def words(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text).lower()
    return re.sub(r"[^\w\u0980-\u09ff]+", " ", text.replace("।", " ")).split()


def errors(said: list[str], heard: list[str]) -> int:
    row = list(range(len(heard) + 1))
    for i, a in enumerate(said, 1):
        previous, row[0] = row[0], i
        for j, b in enumerate(heard, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (a != b))
    return row[-1]


def ask(data: bytes) -> str | None:
    """Google's text, "" if it understood nothing, None if the request failed three times."""
    for attempt in range(3):
        try:
            return google_speech.recognize(sr.AudioData(data, RATE, 2), "bn-BD", 15)
        except sr.UnknownValueError:
            return ""
        except Exception as exc:
            print(f"      request failed ({type(exc).__name__}: {exc}), attempt {attempt + 1}")
            time.sleep(2 * (attempt + 1))
    return None


def main() -> int:
    began = time.time()
    phrases, others, noises = download()
    print(f"{len(phrases)} Bangla phrases, noises {sorted(noises)}, ready after {time.time() - began:.0f} s")
    noises = {
        "fan": noises["pink_noise"],
        "dishes": noises["doing_the_dishes"],
        "tap": noises["running_tap"],
        "television": np.concatenate(others),
    }
    rng = np.random.default_rng(1)
    jobs = []
    for condition, snr in CONDITIONS:
        for speech, text in phrases:
            data = pcm(mixed(speech, noises.get(condition), snr or 0, rng))
            jobs += [(condition, way, words(text), prepare(data)) for way, prepare in WAYS.items()]
    wrong, total, empty, failed = (collections.Counter() for _ in range(4))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        answers = pool.map(lambda job: ask(job[3]), jobs)
        for (condition, way, said, _), answer in zip(jobs, answers, strict=True):
            key = (condition, way)
            if answer is None:
                failed[key] += 1
                continue
            heard = words(answer)
            wrong[key] += errors(said, heard)
            total[key] += len(said)
            empty[key] += not heard
    lines = ["| noise | " + " | ".join(WAYS) + " |", "|---" * (len(WAYS) + 1) + "|"]
    for condition, snr in CONDITIONS:
        cells = []
        for way in WAYS:
            key = (condition, way)
            rate = f"{100 * wrong[key] / total[key]:.1f} %" if total[key] else "no answer"
            cells.append(f"{rate} ({empty[key]} empty, {failed[key]} failed)")
        name = condition if snr is None else f"{condition}, voice {snr} dB louder"
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    table = "## Word error rate, Bangla, real Google (lower is better)\n" + "\n".join(lines) + "\n"
    print(table)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as file:
            file.write(table)
    print(f"done in {time.time() - began:.0f} s, {len(jobs)} requests")
    return 0 if sum(total.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
