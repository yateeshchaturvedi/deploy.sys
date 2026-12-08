"""Render a crisp 1080x1080 square Instagram DevOps graphic card from topic data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SIZE = 1080
BG_TOP = np.array([10, 15, 30], dtype=np.float32)
BG_BOT = np.array([15, 23, 42], dtype=np.float32)

CYAN = (56, 189, 248)
CYAN_DIM = (14, 116, 144)
EMERALD = (52, 211, 153)
AMBER = (251, 191, 36)
SLATE_CARD = (20, 30, 52)
SLATE_DARK = (11, 18, 34)
SLATE_BORDER = (51, 65, 85)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / filename), size=size)


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _build_background() -> Image.Image:
    y_grad = np.linspace(0.0, 1.0, SIZE, dtype=np.float32)[:, None, None]
    arr = BG_TOP * (1.0 - y_grad) + BG_BOT * y_grad
    arr = np.broadcast_to(arr, (SIZE, SIZE, 3)).copy()

    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    cyan_glow = np.exp(-(((xx - 170) / 420.0) ** 2 + ((yy - 180) / 420.0) ** 2))
    emerald_glow = np.exp(-(((xx - 900) / 420.0) ** 2 + ((yy - 880) / 420.0) ** 2))
    arr[:, :, 0] += cyan_glow * 12.0 + emerald_glow * 8.0
    arr[:, :, 1] += cyan_glow * 36.0 + emerald_glow * 38.0
    arr[:, :, 2] += cyan_glow * 56.0 + emerald_glow * 30.0

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)
    grid_color = (26, 39, 68)
    for step in range(0, SIZE, 72):
        draw.line([(step, 0), (step, SIZE)], fill=grid_color, width=1)
        draw.line([(0, step), (SIZE, step)], fill=grid_color, width=1)
    return img


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 22, 10
    draw.rounded_rectangle(
        [x, y, x + tw + pad_x * 2, y + th + pad_y * 2],
        radius=(th + pad_y * 2) // 2,
        fill=(14, 52, 78),
        outline=CYAN,
        width=2,
    )
    draw.text((x + pad_x, y + pad_y - bbox[1]), text, font=font, fill=WHITE)


def render_post_card(topic: dict[str, Any], output_path: Path) -> Path:
    """Render a 1080x1080 DevOps post card JPG from topic metadata."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = _build_background()
    draw = ImageDraw.Draw(img)

    font_badge = _load_font("segoeuib.ttf", 22)
    font_h1 = _load_font("segoeuib.ttf", 66)
    font_sub = _load_font("segoeui.ttf", 28)
    font_mono = _load_font("consolab.ttf", 22)
    font_point = _load_font("segoeui.ttf", 26)
    font_num = _load_font("segoeuib.ttf", 24)
    font_brand = _load_font("consola.ttf", 24)

    margin_x = 68
    content_w = SIZE - margin_x * 2

    # Header pill & @deploy.sys tag
    _draw_pill(draw, margin_x, 64, str(topic["pillar"]).upper(), font_badge)
    brand_w = draw.textlength("@deploy.sys", font=font_brand)
    draw.text((SIZE - margin_x - brand_w, 72), "@deploy.sys", font=font_brand, fill=CYAN)

    # Headline + subtitle
    draw.text((margin_x, 146), str(topic["headline_top"]), font=font_h1, fill=WHITE)
    draw.text((margin_x, 222), str(topic["headline_accent"]), font=font_h1, fill=CYAN)

    sub_lines = _wrap_text(draw, str(topic["subtitle"]), font_sub, content_w)
    sub_y = 312
    for idx, line in enumerate(sub_lines[:2]):
        draw.text((margin_x, sub_y + idx * 38), line, font=font_sub, fill=MUTED)

    # Terminal / command bar
    cmd_top = 408
    cmd_lines = _wrap_text(draw, f"$ {topic['command']}", font_mono, content_w - 48)
    cmd_h = max(72, 36 + len(cmd_lines[:2]) * 30)
    draw.rounded_rectangle(
        [margin_x, cmd_top, SIZE - margin_x, cmd_top + cmd_h],
        radius=16,
        fill=SLATE_DARK,
        outline=CYAN_DIM,
        width=2,
    )
    for idx, line in enumerate(cmd_lines[:2]):
        draw.text((margin_x + 24, cmd_top + 20 + idx * 30), line, font=font_mono, fill=EMERALD)

    # 3 takeaway point cards
    accents = [CYAN, EMERALD, AMBER]
    card_y = cmd_top + cmd_h + 28
    points = list(topic["points"])[:3]
    avail_h = 970 - card_y
    gap = 18
    card_h = max(116, (avail_h - gap * (len(points) - 1)) // max(1, len(points)))

    for idx, point in enumerate(points):
        cy0 = card_y + idx * (card_h + gap)
        cy1 = cy0 + card_h
        accent = accents[idx % len(accents)]
        draw.rounded_rectangle(
            [margin_x, cy0, SIZE - margin_x, cy1],
            radius=18,
            fill=SLATE_CARD,
            outline=SLATE_BORDER,
            width=2,
        )
        # Number circle
        ncx, ncy = margin_x + 42, (cy0 + cy1) // 2
        draw.ellipse([ncx - 22, ncy - 22, ncx + 22, ncy + 22], fill=SLATE_DARK, outline=accent, width=3)
        num_str = str(idx + 1)
        nb = draw.textbbox((0, 0), num_str, font=font_num)
        draw.text((ncx - (nb[2] - nb[0]) // 2, ncy - (nb[3] - nb[1]) // 2 - nb[1]), num_str, font=font_num, fill=accent)

        wrapped = _wrap_text(draw, str(point), font_point, content_w - 110)
        line_h = 34
        text_block_h = len(wrapped[:3]) * line_h
        start_ty = (cy0 + cy1) // 2 - text_block_h // 2 - 4
        for li, line in enumerate(wrapped[:3]):
            draw.text((margin_x + 84, start_ty + li * line_h), line, font=font_point, fill=WHITE)

    # Bottom footer
    footer_text = "Save for later  •  @deploy.sys"
    fw = draw.textlength(footer_text, font=font_brand)
    draw.text(((SIZE - fw) // 2, 1004), footer_text, font=font_brand, fill=MUTED)

    img.save(output_path, format="JPEG", quality=93, optimize=True)
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a 1080x1080 DevOps Instagram card.")
    parser.add_argument("--spec-json", type=Path, required=True, help="Path to a topic JSON file")
    parser.add_argument("--output", type=Path, required=True, help="Output JPG path")
    args = parser.parse_args(argv)

    topic = json.loads(args.spec_json.read_text(encoding="utf-8"))
    render_post_card(topic, args.output)
    print(f"Rendered post card to {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
