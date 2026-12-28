"""Generate Charmbracelet VHS `.tape` files for `@deploy.sys` terminal_vhs_commands.

Produces a dark-themed 1080px-wide tape using JetBrains Mono. If the `vhs` CLI binary
is installed and `--run` is passed, renders the MP4 directly; otherwise exits cleanly
after writing the `.tape` file so Remotion can use its built-in TerminalDemoScene.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _escape_vhs_string(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def build_vhs_tape(
    reel: dict[str, Any],
    output_mp4: str,
    *,
    width: int = 1080,
    height: int = 1080,
    framerate: int = 60,
    font_size: int = 24,
) -> str:
    commands = reel.get("terminal_vhs_commands") or []
    if not commands:
        raise ValueError(f"Reel '{reel.get('id', '?')}' has empty terminal_vhs_commands")

    output_mp4_clean = output_mp4.replace("\\", "/")
    lines = [
        f"# Auto-generated for @deploy.sys Reel: {reel.get('id', 'reel')}",
        f'Output "{_escape_vhs_string(output_mp4_clean)}"',
        "Require bash",
        "Set Shell bash",
        f"Set FontFamily \"JetBrains Mono\"",
        f"Set FontSize {font_size}",
        f"Set Width {width}",
        f"Set Height {height}",
        f"Set Framerate {framerate}",
        "Set Padding 36",
        "Set Margin 24",
        "Set MarginFill \"#0B0F19\"",
        "Set BorderRadius 18",
        "Set WindowBar Colorful",
        "Set TypingSpeed 38ms",
        'Set Theme { "name": "DeploySysDark", "black": "#0B0F19", "red": "#F43F5E", "green": "#10B981", "yellow": "#F59E0B", "blue": "#38BDF8", "magenta": "#A855F7", "cyan": "#22D3EE", "white": "#E2E8F0", "brightBlack": "#475569", "brightRed": "#FB7185", "brightGreen": "#34D399", "brightYellow": "#FBBF24", "brightBlue": "#7DD3FC", "brightMagenta": "#C084FC", "brightCyan": "#67E8F9", "brightWhite": "#F8FAFC", "background": "#0F172A", "foreground": "#E2E8F0", "cursor": "#22D3EE", "selection": "#1E293B" }',
        "Sleep 400ms",
    ]

    for idx, entry in enumerate(commands):
        cmd = str(entry.get("cmd", "")).strip()
        if not cmd:
            continue
        lines.append(f'Type "{_escape_vhs_string(cmd)}"')
        lines.append("Enter")
        # Pause longer on final command so viewers can read the verification output
        sleep_ms = 1800 if idx == len(commands) - 1 else 1200
        lines.append(f"Sleep {sleep_ms}ms")

    lines.append("Sleep 600ms")
    return "\n".join(lines) + "\n"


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


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a VHS .tape file for a @deploy.sys Reel")
    parser.add_argument("--input", required=True, type=Path, help="Path to Reel JSON object or array")
    parser.add_argument("--id", dest="reel_id", default=None, help="Reel id when input is an array")
    parser.add_argument("--index", type=int, default=0, help="Array index when --id is omitted")
    parser.add_argument("--out-tape", required=True, type=Path, help="Output .tape file path")
    parser.add_argument("--out-mp4", default=None, help="Output MP4 path referenced inside .tape")
    parser.add_argument("--run", action="store_true", help="Invoke `vhs` if available on PATH")
    args = parser.parse_args()

    reel = load_reel(args.input, args.reel_id, args.index)
    if not reel.get("terminal_vhs_commands"):
        print(f"SKIP: {reel.get('id')} has no terminal_vhs_commands.")
        return 0

    out_mp4 = args.out_mp4 or str(args.out_tape.with_suffix(".mp4"))
    tape_content = build_vhs_tape(reel, out_mp4)
    args.out_tape.parent.mkdir(parents=True, exist_ok=True)
    args.out_tape.write_text(tape_content, encoding="utf-8")
    print(f"Wrote VHS tape: {args.out_tape}")

    if args.run:
        vhs_bin = shutil.which("vhs")
        if not vhs_bin:
            print("INFO: `vhs` binary not found on PATH; skipping recording (Remotion will use TerminalDemoScene).")
            return 0
        subprocess.run([vhs_bin, str(args.out_tape)], check=True)
        print(f"Rendered VHS video: {out_mp4}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
