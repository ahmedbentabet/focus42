"""Synthesized PCM WAV chime playback with configurable preset & volume."""

import io
import math
import os
import shutil
import struct
import subprocess
import tempfile
import threading
import wave
from typing import List, Optional, Tuple

try:
    import gi

    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GLib
except (ImportError, ValueError):
    Gdk = None
    GLib = None

from focus42.constants import DEFAULT_SOUND_PRESET, MAX_SOUND_VOLUME, MIN_SOUND_VOLUME


def clamp_sound_volume(volume: object) -> int:
    try:
        val = int(round(float(volume))) if not isinstance(volume, bool) else 65
    except (TypeError, ValueError):
        val = 65
    return max(MIN_SOUND_VOLUME, min(MAX_SOUND_VOLUME, val))


def build_alert_wav_bytes(
    volume: int, kind: str = DEFAULT_SOUND_PRESET, sample_rate: int = 44100
) -> bytes:
    """Generate a clean 16-bit mono PCM WAV chime scaled by volume (0..100)."""
    vol = clamp_sound_volume(volume)
    if vol <= 0:
        return b""

    amp = ((vol / 100.0) ** 1.35) * 0.42 * 32767.0
    preset = (kind or DEFAULT_SOUND_PRESET).strip().lower()
    notes: Tuple[Tuple[float, float], ...]
    if preset == "double_beep":
        notes = ((980.0, 0.085), (0.0, 0.055), (980.0, 0.085))
    elif preset == "radar_ping":
        notes = ((1318.5, 0.24),)
    elif preset == "warm_bell":
        notes = ((659.25, 0.13), (987.77, 0.22))
    elif preset == "goal":
        notes = ((587.33, 0.11), (880.0, 0.12), (1174.66, 0.22))
    else:
        notes = ((880.0, 0.11), (1174.66, 0.18))

    frames: List[int] = []
    for freq, dur in notes:
        n_samples = max(1, int(sample_rate * dur))
        if freq <= 0.0:
            frames.extend([0] * n_samples)
            continue
        attack = max(1, int(sample_rate * 0.012))
        release = max(1, int(sample_rate * 0.045))
        for i in range(n_samples):
            env = 1.0
            if i < attack:
                env = i / attack
            elif i > n_samples - release:
                env = max(0.0, (n_samples - i) / release)
            if preset == "radar_ping":
                env *= math.exp(-3.5 * (i / n_samples))
            sample = math.sin(2.0 * math.pi * freq * (i / sample_rate)) * amp * env
            frames.append(max(-32767, min(32767, int(round(sample)))))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack("<" + "h" * len(frames), *frames))
    return buf.getvalue()


def _find_audio_command(wav_path: str) -> Optional[List[str]]:
    for binary, args in (
        ("paplay", [wav_path]),
        ("pw-play", [wav_path]),
        ("aplay", ["-q", wav_path]),
        ("canberra-gtk-play", ["-f", wav_path]),
    ):
        found = shutil.which(binary)
        if found:
            return [found, *args]
    return None


class SoundService:
    """Non-blocking alert sound player supporting presets and volume control."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._playing = False

    def play_alert(
        self, enabled: bool, volume: int, kind: str = DEFAULT_SOUND_PRESET
    ) -> bool:
        if not enabled:
            return False
        return self.play_preview(volume, kind=kind)

    def play_preview(self, volume: int, kind: str = DEFAULT_SOUND_PRESET) -> bool:
        vol = clamp_sound_volume(volume)
        if vol <= 0:
            return False
        wav_bytes = build_alert_wav_bytes(vol, kind=kind)
        if not wav_bytes:
            return False
        with self._lock:
            if self._playing:
                return False
            self._playing = True
        threading.Thread(
            target=self._play_worker, args=(wav_bytes,), daemon=True
        ).start()
        return True

    def _play_worker(self, wav_bytes: bytes) -> None:
        tmp_path: Optional[str] = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="focus42-sound-", suffix=".wav", delete=False
            ) as tf:
                tf.write(wav_bytes)
                tmp_path = tf.name
            cmd = _find_audio_command(tmp_path)
            if cmd is not None:
                subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                    check=False,
                )
            elif Gdk is not None and GLib is not None:
                GLib.idle_add(Gdk.beep)
        except Exception:
            pass
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
            with self._lock:
                self._playing = False
