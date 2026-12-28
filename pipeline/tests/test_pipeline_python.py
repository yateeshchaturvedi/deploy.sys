"""Offline verification tests for the @deploy.sys Python audio, VHS, and asset pipeline."""

from __future__ import annotations

import json
import sys
import wave
from pathlib import Path

import numpy as np

PIPELINE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PIPELINE_ROOT.parent
sys.path.insert(0, str(PIPELINE_ROOT / "python"))

import generate_assets
import generate_audio
import generate_vhs_tape


def test_generate_assets_creates_all_sfx_and_bgm(tmp_path: Path, monkeypatch) -> None:
    bgm_dir = tmp_path / "bgm"
    sfx_dir = tmp_path / "sfx"
    monkeypatch.setattr(generate_assets, "BGM_DIR", bgm_dir)
    monkeypatch.setattr(generate_assets, "SFX_DIR", sfx_dir)

    res = generate_assets.generate_all()
    assert len(res["sfx"]) == 6
    assert len(res["bgm"]) == 3

    expected_sfx = {f"{name}.wav" for name in generate_audio.SUPPORTED_SFX}
    assert {p.name for p in res["sfx"]} == expected_sfx

    for wav_path in res["sfx"] + res["bgm"]:
        with wave.open(str(wav_path), "rb") as wf:
            assert wf.getnchannels() == 2
            assert wf.getframerate() == 48_000
            frames = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2")
            assert frames.size > 0
            assert np.max(np.abs(frames)) > 100


def test_audio_helpers_and_ffmpeg_mix_command() -> None:
    assert generate_audio.speech_rate_to_edge_percent("1.1x") == "+10%"
    assert generate_audio.speech_rate_to_edge_percent("0.9x") == "-10%"
    assert generate_audio.speech_rate_to_edge_percent("1.1x", "+15%") == "+15%"

    parts = generate_audio.split_script_pauses("First line. [pause] Second line! [PAUSE] Third.")
    assert parts == ["First line.", "Second line!", "Third."]

    words = generate_audio.char_alignment_to_words(
        list("hello world"),
        [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
        [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1],
    )
    assert [w["word"] for w in words] == ["hello", "world"]
    assert words[0]["start_ms"] == 0 and words[1]["end_ms"] == 1100

    cmd = generate_audio.build_ffmpeg_mix_command(
        ffmpeg_bin="ffmpeg",
        voiceover_path=Path("vo.mp3"),
        out_audio_path=Path("out.mp3"),
        total_duration_sec=35.4,
        bgm_path=PIPELINE_ROOT / "assets" / "bgm" / "minimal_dark_synthwave.wav",
        bgm_volume_db=-24.0,
        sfx_events=[(PIPELINE_ROOT / "assets" / "sfx" / "whoosh.wav", 3.2)],
        target_lufs=-14.0,
    )
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "volume=0dB[vo]" in fc
    assert "volume=-24.0dB" in fc
    assert "adelay=3200|3200" in fc
    assert "loudnorm=I=-14.0:TP=-1.5:LRA=11" in fc


def test_scale_scenes_matches_dynamic_duration() -> None:
    scenes = [
        {"start_sec": 0, "end_sec": 3, "visual_type": "kinetic_hook", "sfx": "bass_drop"},
        {"start_sec": 3, "end_sec": 10, "visual_type": "cta_loop", "sfx": "whoosh"},
    ]
    scaled = generate_audio.scale_scenes_to_duration(scenes, 12.4)
    assert scaled[0]["start_sec"] == 0.0
    assert scaled[-1]["end_sec"] == 12.4
    assert scaled[0]["end_sec"] == scaled[1]["start_sec"]


def test_mock_audio_pipeline_on_day01_reel(tmp_path: Path) -> None:
    day1 = json.loads((REPO_ROOT / "content" / "reels_30_day_plan" / "day_01.json").read_text(encoding="utf-8"))
    reel = day1[0]
    meta = generate_audio.run_audio_pipeline(reel, tmp_path / "r1", tts_provider="mock")
    assert meta["id"] == reel["id"]
    assert meta["loudness_target_lufs"] == -14.0
    assert len(meta["words"]) >= 85
    assert abs(meta["total_duration_sec"] - (meta["voiceover_duration_sec"] + 0.4)) < 0.01
    assert (tmp_path / "r1" / "captions.json").exists()
    assert (tmp_path / "r1" / meta["audio_file"]).exists()


def test_vhs_tape_generation_on_day01_slot3() -> None:
    day1 = json.loads((REPO_ROOT / "content" / "reels_30_day_plan" / "day_01.json").read_text(encoding="utf-8"))
    slot3 = day1[2]
    tape = generate_vhs_tape.build_vhs_tape(slot3, "out/test.mp4")
    assert 'Output "out/test.mp4"' in tape
    assert 'Set FontFamily "JetBrains Mono"' in tape
    assert "Set Width 1080" in tape
    assert "Set Framerate 60" in tape
    assert 'Type "' in tape
    for entry in slot3["terminal_vhs_commands"]:
        assert entry["cmd"].replace('"', '\\"') in tape


def test_all_150_reels_assets_and_sfx_are_covered() -> None:
    all_reels = json.loads(
        (REPO_ROOT / "content" / "reels_30_day_plan" / "all_150_reels.json").read_text(encoding="utf-8")
    )
    assert len(all_reels) == 150
    for reel in all_reels:
        bgm = generate_audio.pick_bgm_file(reel["audio_spec"]["bgm_vibe"], generate_audio.DEFAULT_BGM_DIR)
        assert bgm is not None and bgm.exists(), f"Missing BGM for {reel['id']}"
        for sc in reel["scenes"]:
            sfx_path = generate_audio.DEFAULT_SFX_DIR / f"{sc['sfx']}.wav"
            assert sfx_path.exists(), f"Missing SFX {sc['sfx']}.wav for {reel['id']}"


def test_auto_tts_and_numpy_fallback_mixer(tmp_path: Path) -> None:
    provider = generate_audio.resolve_auto_tts_provider()
    assert provider in {"edge", "pyttsx3", "mock"}
    assert generate_audio.speech_rate_to_wpm("1.1x") == 209

    # Build a 2-second mono WAV VO and verify stereo mixed WAV output without ffmpeg
    vo_wav = tmp_path / "vo.wav"
    sr = 24_000
    t = np.linspace(0.0, 2.0, sr * 2, endpoint=False)
    pcm = (0.2 * np.sin(2.0 * np.pi * 220.0 * t) * 32767.0).astype("<i2")
    with wave.open(str(vo_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    out_wav = tmp_path / "mixed.wav"
    generate_audio.mix_audio_numpy_fallback(
        vo_wav,
        out_wav,
        2.4,
        generate_audio.DEFAULT_BGM_DIR / "minimal_dark_synthwave.wav",
        -24.0,
        [(generate_audio.DEFAULT_SFX_DIR / "bass_drop.wav", 0.0)],
        target_lufs=-14.0,
    )
    with wave.open(str(out_wav), "rb") as wf:
        assert wf.getnchannels() == 2
        assert wf.getframerate() == 48_000
        assert abs((wf.getnframes() / 48_000.0) - 2.4) < 0.01
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2")
        assert np.max(np.abs(data)) > 1000
