"""Soft synthesized audio chimes with real volume scaling and 3 sound profiles."""

from __future__ import annotations

import math
from pathlib import Path
import struct
import tempfile
import wave

from aqim_overlay.config import ASSETS_DIR

try:
    import winsound
except ImportError:
    winsound = None

GENTLE_CHIME_PATH = ASSETS_DIR / "gentle_chime.wav"
URGENT_CHIME_PATH = ASSETS_DIR / "urgent_chime.wav"

_PROFILES: dict[str, dict[str, list[tuple[float, float, float]]]] = {
    "soft": {
        "gentle": [(523.25, 0.0, 0.55), (783.99, 0.18, 0.75)],
        "urgent": [(659.25, 0.0, 0.35), (783.99, 0.14, 0.35), (987.77, 0.28, 0.65)],
    },
    "crystal": {
        "gentle": [(880.0, 0.0, 0.45), (1174.66, 0.14, 0.65)],
        "urgent": [(1046.5, 0.0, 0.3), (1318.51, 0.12, 0.3), (1567.98, 0.24, 0.55)],
    },
    "deep": {
        "gentle": [(392.0, 0.0, 0.7), (523.25, 0.22, 0.85)],
        "urgent": [(440.0, 0.0, 0.45), (523.25, 0.18, 0.45), (659.25, 0.36, 0.75)],
    },
}


def _synthesize_chime(
    path: Path,
    notes_hz: list[tuple[float, float, float]],
    gain: float = 0.28,
) -> None:
    """Generate a soft harmonic chime WAV file at `path`."""
    sample_rate = 44100
    total_sec = max(start + dur for _, start, dur in notes_hz) + 0.15
    total_samples = int(sample_rate * total_sec)
    buf = [0.0] * total_samples

    for freq, start_sec, dur_sec in notes_hz:
        start_idx = int(start_sec * sample_rate)
        count = int(dur_sec * sample_rate)
        for i in range(count):
            idx = start_idx + i
            if idx >= total_samples:
                break
            t = i / sample_rate
            attack = min(1.0, t / 0.025)
            decay = math.exp(-4.2 * (t / dur_sec))
            env = attack * decay
            sample = (
                0.70 * math.sin(2.0 * math.pi * freq * t)
                + 0.22 * math.sin(2.0 * math.pi * (freq * 2.0) * t)
                + 0.08 * math.sin(2.0 * math.pi * (freq * 3.0) * t)
            )
            buf[idx] += gain * env * sample

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for val in buf:
            clamped = max(-0.95, min(0.95, val))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(frames))


def ensure_chimes() -> None:
    """Create default chime WAV files on disk if missing."""
    try:
        if not GENTLE_CHIME_PATH.exists():
            _synthesize_chime(GENTLE_CHIME_PATH, _PROFILES["soft"]["gentle"])
        if not URGENT_CHIME_PATH.exists():
            _synthesize_chime(URGENT_CHIME_PATH, _PROFILES["soft"]["urgent"])
    except OSError:
        pass


def play_chime(
    urgent: bool = False,
    volume: int = 80,
    profile: str = "soft",
) -> None:
    """Play chime asynchronously with real volume scaling & sound profile."""
    try:
        if winsound is None:
            return
        prof = profile if profile in _PROFILES else "soft"
        vol = max(10, min(100, int(volume)))
        kind = "urgent" if urgent else "gentle"

        # Cache scaled WAV in temp dir so frozen read-only installs work seamlessly
        cache_dir = Path(tempfile.gettempdir()) / "aqim_overlay_chimes"
        wav_path = cache_dir / f"{prof}_{kind}_{vol}.wav"
        if not wav_path.exists():
            gain = 0.36 * (vol / 100.0)
            _synthesize_chime(wav_path, _PROFILES[prof][kind], gain=gain)
        winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass
