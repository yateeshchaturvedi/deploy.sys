"""Synthesize clean, royalty-free BGM loops and SFX WAV assets for @deploy.sys Reels.

Uses only stdlib `wave` + `numpy`, so assets can be generated immediately offline.
Users can replace any WAV in `assets/bgm/` or `assets/sfx/` with custom licensed audio.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 48_000
PIPELINE_ROOT = Path(__file__).resolve().parent.parent
BGM_DIR = PIPELINE_ROOT / "assets" / "bgm"
SFX_DIR = PIPELINE_ROOT / "assets" / "sfx"


def write_wav_stereo(path: Path, mono_or_stereo: np.ndarray, sample_rate: int = SAMPLE_RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.asarray(mono_or_stereo, dtype=np.float32)
    if arr.ndim == 1:
        arr = np.stack([arr, arr], axis=1)
    peak = float(np.max(np.abs(arr))) if arr.size else 0.0
    if peak > 0.95:
        arr = arr * (0.95 / peak)
    pcm = np.clip(arr * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _env_ad(n: int, attack_s: float, decay_curve: float = 4.0) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    att = max(1, int(attack_s * SAMPLE_RATE))
    env = np.exp(-decay_curve * t)
    env[:att] *= np.linspace(0.0, 1.0, att)
    return env


def _one_pole_lowpass(x: np.ndarray, alpha: float) -> np.ndarray:
    out = np.empty_like(x, dtype=np.float32)
    acc = 0.0
    for i in range(len(x)):
        acc = alpha * float(x[i]) + (1.0 - alpha) * acc
        out[i] = acc
    return out


# ---------------- SFX Generators (all 6 schema SFX keys) ----------------

def make_whoosh(rng: np.random.Generator) -> np.ndarray:
    dur = 0.34
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    swept = _one_pole_lowpass(noise, 0.14) - _one_pole_lowpass(noise, 0.025)
    window = np.sin(np.pi * t / dur) ** 1.6
    tone = 0.14 * np.sin(2.0 * np.pi * (180.0 + 380.0 * (t / dur)) * t)
    return (swept * 1.8 + tone) * window * 0.75


def make_keystroke_burst(rng: np.random.Generator) -> np.ndarray:
    dur = 0.42
    n = int(dur * SAMPLE_RATE)
    out = np.zeros(n, dtype=np.float32)
    offsets_ms = [0, 58, 121, 178, 250, 315]
    for ms in offsets_ms:
        start = int(ms * SAMPLE_RATE / 1000)
        click_n = int(0.028 * SAMPLE_RATE)
        end = min(n, start + click_n)
        if end <= start:
            continue
        k = end - start
        tc = np.linspace(0.0, k / SAMPLE_RATE, k, endpoint=False)
        noise = rng.normal(0.0, 1.0, k).astype(np.float32)
        body = np.sin(2.0 * np.pi * (1150 + float(rng.uniform(-140, 180))) * tc)
        out[start:end] += (0.55 * noise + 0.45 * body) * np.exp(-150.0 * tc) * 0.65
    return out


def make_error_buzz() -> np.ndarray:
    dur = 0.36
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    saw1 = 2.0 * ((t * 145.0) % 1.0) - 1.0
    saw2 = 2.0 * ((t * 154.0) % 1.0) - 1.0
    gate = ((t < 0.14) | ((t > 0.18) & (t < 0.34))).astype(np.float32)
    env = _env_ad(n, 0.008, 2.2) * gate
    return _one_pole_lowpass((saw1 + saw2) * 0.35, 0.22) * env * 0.85


def make_glitch_hit(rng: np.random.Generator) -> np.ndarray:
    dur = 0.26
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    raw = np.sign(np.sin(2.0 * np.pi * (240.0 + 700.0 * np.sin(2.0 * np.pi * 29.0 * t)) * t))
    stutter = (np.sin(2.0 * np.pi * 38.0 * t) > -0.2).astype(np.float32)
    noise = rng.normal(0.0, 0.45, n).astype(np.float32)
    return (0.45 * raw + noise) * stutter * _env_ad(n, 0.004, 5.5) * 0.65


def make_success_chime() -> np.ndarray:
    dur = 0.62
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    c5 = np.sin(2.0 * np.pi * 523.25 * t) * _env_ad(n, 0.006, 5.5)
    e5_start = int(0.08 * SAMPLE_RATE)
    e5 = np.zeros(n, dtype=np.float32)
    te = t[: n - e5_start]
    e5[e5_start:] = np.sin(2.0 * np.pi * 659.25 * te) * np.exp(-5.0 * te)
    g5_start = int(0.16 * SAMPLE_RATE)
    g5 = np.zeros(n, dtype=np.float32)
    tg = t[: n - g5_start]
    g5[g5_start:] = np.sin(2.0 * np.pi * 783.99 * tg) * np.exp(-4.2 * tg)
    return (c5 * 0.45 + e5 * 0.4 + g5 * 0.45) * 0.72


def make_bass_drop() -> np.ndarray:
    dur = 0.55
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    freq = 128.0 * np.exp(-3.4 * t) + 38.0
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    sub = np.sin(phase)
    punch = 0.35 * np.sin(2.0 * np.pi * 240.0 * t) * np.exp(-26.0 * t)
    return np.tanh((sub + punch) * 1.4) * _env_ad(n, 0.004, 3.8) * 0.85


# ---------------- BGM Loop Generators (16-second seamless loops) ----------------

def make_minimal_dark_synthwave() -> np.ndarray:
    dur = 16.0
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # 120 BPM driving A minor bass arpeggio (A1, A1, F1, G1)
    bar_notes = [55.0, 55.0, 43.65, 49.0]
    bass = np.zeros(n, dtype=np.float32)
    step = int(0.25 * SAMPLE_RATE)  # 8th note at 120 BPM
    for idx in range(int(dur / 0.25)):
        note = bar_notes[(idx // 16) % len(bar_notes)]
        s = idx * step
        e = min(n, s + step)
        tl = np.linspace(0.0, (e - s) / SAMPLE_RATE, e - s, endpoint=False)
        wave_saw = 2.0 * ((tl * note) % 1.0) - 1.0
        env = np.exp(-7.5 * tl) * np.minimum(1.0, tl / 0.005)
        bass[s:e] += wave_saw * env * 0.42
    bass = _one_pole_lowpass(bass, 0.14)
    # Soft atmospheric pad chord (A3 + C4 + E4)
    pad = (
        0.10 * np.sin(2.0 * np.pi * 220.0 * t)
        + 0.08 * np.sin(2.0 * np.pi * 261.63 * t)
        + 0.08 * np.sin(2.0 * np.pi * 329.63 * t)
    ) * (0.75 + 0.25 * np.sin(2.0 * np.pi * (t / 4.0)))
    # Subtle stereo width via tiny right-channel pad detune
    pad_r = (
        0.10 * np.sin(2.0 * np.pi * 220.6 * t)
        + 0.08 * np.sin(2.0 * np.pi * 262.1 * t)
        + 0.08 * np.sin(2.0 * np.pi * 329.1 * t)
    ) * (0.75 + 0.25 * np.sin(2.0 * np.pi * (t / 4.0)))
    left = bass + pad
    right = bass + pad_r
    return np.stack([left, right], axis=1).astype(np.float32) * 0.72


def make_subtle_ticking_tension(rng: np.random.Generator) -> np.ndarray:
    dur = 16.0
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    drone = (
        0.22 * np.sin(2.0 * np.pi * 65.41 * t)
        + 0.14 * np.sin(2.0 * np.pi * 98.0 * t)
    ) * (0.7 + 0.3 * np.sin(2.0 * np.pi * (t / 8.0)))
    ticks = np.zeros(n, dtype=np.float32)
    beat = int(0.5 * SAMPLE_RATE)  # 120 BPM half-second ticks
    for idx in range(int(dur / 0.5)):
        s = idx * beat
        k = int(0.035 * SAMPLE_RATE)
        tl = np.linspace(0.0, k / SAMPLE_RATE, k, endpoint=False)
        freq = 1680.0 if idx % 2 == 0 else 1240.0
        noise = rng.normal(0.0, 0.35, k).astype(np.float32)
        click = (np.sin(2.0 * np.pi * freq * tl) * 0.5 + noise) * np.exp(-120.0 * tl)
        ticks[s : s + k] += click * 0.28
    left = drone + ticks * 0.9
    right = drone + ticks * 1.1
    return np.stack([left, right], axis=1).astype(np.float32) * 0.75


def make_low_fi_tech_pulse() -> np.ndarray:
    dur = 16.0
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    chords = [
        (220.0, 261.63, 329.63),  # Am
        (174.61, 220.0, 261.63),  # F
        (196.0, 246.94, 293.66),  # G
        (164.81, 196.0, 246.94),  # Em
    ]
    pad = np.zeros(n, dtype=np.float32)
    seg = n // len(chords)
    for idx, chord in enumerate(chords):
        s, e = idx * seg, (idx + 1) * seg
        tl = t[s:e] - t[s]
        env = np.sin(np.pi * tl / (seg / SAMPLE_RATE)) ** 0.35
        voice = sum(np.sin(2.0 * np.pi * f * tl) for f in chord) / len(chord)
        pad[s:e] = voice * env * 0.32
    pulse = np.zeros(n, dtype=np.float32)
    step = int(0.5 * SAMPLE_RATE)
    for idx in range(int(dur / 0.5)):
        s = idx * step
        k = int(0.18 * SAMPLE_RATE)
        tl = np.linspace(0.0, k / SAMPLE_RATE, k, endpoint=False)
        pulse[s : s + k] += np.sin(2.0 * np.pi * (82.0 * np.exp(-9.0 * tl) + 46.0) * tl) * np.exp(-16.0 * tl) * 0.36
    mono = _one_pole_lowpass(pad + pulse, 0.28)
    return np.stack([mono, mono], axis=1).astype(np.float32) * 0.78


def generate_all() -> dict[str, list[Path]]:
    rng = np.random.default_rng(42)
    sfx_files = {
        "whoosh.wav": make_whoosh(rng),
        "keystroke_burst.wav": make_keystroke_burst(rng),
        "error_buzz.wav": make_error_buzz(),
        "glitch_hit.wav": make_glitch_hit(rng),
        "success_chime.wav": make_success_chime(),
        "bass_drop.wav": make_bass_drop(),
    }
    bgm_files = {
        "minimal_dark_synthwave.wav": make_minimal_dark_synthwave(),
        "subtle_ticking_tension.wav": make_subtle_ticking_tension(rng),
        "low_fi_tech_pulse.wav": make_low_fi_tech_pulse(),
    }
    created_sfx: list[Path] = []
    for name, audio in sfx_files.items():
        p = SFX_DIR / name
        write_wav_stereo(p, audio)
        created_sfx.append(p)
    created_bgm: list[Path] = []
    for name, audio in bgm_files.items():
        p = BGM_DIR / name
        write_wav_stereo(p, audio)
        created_bgm.append(p)
    return {"sfx": created_sfx, "bgm": created_bgm}


def main() -> int:
    result = generate_all()
    print(f"Generated {len(result['sfx'])} SFX files in {SFX_DIR}")
    print(f"Generated {len(result['bgm'])} BGM loops in {BGM_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
