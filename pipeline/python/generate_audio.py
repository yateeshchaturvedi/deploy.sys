"""Audio & word-level caption pipeline for `@deploy.sys` Instagram Reels.

Stages:
1. Synthesize voiceover from `voiceover_script` (split on `[pause]` into timed gaps):
   - Default: `auto` (uses free `edge-tts` if installed, else local free `pyttsx3` SAPI5 voices)
   - Explicit: `edge` (`en-US-AndrewNeural` at `+10%`), `pyttsx3` (100% offline Windows David/Zira),
     `elevenlabs` (optional paid API, reads `ELEVENLABS_API_KEY`), or `mock` (offline smoke test)
2. Optional `--align faster-whisper` to extract word-level timestamps directly from audio.
3. Mix voiceover (0 dB), looped BGM track ducked to `audio_spec.bgm_volume_db` (default `-24 dB`),
   and timed SFX clips aligned to scaled scene `start_sec` values using `ffmpeg` (or a pure-numpy
   stereo WAV fallback mixer if `ffmpeg` is not installed yet).
4. Normalize mixed master audio to `-14 LUFS` (Instagram Reels standard) and emit `captions.json`.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import inspect
import json
import os
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

PIPELINE_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BGM_DIR = PIPELINE_ROOT / "assets" / "bgm"
DEFAULT_SFX_DIR = PIPELINE_ROOT / "assets" / "sfx"
DEFAULT_EDGE_VOICE = "en-US-AndrewNeural"
DEFAULT_EDGE_RATE = "+10%"
DEFAULT_PYTTSX3_VOICE = "david"
DEFAULT_PYTTSX3_BASE_WPM = 190
PAUSE_GAP_SEC = 0.42
TAIL_PAD_SEC = 0.40
TARGET_LUFS = -14.0
DEFAULT_BGM_VOLUME_DB = -24.0
DEFAULT_SFX_GAIN_DB = -8.0

SUPPORTED_SFX = {
    "whoosh",
    "keystroke_burst",
    "error_buzz",
    "glitch_hit",
    "success_chime",
    "bass_drop",
}


def resolve_ffmpeg() -> str:
    """Return `ffmpeg` binary path from PATH or `imageio_ffmpeg` bundle."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError(
            "ffmpeg not found on PATH and `imageio-ffmpeg` is not installed. "
            "Run `pip install -r pipeline/requirements.txt` or install ffmpeg."
        ) from exc


def resolve_ffprobe_duration(audio_path: Path, ffmpeg_bin: str) -> float:
    """Measure exact audio duration in seconds using ffprobe, ffmpeg stderr, or wave header."""
    if audio_path.suffix.lower() == ".wav":
        with wave.open(str(audio_path), "rb") as wf:
            return wf.getnframes() / float(wf.getframerate())

    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return float(proc.stdout.strip())

    # Fallback: parse `Duration: HH:MM:SS.xx` from `ffmpeg -i`
    proc = subprocess.run(
        [ffmpeg_bin, "-i", str(audio_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if match:
        h, m, s = match.groups()
        return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"Could not determine duration of {audio_path}")


def speech_rate_to_edge_percent(speech_rate: str | None, override: str | None = None) -> str:
    """Convert `audio_spec.speech_rate` like `1.1x` -> `+10%`, `0.95x` -> `-5%`."""
    if override:
        return override
    if not speech_rate:
        return DEFAULT_EDGE_RATE
    s = speech_rate.strip()
    if s.endswith("%"):
        return s if s[0] in "+-" else f"+{s}"
    m = re.fullmatch(r"(\d+(?:\.\d+)?)x", s, flags=re.IGNORECASE)
    if m:
        pct = round((float(m.group(1)) - 1.0) * 100)
        return f"+{pct}%" if pct >= 0 else f"{pct}%"
    return DEFAULT_EDGE_RATE


def split_script_pauses(script: str) -> list[str]:
    """Split script on `[pause]` tokens, dropping empty chunks while preserving punctuation."""
    parts = re.split(r"\s*\[pause\]\s*", script.strip(), flags=re.IGNORECASE)
    return [re.sub(r"\s+", " ", p).strip() for p in parts if p.strip()]


def clean_script_plain(script: str) -> str:
    return " ".join(split_script_pauses(script))


def proportional_word_timestamps(text: str, duration_sec: float, offset_sec: float = 0.0) -> list[dict[str, Any]]:
    """Fallback alignment: distribute duration proportionally to character length of each word."""
    tokens = text.split()
    if not tokens:
        return []
    weights = [max(2, len(re.sub(r"[^A-Za-z0-9]", "", tok))) for tok in tokens]
    total_w = float(sum(weights))
    cursor = offset_sec
    out: list[dict[str, Any]] = []
    for tok, w in zip(tokens, weights):
        dur = duration_sec * (w / total_w)
        start = round(cursor, 3)
        end = round(cursor + dur, 3)
        out.append(
            {
                "word": tok,
                "start_sec": start,
                "end_sec": end,
                "start_ms": int(round(start * 1000)),
                "end_ms": int(round(end * 1000)),
            }
        )
        cursor += dur
    return out


def char_alignment_to_words(
    characters: list[str],
    starts: list[float],
    ends: list[float],
    offset_sec: float = 0.0,
) -> list[dict[str, Any]]:
    """Convert ElevenLabs character-level alignment arrays into word-level timestamp objects."""
    words: list[dict[str, Any]] = []
    buf: list[str] = []
    w_start: float | None = None
    w_end: float | None = None

    def flush() -> None:
        nonlocal buf, w_start, w_end
        if buf and w_start is not None and w_end is not None:
            s = round(offset_sec + w_start, 3)
            e = round(offset_sec + w_end, 3)
            words.append(
                {
                    "word": "".join(buf),
                    "start_sec": s,
                    "end_sec": e,
                    "start_ms": int(round(s * 1000)),
                    "end_ms": int(round(e * 1000)),
                }
            )
        buf = []
        w_start = None
        w_end = None

    for ch, st, en in zip(characters, starts, ends):
        if ch.isspace():
            flush()
        else:
            if w_start is None:
                w_start = float(st)
            w_end = float(en)
            buf.append(ch)
    flush()
    return words


def scale_scenes_to_duration(scenes: list[dict[str, Any]], total_duration_sec: float) -> list[dict[str, Any]]:
    """Scale scene `[start_sec, end_sec]` spans proportionally to match actual VO + tail."""
    if not scenes:
        return []
    orig_end = float(scenes[-1]["end_sec"])
    if orig_end <= 0:
        return [dict(s) for s in scenes]
    ratio = total_duration_sec / orig_end
    scaled: list[dict[str, Any]] = []
    for idx, sc in enumerate(scenes):
        copy = dict(sc)
        new_start = 0.0 if idx == 0 else scaled[-1]["end_sec"]
        new_end = total_duration_sec if idx == len(scenes) - 1 else float(sc["end_sec"]) * ratio
        copy["start_sec"] = round(new_start, 3)
        copy["end_sec"] = round(max(new_start + 0.1, new_end), 3)
        scaled.append(copy)
    return scaled


def pick_bgm_file(bgm_vibe: str | None, bgm_dir: Path) -> Path | None:
    """Pick the closest matching track in `bgm_dir` based on `audio_spec.bgm_vibe`."""
    if not bgm_dir.exists():
        return None
    candidates = sorted(
        [p for p in bgm_dir.iterdir() if p.suffix.lower() in {".wav", ".mp3", ".m4a", ".ogg"}]
    )
    if not candidates:
        return None
    vibe = (bgm_vibe or "").lower()
    keyword_map = [
        (("tick", "tension", "clock", "suspense", "dark ambient"), "ticking"),
        (("synth", "cyber", "drive", "pulse", "bass", "wave"), "synthwave"),
        (("lo-fi", "lofi", "low-fi", "calm", "clean", "closing"), "low_fi"),
    ]
    for keywords, stem_hint in keyword_map:
        if any(k in vibe for k in keywords):
            for c in candidates:
                if stem_hint in c.stem.lower():
                    return c
    return candidates[0]


async def _synthesize_edge_segment(
    text: str,
    out_mp3: Path,
    voice: str,
    rate: str,
) -> list[dict[str, Any]]:
    import edge_tts  # type: ignore

    kwargs: dict[str, Any] = {"voice": voice, "rate": rate}
    # edge-tts 7.x defaults to SentenceBoundary unless boundary="WordBoundary" is requested
    init_params = inspect.signature(edge_tts.Communicate.__init__).parameters
    if "boundary" in init_params:
        kwargs["boundary"] = "WordBoundary"

    comm = edge_tts.Communicate(text, **kwargs)
    words: list[dict[str, Any]] = []
    with out_mp3.open("wb") as audio_file:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_s = float(chunk["offset"]) / 10_000_000.0
                dur_s = float(chunk["duration"]) / 10_000_000.0
                words.append(
                    {
                        "word": str(chunk["text"]),
                        "start_sec": round(start_s, 3),
                        "end_sec": round(start_s + dur_s, 3),
                        "start_ms": int(round(start_s * 1000)),
                        "end_ms": int(round((start_s + dur_s) * 1000)),
                    }
                )
    return words


def synthesize_edge_with_pauses(
    script: str,
    out_mp3: Path,
    ffmpeg_bin: str,
    voice: str = DEFAULT_EDGE_VOICE,
    rate: str = DEFAULT_EDGE_RATE,
    pause_sec: float = PAUSE_GAP_SEC,
) -> tuple[float, list[dict[str, Any]]]:
    segments = split_script_pauses(script)
    if not segments:
        raise ValueError("voiceover_script is empty")

    with tempfile.TemporaryDirectory(prefix="deploysys_edge_") as tmp:
        tmp_dir = Path(tmp)
        all_words: list[dict[str, Any]] = []
        concat_inputs: list[Path] = []
        cursor_sec = 0.0

        for idx, seg in enumerate(segments):
            seg_mp3 = tmp_dir / f"seg_{idx:02d}.mp3"
            seg_words = asyncio.run(_synthesize_edge_segment(seg, seg_mp3, voice, rate))
            seg_dur = resolve_ffprobe_duration(seg_mp3, ffmpeg_bin)
            if not seg_words:
                seg_words = proportional_word_timestamps(seg, seg_dur, offset_sec=cursor_sec)
            else:
                for w in seg_words:
                    st = round(w["start_sec"] + cursor_sec, 3)
                    en = round(w["end_sec"] + cursor_sec, 3)
                    all_words.append(
                        {
                            "word": w["word"],
                            "start_sec": st,
                            "end_sec": en,
                            "start_ms": int(round(st * 1000)),
                            "end_ms": int(round(en * 1000)),
                        }
                    )
                seg_words = []
            all_words.extend(seg_words)
            concat_inputs.append(seg_mp3)
            cursor_sec += seg_dur

            if idx < len(segments) - 1:
                sil_mp3 = tmp_dir / f"sil_{idx:02d}.mp3"
                subprocess.run(
                    [
                        ffmpeg_bin,
                        "-y",
                        "-f",
                        "lavfi",
                        "-i",
                        "anullsrc=r=24000:cl=mono",
                        "-t",
                        f"{pause_sec:.3f}",
                        "-q:a",
                        "9",
                        "-acodec",
                        "libmp3lame",
                        str(sil_mp3),
                    ],
                    check=True,
                    capture_output=True,
                )
                concat_inputs.append(sil_mp3)
                cursor_sec += pause_sec

        if len(concat_inputs) == 1:
            shutil.copy2(concat_inputs[0], out_mp3)
        else:
            list_file = tmp_dir / "concat.txt"
            list_file.write_text(
                "\n".join(f"file '{p.as_posix()}'" for p in concat_inputs) + "\n",
                encoding="utf-8",
            )
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(list_file),
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    "128k",
                    str(out_mp3),
                ],
                check=True,
                capture_output=True,
            )

    total_vo_sec = resolve_ffprobe_duration(out_mp3, ffmpeg_bin)
    return total_vo_sec, all_words


def synthesize_elevenlabs(
    script: str,
    out_mp3: Path,
    ffmpeg_bin: str,
    voice_id: str | None = None,
    model_id: str = "eleven_multilingual_v2",
) -> tuple[float, list[dict[str, Any]]]:
    import requests

    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY environment variable is required when --tts elevenlabs")
    vid = (voice_id or os.environ.get("ELEVENLABS_VOICE_ID") or "pNInz6obpgDQGcFmaJgB").strip()
    text = re.sub(r"\s*\[pause\]\s*", " ... ", script.strip(), flags=re.IGNORECASE)

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps"
    resp = requests.post(
        url,
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
        json={
            "text": text,
            "model_id": model_id,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.15},
        },
        timeout=90,
    )
    resp.raise_for_status()
    payload = resp.json()
    audio_bytes = base64.b64decode(payload["audio_base64"])
    out_mp3.write_bytes(audio_bytes)
    dur_sec = resolve_ffprobe_duration(out_mp3, ffmpeg_bin)

    align = payload.get("alignment") or {}
    chars = align.get("characters") or []
    starts = align.get("character_start_times_seconds") or []
    ends = align.get("character_end_times_seconds") or []
    if chars and len(chars) == len(starts) == len(ends):
        words = char_alignment_to_words(chars, starts, ends)
    else:
        words = proportional_word_timestamps(clean_script_plain(script), dur_sec)
    return dur_sec, words


def synthesize_mock(script: str, out_mp3: Path, target_duration_sec: float) -> tuple[float, list[dict[str, Any]]]:
    """Generate a lightweight offline WAV (written to out_mp3 path as .wav or real WAV bytes) for smoke tests."""
    sample_rate = 24_000
    dur = max(4.0, float(target_duration_sec) - TAIL_PAD_SEC)
    n = int(dur * sample_rate)
    t = np.linspace(0.0, dur, n, endpoint=False)
    # Soft gated speech-like hum so loudness normalization and caption sync can be verified offline
    signal = 0.08 * np.sin(2.0 * np.pi * 190.0 * t) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 4.2 * t))
    pcm = np.clip(signal * 32767.0, -32768, 32767).astype("<i2")
    wav_path = out_mp3.with_suffix(".wav")
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())
    words = proportional_word_timestamps(clean_script_plain(script), dur)
    return dur, words


def align_with_faster_whisper(audio_path: Path, model_size: str = "base.en") -> list[dict[str, Any]]:
    from faster_whisper import WhisperModel  # type: ignore

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _info = model.transcribe(str(audio_path), word_timestamps=True)
    words: list[dict[str, Any]] = []
    for seg in segments:
        for w in seg.words or []:
            tok = str(w.word).strip()
            if not tok:
                continue
            st = round(float(w.start), 3)
            en = round(float(w.end), 3)
            words.append(
                {
                    "word": tok,
                    "start_sec": st,
                    "end_sec": en,
                    "start_ms": int(round(st * 1000)),
                    "end_ms": int(round(en * 1000)),
                }
            )
    return words


def build_ffmpeg_mix_command(
    ffmpeg_bin: str,
    voiceover_path: Path,
    out_audio_path: Path,
    total_duration_sec: float,
    bgm_path: Path | None,
    bgm_volume_db: float,
    sfx_events: list[tuple[Path, float]],
    target_lufs: float = TARGET_LUFS,
    sfx_gain_db: float = DEFAULT_SFX_GAIN_DB,
) -> list[str]:
    """Build deterministic ffmpeg command mixing VO (0 dB), ducked BGM, timed SFX, and -14 LUFS loudnorm."""
    cmd: list[str] = [ffmpeg_bin, "-y", "-i", str(voiceover_path)]
    filter_parts: list[str] = [
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=pad_dur={TAIL_PAD_SEC:.3f},atrim=0:{total_duration_sec:.3f},volume=0dB[vo]"
    ]
    mix_labels: list[str] = ["[vo]"]
    input_idx = 1

    if bgm_path and bgm_path.exists():
        cmd.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
        fade_out_start = max(0.0, total_duration_sec - 0.6)
        filter_parts.append(
            f"[{input_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"atrim=0:{total_duration_sec:.3f},volume={bgm_volume_db:.1f}dB,"
            f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_start:.3f}:d=0.6[bgm]"
        )
        mix_labels.append("[bgm]")
        input_idx += 1

    for idx, (sfx_path, start_sec) in enumerate(sfx_events):
        cmd.extend(["-i", str(sfx_path)])
        delay_ms = max(0, int(round(start_sec * 1000)))
        lbl = f"[sfx{idx}]"
        filter_parts.append(
            f"[{input_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"volume={sfx_gain_db:.1f}dB,adelay={delay_ms}|{delay_ms}[s{idx}_d];"
            f"[s{idx}_d]atrim=0:{total_duration_sec:.3f}{lbl}"
        )
        mix_labels.append(lbl)
        input_idx += 1

    n_inputs = len(mix_labels)
    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={n_inputs}:duration=first:normalize=0:dropout_transition=0,"
        f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=11[outa]"
    )

    cmd.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[outa]",
            "-t",
            f"{total_duration_sec:.3f}",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(out_audio_path),
        ]
    )
    return cmd


def collect_sfx_events(scaled_scenes: list[dict[str, Any]], sfx_dir: Path) -> list[tuple[Path, float]]:
    events: list[tuple[Path, float]] = []
    if not sfx_dir.exists():
        return events
    for sc in scaled_scenes:
        sfx_name = str(sc.get("sfx", "")).strip().lower()
        if not sfx_name:
            continue
        wav_path = sfx_dir / f"{sfx_name}.wav"
        if wav_path.exists():
            events.append((wav_path, float(sc["start_sec"])))
    return events


def load_reel(input_path: Path, reel_id: str | None = None, index: int = 0) -> dict[str, Any]:
    data = json.loads(input_path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data
    if not isinstance(data, list) or not data:
        raise ValueError(f"Expected non-empty JSON array or object in {input_path}")
    if reel_id:
        for item in data:
            if item.get("id") == reel_id:
                return item
        raise ValueError(f"Reel id '{reel_id}' not found in {input_path}")
    return data[index]


def resolve_auto_tts_provider() -> str:
    """Pick best available free TTS provider with zero API keys."""
    try:
        import edge_tts  # noqa: F401
        return "edge"
    except ImportError:
        pass
    try:
        import pyttsx3  # noqa: F401
        return "pyttsx3"
    except ImportError:
        return "mock"


def _read_wav_mono_float(path: Path, target_sr: int = 48_000) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        sw = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if sw == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {sw}")
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    if sr != target_sr and data.size > 1:
        new_len = max(1, int(round(data.size * (target_sr / float(sr)))))
        x_old = np.linspace(0.0, 1.0, data.size, endpoint=False)
        x_new = np.linspace(0.0, 1.0, new_len, endpoint=False)
        data = np.interp(x_new, x_old, data).astype(np.float32)
    return data


def _read_wav_stereo_float(path: Path, target_sr: int = 48_000) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if nch == 1:
        stereo = np.stack([data, data], axis=1)
    else:
        stereo = data.reshape(-1, nch)[:, :2]
    if sr != target_sr and stereo.shape[0] > 1:
        new_len = max(1, int(round(stereo.shape[0] * (target_sr / float(sr)))))
        x_old = np.linspace(0.0, 1.0, stereo.shape[0], endpoint=False)
        x_new = np.linspace(0.0, 1.0, new_len, endpoint=False)
        l = np.interp(x_new, x_old, stereo[:, 0])
        r = np.interp(x_new, x_old, stereo[:, 1])
        stereo = np.stack([l, r], axis=1).astype(np.float32)
    return stereo


def _write_wav_stereo_48k(path: Path, stereo: np.ndarray, sample_rate: int = 48_000) -> None:
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def speech_rate_to_wpm(speech_rate: str | None) -> int:
    if not speech_rate:
        return DEFAULT_PYTTSX3_BASE_WPM
    m = re.fullmatch(r"(\d+(?:\.\d+)?)x", speech_rate.strip(), flags=re.IGNORECASE)
    if m:
        return max(150, min(240, int(round(DEFAULT_PYTTSX3_BASE_WPM * float(m.group(1))))))
    return DEFAULT_PYTTSX3_BASE_WPM


def synthesize_pyttsx3_with_pauses(
    script: str,
    out_wav: Path,
    voice_hint: str = DEFAULT_PYTTSX3_VOICE,
    rate_wpm: int = DEFAULT_PYTTSX3_BASE_WPM,
    pause_sec: float = PAUSE_GAP_SEC,
) -> tuple[float, list[dict[str, Any]]]:
    """Synthesize offline voiceover using installed system voices via pyttsx3 (zero API key)."""
    import pyttsx3  # type: ignore

    segments = split_script_pauses(script)
    if not segments:
        raise ValueError("voiceover_script is empty")

    with tempfile.TemporaryDirectory(prefix="deploysys_sapi_") as tmp:
        tmp_dir = Path(tmp)
        seg_paths: list[Path] = []
        engine = pyttsx3.init()
        engine.setProperty("rate", rate_wpm)
        hint = (voice_hint or "").strip().lower()
        if hint:
            for v in engine.getProperty("voices") or []:
                if hint in (v.name or "").lower() or hint in (v.id or "").lower():
                    engine.setProperty("voice", v.id)
                    break

        # Queue every segment before calling runAndWait() once to avoid Windows SAPI5 hang quirks
        for idx, seg in enumerate(segments):
            seg_wav = tmp_dir / f"seg_{idx:02d}.wav"
            engine.save_to_file(seg, str(seg_wav))
            seg_paths.append(seg_wav)
        engine.runAndWait()
        engine.stop()

        target_sr = 24_000
        pieces: list[np.ndarray] = []
        all_words: list[dict[str, Any]] = []
        cursor_sec = 0.0
        silence = np.zeros(int(round(pause_sec * target_sr)), dtype=np.float32)

        for idx, (seg, seg_wav) in enumerate(zip(segments, seg_paths)):
            samples = _read_wav_mono_float(seg_wav, target_sr=target_sr)
            seg_dur = samples.size / float(target_sr)
            all_words.extend(proportional_word_timestamps(seg, seg_dur, offset_sec=cursor_sec))
            pieces.append(samples)
            cursor_sec += seg_dur
            if idx < len(segments) - 1:
                pieces.append(silence)
                cursor_sec += pause_sec

        merged = np.concatenate(pieces) if pieces else np.zeros(1, dtype=np.float32)
        pcm = np.clip(merged * 32767.0, -32768, 32767).astype("<i2")
        with wave.open(str(out_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(target_sr)
            wf.writeframes(pcm.tobytes())
        return merged.size / float(target_sr), all_words


def mix_audio_numpy_fallback(
    voiceover_wav: Path,
    out_wav: Path,
    total_duration_sec: float,
    bgm_path: Path | None,
    bgm_volume_db: float,
    sfx_events: list[tuple[Path, float]],
    target_lufs: float = TARGET_LUFS,
    sfx_gain_db: float = DEFAULT_SFX_GAIN_DB,
) -> None:
    """Pure-numpy stereo WAV mixer fallback when ffmpeg is not yet installed."""
    sr = 48_000
    total_samples = max(1, int(round(total_duration_sec * sr)))
    mix = np.zeros((total_samples, 2), dtype=np.float32)

    vo = _read_wav_stereo_float(voiceover_wav, target_sr=sr)
    vo_len = min(total_samples, vo.shape[0])
    mix[:vo_len] += vo[:vo_len]

    if bgm_path and bgm_path.exists() and bgm_path.suffix.lower() == ".wav":
        bgm_src = _read_wav_stereo_float(bgm_path, target_sr=sr)
        if bgm_src.shape[0] > 0:
            reps = (total_samples + bgm_src.shape[0] - 1) // bgm_src.shape[0]
            bgm = np.tile(bgm_src, (reps, 1))[:total_samples].copy()
            gain = 10.0 ** (bgm_volume_db / 20.0)
            bgm *= gain
            fade_in = min(total_samples, int(0.4 * sr))
            fade_out = min(total_samples, int(0.6 * sr))
            bgm[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)[:, None]
            bgm[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)[:, None]
            mix += bgm

    sfx_gain = 10.0 ** (sfx_gain_db / 20.0)
    for sfx_path, start_sec in sfx_events:
        if not sfx_path.exists() or sfx_path.suffix.lower() != ".wav":
            continue
        sfx = _read_wav_stereo_float(sfx_path, target_sr=sr) * sfx_gain
        start_i = max(0, int(round(start_sec * sr)))
        if start_i >= total_samples:
            continue
        end_i = min(total_samples, start_i + sfx.shape[0])
        mix[start_i:end_i] += sfx[: end_i - start_i]

    # Normalize active RMS toward target loudness (-14 LUFS approx) with soft peak cap
    rms = float(np.sqrt(np.mean(mix ** 2)))
    if rms > 1e-6:
        target_rms = 10.0 ** (target_lufs / 20.0)
        scale = min(target_rms / rms, 0.92 / max(1e-6, float(np.max(np.abs(mix)))))
        mix = np.tanh(mix * scale * 1.05) * 0.94

    _write_wav_stereo_48k(out_wav, mix, sample_rate=sr)


def run_audio_pipeline(
    reel: dict[str, Any],
    out_dir: Path,
    *,
    tts_provider: str = "auto",
    edge_voice: str = DEFAULT_EDGE_VOICE,
    edge_rate_override: str | None = None,
    pyttsx3_voice: str = DEFAULT_PYTTSX3_VOICE,
    elevenlabs_voice_id: str | None = None,
    align_mode: str = "auto",
    whisper_model: str = "base.en",
    bgm_dir: Path = DEFAULT_BGM_DIR,
    sfx_dir: Path = DEFAULT_SFX_DIR,
    target_lufs: float = TARGET_LUFS,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    if tts_provider == "auto":
        tts_provider = resolve_auto_tts_provider()
    audio_spec = reel.get("audio_spec") or {}
    bgm_volume_db = float(audio_spec.get("bgm_volume_db", DEFAULT_BGM_VOLUME_DB))
    rate = speech_rate_to_edge_percent(audio_spec.get("speech_rate"), edge_rate_override)

    raw_vo_path = out_dir / "voiceover.mp3"
    ffmpeg_bin: str | None = None
    if tts_provider in {"edge", "elevenlabs"}:
        ffmpeg_bin = resolve_ffmpeg()
    else:
        try:
            ffmpeg_bin = resolve_ffmpeg()
        except RuntimeError:
            ffmpeg_bin = None

    if tts_provider == "edge":
        assert ffmpeg_bin is not None
        vo_dur, words = synthesize_edge_with_pauses(
            reel["voiceover_script"], raw_vo_path, ffmpeg_bin, voice=edge_voice, rate=rate
        )
        active_voice = edge_voice
        active_rate = rate
    elif tts_provider == "pyttsx3":
        raw_vo_path = out_dir / "voiceover.wav"
        wpm = speech_rate_to_wpm(audio_spec.get("speech_rate"))
        vo_dur, words = synthesize_pyttsx3_with_pauses(
            reel["voiceover_script"], raw_vo_path, voice_hint=pyttsx3_voice, rate_wpm=wpm
        )
        active_voice = f"pyttsx3:{pyttsx3_voice}"
        active_rate = f"{wpm}wpm"
    elif tts_provider == "elevenlabs":
        assert ffmpeg_bin is not None
        vo_dur, words = synthesize_elevenlabs(
            reel["voiceover_script"], raw_vo_path, ffmpeg_bin, voice_id=elevenlabs_voice_id
        )
        active_voice = elevenlabs_voice_id or "env:ELEVENLABS_VOICE_ID"
        active_rate = str(audio_spec.get("speech_rate", "1.0x"))
    elif tts_provider == "mock":
        vo_dur, words = synthesize_mock(
            reel["voiceover_script"], raw_vo_path, float(reel.get("target_duration_sec", 35))
        )
        raw_vo_path = raw_vo_path.with_suffix(".wav")
        active_voice = "mock"
        active_rate = "mock"
    else:
        raise ValueError(f"Unsupported TTS provider: {tts_provider}")

    if align_mode == "faster-whisper" and tts_provider != "mock":
        words = align_with_faster_whisper(raw_vo_path, model_size=whisper_model)

    total_duration_sec = round(vo_dur + TAIL_PAD_SEC, 3)
    scaled_scenes = scale_scenes_to_duration(reel.get("scenes") or [], total_duration_sec)
    bgm_path = pick_bgm_file(audio_spec.get("bgm_vibe"), bgm_dir)
    sfx_events = collect_sfx_events(scaled_scenes, sfx_dir)

    if ffmpeg_bin is not None:
        final_audio_path = out_dir / "audio_final.mp3"
        mix_cmd = build_ffmpeg_mix_command(
            ffmpeg_bin, raw_vo_path, final_audio_path, total_duration_sec, bgm_path, bgm_volume_db, sfx_events, target_lufs
        )
        subprocess.run(mix_cmd, check=True, capture_output=True)
        mixer_used = "ffmpeg"
    else:
        final_audio_path = out_dir / "audio_final.wav"
        mix_audio_numpy_fallback(
            raw_vo_path, final_audio_path, total_duration_sec, bgm_path, bgm_volume_db, sfx_events, target_lufs
        )
        mixer_used = "numpy-wav"

    metadata = {
        "id": reel["id"],
        "tts_provider": tts_provider,
        "mixer": mixer_used,
        "voice": active_voice,
        "speech_rate": active_rate,
        "voiceover_duration_sec": round(vo_dur, 3),
        "tail_pad_sec": TAIL_PAD_SEC,
        "total_duration_sec": total_duration_sec,
        "target_duration_sec": float(reel.get("target_duration_sec", total_duration_sec)),
        "loudness_target_lufs": target_lufs,
        "bgm_file": bgm_path.name if bgm_path else None,
        "bgm_volume_db": bgm_volume_db,
        "sfx_events": [{"sfx": p.stem, "start_sec": round(ts, 3)} for p, ts in sfx_events],
        "audio_file": final_audio_path.name,
        "words": words,
        "scaled_scenes": scaled_scenes,
    }
    captions_path = out_dir / "captions.json"
    captions_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return metadata


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate voiceover, word captions, and -14 LUFS mixed audio for a @deploy.sys Reel")
    parser.add_argument("--input", required=True, type=Path, help="Path to Reel JSON object or array")
    parser.add_argument("--id", dest="reel_id", default=None, help="Reel id when input is an array")
    parser.add_argument("--index", type=int, default=0, help="Array index when --id is omitted")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory for audio + captions.json")
    parser.add_argument("--tts", choices=["auto", "edge", "pyttsx3", "elevenlabs", "mock"], default="auto")
    parser.add_argument("--edge-voice", default=DEFAULT_EDGE_VOICE)
    parser.add_argument("--edge-rate", default=None, help="Override edge-tts rate (e.g. +10%)")
    parser.add_argument("--pyttsx3-voice", default=DEFAULT_PYTTSX3_VOICE, help="Substring match for system voice (e.g. david, zira)")
    parser.add_argument("--elevenlabs-voice-id", default=None)
    parser.add_argument("--align", choices=["auto", "faster-whisper"], default="auto")
    parser.add_argument("--whisper-model", default="base.en")
    parser.add_argument("--bgm-dir", type=Path, default=DEFAULT_BGM_DIR)
    parser.add_argument("--sfx-dir", type=Path, default=DEFAULT_SFX_DIR)
    parser.add_argument("--target-lufs", type=float, default=TARGET_LUFS)
    args = parser.parse_args()

    reel = load_reel(args.input, args.reel_id, args.index)
    meta = run_audio_pipeline(
        reel,
        args.out_dir,
        tts_provider=args.tts,
        edge_voice=args.edge_voice,
        edge_rate_override=args.edge_rate,
        pyttsx3_voice=args.pyttsx3_voice,
        elevenlabs_voice_id=args.elevenlabs_voice_id,
        align_mode=args.align,
        whisper_model=args.whisper_model,
        bgm_dir=args.bgm_dir,
        sfx_dir=args.sfx_dir,
        target_lufs=args.target_lufs,
    )
    print(
        f"OK audio [{meta['id']}] provider={meta['tts_provider']} mixer={meta['mixer']} "
        f"vo={meta['voiceover_duration_sec']}s total={meta['total_duration_sec']}s "
        f"words={len(meta['words'])} sfx={len(meta['sfx_events'])} -> {args.out_dir / meta['audio_file']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
