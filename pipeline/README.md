# `@deploy.sys` Automated JSON-to-Reel Pipeline

Converts `@deploy.sys` Reel JSON arrays (including `../content/reels_30_day_plan/day_01.json` through `day_30.json`) into finished **1080×1920 (9:16), 60fps H.264/AAC MP4** Instagram Reels with:

- Free local-first TTS by default (`--tts auto`): uses installed offline system voices via `pyttsx3` (**Microsoft David / Zira**) right now with zero API keys or downloads, and automatically upgrades to free neural `edge-tts` (`en-US-AndrewNeural` at `+10%`) once installed (`elevenlabs` is strictly optional)
- Word-level timestamps (`edge-tts` `WordBoundary`, ElevenLabs `/with-timestamps`, or optional `faster-whisper`)
- Audio mix: VO at `0 dB`, looped BGM ducked to `audio_spec.bgm_volume_db` (default `-24 dB`), timed SFX aligned to each scene's `start_sec`, normalized to **`-14 LUFS`**
- Modular Remotion React+TypeScript scenes (`kinetic_hook`, `diagram_animation`, `terminal_demo`, `code_diff`, `split_comparison`, `cta_loop`) + optional Charmbracelet `vhs` `.tape` generation/embedding
- Instagram safe-zone word-by-word captions (`y=15%..72%`, `120px` right padding)
- Companion `day-XX-captions.txt` export for scheduling

## Folder Structure

```text
pipeline/
├── package.json
├── tsconfig.json
├── remotion.config.ts
├── requirements.txt
├── assets/
│   ├── bgm/                      # minimal_dark_synthwave.wav, subtle_ticking_tension.wav, low_fi_tech_pulse.wav
│   └── sfx/                      # whoosh.wav, keystroke_burst.wav, error_buzz.wav, glitch_hit.wav, success_chime.wav, bass_drop.wav
├── python/
│   ├── generate_assets.py        # Synthesizes royalty-free starter BGM & SFX WAVs offline
│   ├── generate_audio.py         # TTS, pause handling, word alignment, ffmpeg mix, -14 LUFS loudnorm
│   └── generate_vhs_tape.py      # Generates dark 1080px JetBrains Mono VHS `.tape` files
├── scripts/
│   └── render-day.mjs            # Batch CLI runner + companion captions.txt export
├── src/
│   ├── index.ts
│   ├── Root.tsx                  # Dynamic duration = audio_duration_sec + 0.4s at 60fps
│   ├── theme.ts                  # Palette & Instagram 9:16 safe-zone constants
│   ├── types.ts
│   ├── ReelComposition.tsx
│   └── components/
│       ├── DotGridBackground.tsx
│       ├── WordCaptions.tsx
│       ├── SceneRouter.tsx
│       ├── KineticHookScene.tsx
│       ├── DiagramAnimationScene.tsx
│       ├── TerminalDemoScene.tsx
│       ├── CodeDiffScene.tsx
│       ├── SplitComparisonScene.tsx
│       └── CtaLoopScene.tsx
└── tests/
    └── test_pipeline_python.py
```

## Setup & Installation

Run from `pipeline/`:

```powershell
# 1. Install Node.js / Remotion dependencies (requires Node 20+)
npm install

# 2. Install Python dependencies (includes bundled ffmpeg via imageio-ffmpeg)
python -m pip install -r requirements.txt

# 3. Optional: install faster-whisper for local Whisper word alignment
# python -m pip install faster-whisper

# 4. Optional: install Charmbracelet VHS for real terminal MP4 recording
# winget install charmbracelet.vhs   # or: brew install vhs

# 5. Regenerate starter BGM & SFX WAV assets (already generated in repo)
python python/generate_assets.py
```

## Test Run (Single Reel)

```powershell
# Render only the first Reel from Day 1 (edge-tts + Remotion 1080x1920 60fps)
node scripts/render-day.mjs --input ../content/reels_30_day_plan/day_01.json --out ./output/day-01-sample/ --limit 1
# (On PowerShell 5.1, quote '--' if using npm run: npm run render-day '--' --input ...)
```

## Full Day Batch (5 Reels + Captions File)

```powershell
node scripts/render-day.mjs --input ../content/reels_30_day_plan/day_01.json --out ./output/day-01/
```

Outputs:
- `./output/day-01/<id>.mp4` (5 finished 1080×1920 60fps MP4 files)
- `./output/day-01/day-01-captions.txt` (filename, recommended post time, caption, and hashtags)

## Optional Flags

- **Force offline system voice (zero API key, zero network):** `--tts pyttsx3` (uses Microsoft David by default; pass `--pyttsx3-voice zira` directly to `generate_audio.py` for Zira)
- **Free neural voice (no API key, requires `edge-tts`):** `--tts edge`
- **Optional ElevenLabs TTS:** set `ELEVENLABS_API_KEY` (and optional `ELEVENLABS_VOICE_ID`) and pass `--tts elevenlabs`
- **Whisper alignment:** `--align faster-whisper`
- **VHS terminal recording:** `--use-vhs` (auto-writes `.tape`, embeds MP4 if `vhs` is on `PATH`; falls back smoothly to `TerminalDemoScene`)
- **Offline dry-run (no network/Chromium):** `--tts mock --skip-render`
- **Preview in Remotion Studio:** `npm run studio`
