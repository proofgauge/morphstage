from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np


def _decode_audio(path: Path) -> tuple[np.ndarray, int]:
    ffmpeg = shutil.which("ffmpeg")
    if path.suffix.lower() == ".wav" and not ffmpeg:
        with wave.open(str(path), "rb") as handle:
            rate = handle.getframerate()
            frames = handle.readframes(handle.getnframes())
            width = handle.getsampwidth()
            channels = handle.getnchannels()
        data = np.frombuffer(frames, dtype=np.int16 if width == 2 else np.uint8).astype(np.float32)
        if width != 2:
            data = (data - 128.0) / 128.0
        else:
            data /= 32768.0
        if channels > 1:
            data = data.reshape(-1, channels).mean(axis=1)
        return data, rate
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to decode MP3 lip-sync audio")
    raw = subprocess.check_output(
        [ffmpeg, "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "pipe:1"]
    )
    return np.frombuffer(raw, dtype=np.float32), 16000


def load_envelope(path: str | Path, fps: float, duration: float) -> np.ndarray:
    audio_path = Path(path)
    samples, rate = _decode_audio(audio_path)
    frames = max(1, int(round(duration * fps)))
    envelope = np.zeros(frames, dtype=np.float32)
    if samples.size == 0:
        return envelope
    for i in range(frames):
        t0 = int(i / fps * rate)
        t1 = int((i + 1) / fps * rate)
        chunk = samples[t0:t1]
        if chunk.size == 0:
            continue
        rms = float(np.sqrt(np.mean(chunk * chunk)))
        envelope[i] = rms
    peak = float(envelope.max()) if envelope.size else 0.0
    if peak > 1e-5:
        envelope = np.clip(envelope / peak, 0.0, 1.0)
    # Smooth the jaw so consonants do not chatter.
    if envelope.size > 2:
        kernel = np.array([0.2, 0.6, 0.2], dtype=np.float32)
        envelope = np.convolve(envelope, kernel, mode="same")
    return envelope


def jaw_at(envelope: np.ndarray | None, time: float, fps: float) -> float:
    if envelope is None or envelope.size == 0:
        return 0.0
    index = int(round(time * fps))
    index = max(0, min(envelope.size - 1, index))
    return float(envelope[index])
