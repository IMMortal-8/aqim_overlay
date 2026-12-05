"""Soft synthesized audio chimes for Aqim Overlay (non-blocking Windows playback)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from aqim_overlay.config import ASSETS_DIR

try:
    import winsound
except ImportError:
    winsound = None

GENTLE_CHIME_PATH = ASSETS_DIR / "gentle_chime.wav"
URGENT_CHIME_PATH = ASSETS_DIR / "urgent_chime.wav"


def _synthesize_chime(path: Path, notes_hz: list[tuple[float, float, float]]) -> None:
    """Generate a soft harmonic chime WAV file at `path`.

    notes_hz: list of (frequency_hz, start_sec, duration_sec)
    """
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
            # Smooth attack + exponential decay envelope
            attack = min(1.0, t / 0.025)
            decay = math.exp(-4.2 * (t / dur_sec))
            env = attack * decay
            # Soft fundamental + gentle 2nd & 3rd overtones
            sample = (
                0.70 * math.sin(2.0 * math.pi * freq * t)
                + 0.22 * math.sin(2.0 * math.pi * (freq * 2.0) * t)
                + 0.08 * math.sin(2.0 * math.pi * (freq * 3.0) * t)
            )
            buf[idx] += 0.28 * env * sample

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
    """Create chime WAV files on disk if missing."""
    if not GENTLE_CHIME_PATH.exists():
        # Warm peaceful two-note interval (C5 -> G5)
        _synthesize_chime(
            GENTLE_CHIME_PATH,
            [
                (523.25, 0.0, 0.55),
                (783.99, 0.18, 0.75),
            ],
        )
    if not URGENT_CHIME_PATH.exists():
        # Crisp three-note alert (E5 -> G5 -> B5)
        _synthesize_chime(
            URGENT_CHIME_PATH,
            [
                (659.25, 0.0, 0.35),
                (783.99, 0.14, 0.35),
                (987.77, 0.28, 0.65),
            ],
        )


def play_chime(urgent: bool = False) -> None:
    """Play chime asynchronously without stealing focus or blocking UI."""
    try:
        ensure_chimes()
        if winsound is None:
            return
        target = URGENT_CHIME_PATH if urgent else GENTLE_CHIME_PATH
        winsound.PlaySound(str(target), winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass
