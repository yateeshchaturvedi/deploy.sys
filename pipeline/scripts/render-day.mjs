#!/usr/bin/env node
/**
 * Batch CLI runner for `@deploy.sys` Reel rendering.
 *
 * Usage:
 *   npm run render-day -- --input ../content/reels_30_day_plan/day_01.json --out ./output/day-01/
 *   npm run render-day -- --input ./scripts/day-01.json --out ./output/day-01/ --limit 1
 */

import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PIPELINE_ROOT = path.resolve(__dirname, '..');

function parseArgs(argv) {
  const opts = {
    input: null,
    out: null,
    limit: null,
    id: null,
    tts: 'auto',
    align: 'auto',
    useVhs: false,
    skipAudio: false,
    skipRender: false,
    python: process.env.PYTHON_BIN || 'python',
    concurrency: null,
    keepWork: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) {
        throw new Error(`Missing value for ${arg}`);
      }
      i += 1;
      return argv[i];
    };
    switch (arg) {
      case '--input':
      case '-i':
        opts.input = next();
        break;
      case '--out':
      case '-o':
        opts.out = next();
        break;
      case '--limit':
        opts.limit = Number.parseInt(next(), 10);
        break;
      case '--id':
        opts.id = next();
        break;
      case '--tts':
        opts.tts = next();
        break;
      case '--align':
        opts.align = next();
        break;
      case '--use-vhs':
        opts.useVhs = true;
        break;
      case '--skip-audio':
        opts.skipAudio = true;
        break;
      case '--skip-render':
        opts.skipRender = true;
        break;
      case '--python':
        opts.python = next();
        break;
      case '--concurrency':
        opts.concurrency = next();
        break;
      case '--keep-work':
        opts.keepWork = true;
        break;
      case '--help':
      case '-h':
        printHelp();
        process.exit(0);
      default:
        throw new Error(`Unknown flag: ${arg}`);
    }
  }

  if (!opts.input || !opts.out) {
    printHelp();
    throw new Error('Both --input and --out are required.');
  }
  return opts;
}

function printHelp() {
  console.log(`
@deploy.sys Batch Reel Renderer

Options:
  --input, -i <path>      Path to day JSON array (or single Reel object)
  --out, -o <dir>         Output directory for MP4s and companion captions.txt
  --limit <n>             Render only the first N Reels (great for 1-reel smoke tests)
  --id <reel-id>          Render only a single Reel matching id
  --tts <provider>        auto (default: free edge-tts -> local pyttsx3) | edge | pyttsx3 | elevenlabs | mock
  --align <mode>          auto (default) | faster-whisper
  --use-vhs               Generate Charmbracelet VHS .tape (and MP4 if vhs is installed)
  --skip-audio            Skip Python audio/caption generation (reuse existing _work files)
  --skip-render           Generate audio, captions, VHS tape, and props JSON without invoking Remotion
  --python <bin>          Python executable (default: python or $PYTHON_BIN)
  --concurrency <n>       Optional Remotion render concurrency
  --keep-work             Keep _work intermediate folder (default: true when --skip-render)
`);
}

function runCommand(cmd, args, label) {
  console.log(`\n> [${label}] ${cmd} ${args.join(' ')}`);
  const res = spawnSync(cmd, args, {
    cwd: PIPELINE_ROOT,
    stdio: 'inherit',
    shell: process.platform === 'win32' && (cmd === 'npx' || cmd.endsWith('.cmd')),
  });
  if (res.error) {
    throw new Error(`${label} failed to spawn: ${res.error.message}`);
  }
  if (res.status !== 0) {
    throw new Error(`${label} exited with code ${res.status}`);
  }
}

function buildCaptionsText(reels, inputFileName) {
  const header = [
    `# @deploy.sys Scheduled Captions — ${inputFileName}`,
    `# Total Reels: ${reels.length}`,
    '',
  ];
  const blocks = reels.map((reel, idx) => {
    const fileName = `${reel.id}.mp4`;
    const postTime = reel.recommended_post_time || 'TBD';
    const slotLabel = reel.slot ? `Slot ${reel.slot} (${reel.format_archetype || 'reel'})` : `Reel ${idx + 1}`;
    const rawCaption = (reel.instagram_caption || '').trim();
    const reelUrl = `https://devopstick.cloudplatformlabs.dev/reel/${reel.id}`;
    const captionWithLink = rawCaption.includes(reelUrl)
      ? rawCaption
      : `${rawCaption}\n\nFull deep-dive & code breakdown:\n${reelUrl}`.trim();
    return [
      `================================================================`,
      `FILE: ${fileName}`,
      `SLOT: ${slotLabel}`,
      `RECOMMENDED POST TIME: ${postTime}`,
      `PILLAR: ${reel.pillar || 'DEVOPS'}`,
      `----------------------------------------------------------------`,
      captionWithLink,
      '',
      (reel.hashtags || '').trim(),
      '',
    ].join('\n');
  });
  return header.concat(blocks).join('\n');
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  const inputPath = path.resolve(process.cwd(), opts.input);
  const outDir = path.resolve(process.cwd(), opts.out);
  const workRoot = path.join(outDir, '_work');

  if (!fs.existsSync(inputPath)) {
    throw new Error(`Input JSON not found: ${inputPath}`);
  }

  const parsed = JSON.parse(fs.readFileSync(inputPath, 'utf-8'));
  let reels = Array.isArray(parsed) ? parsed : [parsed];
  if (opts.id) {
    reels = reels.filter((r) => r.id === opts.id);
    if (!reels.length) {
      throw new Error(`No Reel with id "${opts.id}" found in ${inputPath}`);
    }
  }
  if (opts.limit && opts.limit > 0) {
    reels = reels.slice(0, opts.limit);
  }

  fs.mkdirSync(outDir, { recursive: true });
  fs.mkdirSync(workRoot, { recursive: true });

  const inputBase = path.basename(inputPath, path.extname(inputPath)).replaceAll('_', '-');
  const captionsTxtPath = path.join(outDir, `${inputBase}-captions.txt`);
  fs.writeFileSync(captionsTxtPath, buildCaptionsText(reels, path.basename(inputPath)), 'utf-8');
  console.log(`Wrote companion captions -> ${captionsTxtPath}`);

  const remotionBin = process.platform === 'win32'
    ? path.join(PIPELINE_ROOT, 'node_modules', '.bin', 'remotion.cmd')
    : path.join(PIPELINE_ROOT, 'node_modules', '.bin', 'remotion');

  for (let i = 0; i < reels.length; i += 1) {
    const reel = reels[i];
    const reelDir = path.join(workRoot, reel.id);
    const publicDir = path.join(reelDir, 'public');
    fs.mkdirSync(publicDir, { recursive: true });

    console.log(`\n=== [${i + 1}/${reels.length}] ${reel.id} ===`);

    // 1. Audio + word-level timestamps + -14 LUFS mix
    const captionsJsonPath = path.join(reelDir, 'captions.json');
    if (!opts.skipAudio) {
      const audioArgs = [
        path.join('python', 'generate_audio.py'),
        '--input',
        inputPath,
        '--id',
        reel.id,
        '--out-dir',
        reelDir,
        '--tts',
        opts.tts,
        '--align',
        opts.align,
      ];
      runCommand(opts.python, audioArgs, `audio:${reel.id}`);
    }
    if (!fs.existsSync(captionsJsonPath)) {
      throw new Error(`Missing captions.json for ${reel.id} at ${captionsJsonPath}`);
    }

    const audioMeta = JSON.parse(fs.readFileSync(captionsJsonPath, 'utf-8'));
    let audioFileName = null;
    if (audioMeta.audio_file) {
      const srcAudio = path.join(reelDir, audioMeta.audio_file);
      if (fs.existsSync(srcAudio)) {
        fs.copyFileSync(srcAudio, path.join(publicDir, audioMeta.audio_file));
        audioFileName = audioMeta.audio_file;
      }
    }

    // 2. Optional VHS terminal tape & recording
    let vhsVideoFileName = null;
    if (opts.useVhs && Array.isArray(reel.terminal_vhs_commands) && reel.terminal_vhs_commands.length > 0) {
      const tapePath = path.join(reelDir, `${reel.id}.tape`);
      const vhsMp4Path = path.join(publicDir, 'terminal_vhs.mp4');
      runCommand(
        opts.python,
        [
          path.join('python', 'generate_vhs_tape.py'),
          '--input',
          inputPath,
          '--id',
          reel.id,
          '--out-tape',
          tapePath,
          '--out-mp4',
          vhsMp4Path,
          '--run',
        ],
        `vhs:${reel.id}`,
      );
      if (fs.existsSync(vhsMp4Path)) {
        vhsVideoFileName = 'terminal_vhs.mp4';
      }
    }

    // 3. Stage Remotion composition props
    const props = {
      reel,
      words: audioMeta.words || [],
      scaledScenes: audioMeta.scaled_scenes || reel.scenes || [],
      durationInSeconds: Number(audioMeta.total_duration_sec || reel.target_duration_sec || 35),
      audioFileName,
      vhsVideoFileName,
    };
    const propsPath = path.join(reelDir, 'props.json');
    fs.writeFileSync(propsPath, JSON.stringify(props, null, 2) + '\n', 'utf-8');

    // 4. Render 1080x1920 60fps MP4 with Remotion
    if (!opts.skipRender) {
      const outMp4 = path.join(outDir, `${reel.id}.mp4`);
      const useLocalBin = fs.existsSync(remotionBin);
      const bin = useLocalBin ? remotionBin : 'npx';
      const renderArgs = useLocalBin ? [] : ['remotion'];
      renderArgs.push(
        'render',
        'src/index.ts',
        'DeploySysReel',
        outMp4,
        `--props=${propsPath}`,
        `--public-dir=${publicDir}`,
        '--codec=h264',
        '--pixel-format=yuv420p',
      );
      if (opts.concurrency) {
        renderArgs.push(`--concurrency=${opts.concurrency}`);
      }
      runCommand(bin, renderArgs, `render:${reel.id}`);
      console.log(`DONE -> ${outMp4}`);
    } else {
      console.log(`SKIP RENDER (staged props) -> ${propsPath}`);
    }
  }

  console.log(`\nBatch complete (${reels.length} Reel(s)) in ${outDir}`);
}

try {
  main();
} catch (err) {
  console.error(`\nERROR: ${err.message}`);
  process.exit(1);
}
