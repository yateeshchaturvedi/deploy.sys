"""Render 1080x1920 (9:16) Instagram-compliant DevOps Reels (Blue-Green demo or any topic JSON)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION_SEC = 12.0
TOTAL_FRAMES = int(FPS * DURATION_SEC)

BG_TOP = np.array([10, 15, 30], dtype=np.float32)
BG_BOT = np.array([15, 23, 42], dtype=np.float32)

CYAN = (56, 189, 248)
CYAN_DIM = (14, 116, 144)
EMERALD = (52, 211, 153)
EMERALD_DIM = (6, 95, 70)
AMBER = (251, 191, 36)
SLATE_CARD = (20, 30, 52)
SLATE_CARD_ALT = (15, 23, 42)
SLATE_BORDER = (51, 65, 85)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    font_path = Path("C:/Windows/Fonts") / filename
    return ImageFont.truetype(str(font_path), size=size)


class FontSet:
    def __init__(self) -> None:
        self.h1 = _load_font("segoeuib.ttf", 76)
        self.h2 = _load_font("segoeuib.ttf", 54)
        self.h3 = _load_font("segoeuib.ttf", 36)
        self.body = _load_font("segoeui.ttf", 34)
        self.body_bold = _load_font("segoeuib.ttf", 34)
        self.small = _load_font("segoeui.ttf", 28)
        self.badge = _load_font("segoeuib.ttf", 26)
        self.mono = _load_font("consola.ttf", 28)
        self.mono_bold = _load_font("consolab.ttf", 30)
        self.metric = _load_font("segoeuib.ttf", 52)


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    if x < 0.5:
        return 4.0 * x * x * x
    return 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def wrap_text(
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


def build_base_background() -> Image.Image:
    """Create the static dark-slate gradient and faint grid backdrop."""
    y_grad = np.linspace(0.0, 1.0, HEIGHT, dtype=np.float32)[:, None, None]
    arr = BG_TOP * (1.0 - y_grad) + BG_BOT * y_grad
    arr = np.broadcast_to(arr, (HEIGHT, WIDTH, 3)).copy()

    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    cyan_glow = np.exp(-(((xx - 160) / 520.0) ** 2 + ((yy - 320) / 520.0) ** 2))
    emerald_glow = np.exp(-(((xx - 920) / 520.0) ** 2 + ((yy - 1420) / 560.0) ** 2))
    arr[:, :, 0] += cyan_glow * 10.0 + emerald_glow * 8.0
    arr[:, :, 1] += cyan_glow * 34.0 + emerald_glow * 38.0
    arr[:, :, 2] += cyan_glow * 54.0 + emerald_glow * 30.0

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)

    grid_color = (26, 39, 68)
    for gx in range(0, WIDTH, 90):
        draw.line([(gx, 0), (gx, HEIGHT)], fill=grid_color, width=1)
    for gy in range(0, HEIGHT, 90):
        draw.line([(0, gy), (WIDTH, gy)], fill=grid_color, width=1)
    return img


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    cx: int = WIDTH // 2,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    draw.text((cx - w // 2, y), text, font=font, fill=fill)


def draw_pill(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    border: tuple[int, int, int],
    text_color: tuple[int, int, int],
    fill: tuple[int, int, int] = (17, 29, 51),
    pad_x: int = 28,
    pad_y: int = 12,
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x0 = cx - tw // 2 - pad_x
    x1 = cx + tw // 2 + pad_x
    y0 = y
    y1 = y + th + pad_y * 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=(y1 - y0) // 2, fill=fill, outline=border, width=2)
    draw.text((cx - tw // 2, y0 + pad_y - bbox[1]), text, font=font, fill=text_color)


def draw_checkmark(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, color: tuple[int, int, int]) -> None:
    p1 = (cx - size * 0.42, cy + size * 0.02)
    p2 = (cx - size * 0.10, cy + size * 0.34)
    p3 = (cx + size * 0.45, cy - size * 0.32)
    draw.line([p1, p2, p3], fill=color, width=6, joint="curve")


def draw_chrome(draw: ImageDraw.ImageDraw, fonts: FontSet, t: float) -> None:
    """Draw persistent top badge, progress bar, and safe-zone handle."""
    draw_pill(draw, WIDTH // 2, 130, "@deploy.sys  •  DEVOPS REEL", fonts.badge, CYAN_DIM, CYAN)

    bar_x0, bar_x1, bar_y = 90, WIDTH - 90, 1555
    draw.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + 8], radius=4, fill=(30, 41, 59))
    prog = max(0.02, min(1.0, t / DURATION_SEC))
    fill_x1 = int(bar_x0 + (bar_x1 - bar_x0) * prog)
    bar_col = lerp_color(CYAN, EMERALD, prog)
    draw.rounded_rectangle([bar_x0, bar_y, fill_x1, bar_y + 8], radius=4, fill=bar_col)

    draw_centered_text(draw, 1585, "@deploy.sys  •  Ship reliably every day", fonts.small, MUTED)


# ---------------------------------------------------------------------------
# Generic topic-driven 4-act Reel renderer (used for daily scheduled Reels)
# ---------------------------------------------------------------------------

def render_topic_act_1(draw: ImageDraw.ImageDraw, fonts: FontSet, topic: dict[str, Any], local_t: float) -> None:
    """0.0s - 3.0s: Topic hook & headline."""
    enter = ease_out_cubic(local_t / 0.55)
    y_off = int((1.0 - enter) * 45)

    draw_pill(draw, WIDTH // 2, 340 + y_off, str(topic["pillar"]).upper(), fonts.badge, CYAN, WHITE, fill=(14, 52, 78))
    draw_centered_text(draw, 470 + y_off, str(topic["headline_top"]), fonts.h1, WHITE)
    draw_centered_text(draw, 565 + y_off, str(topic["headline_accent"]), fonts.h1, CYAN)

    sub_lines = wrap_text(draw, str(topic["subtitle"]), fonts.body, WIDTH - 180)
    for idx, line in enumerate(sub_lines[:3]):
        draw_centered_text(draw, 705 + y_off + idx * 48, line, fonts.body, MUTED)

    # Bottom visual prompt card
    prompt_p = ease_out_cubic(max(0.0, (local_t - 0.5) / 0.5))
    if prompt_p > 0:
        cy0 = 980 + int((1.0 - prompt_p) * 35)
        draw.rounded_rectangle([140, cy0, WIDTH - 140, cy0 + 210], radius=24, fill=SLATE_CARD, outline=CYAN_DIM, width=2)
        draw_centered_text(draw, cy0 + 48, "12-SECOND DEVOPS BREAKDOWN", fonts.badge, EMERALD)
        draw_centered_text(draw, cy0 + 106, "Command  ->  3 Prod Rules  ->  Checklist", fonts.body_bold, WHITE)


def render_topic_act_2(draw: ImageDraw.ImageDraw, fonts: FontSet, topic: dict[str, Any], local_t: float) -> None:
    """3.0s - 6.0s: Animated terminal command & verification."""
    enter = ease_out_cubic(local_t / 0.45)
    y_off = int((1.0 - enter) * 35)

    draw_pill(draw, WIDTH // 2, 290 + y_off, "STEP 01  •  THE PATTERN", fonts.badge, CYAN, WHITE, fill=(14, 52, 78))
    draw_centered_text(draw, 395 + y_off, str(topic["headline_top"]), fonts.h2, WHITE)
    draw_centered_text(draw, 465 + y_off, str(topic["headline_accent"]), fonts.h2, CYAN)

    card_top = 600 + int((1.0 - ease_out_cubic(max(0.0, (local_t - 0.15) / 0.45))) * 40)
    card_bot = card_top + 560
    draw.rounded_rectangle([72, card_top, WIDTH - 72, card_bot], radius=24, fill=(11, 18, 34), outline=SLATE_BORDER, width=2)
    for idx, col in enumerate(((248, 113, 113), (251, 191, 36), (52, 211, 153))):
        draw.ellipse([108 + idx * 32, card_top + 28, 124 + idx * 32, card_top + 44], fill=col)
    draw.text((225, card_top + 22), "deploy.sys  •  prod-runbook", font=fonts.small, fill=MUTED)
    draw.line([(72, card_top + 72), (WIDTH - 72, card_top + 72)], fill=SLATE_BORDER, width=2)

    cmd_full = f"$ {topic['command']}"
    typed_len = int(min(len(cmd_full), max(0.0, (local_t - 0.25) / 0.95) * len(cmd_full)))
    cursor = "_" if (int(local_t * 6) % 2 == 0 and typed_len < len(cmd_full)) else ""
    cmd_lines = wrap_text(draw, cmd_full[:typed_len] + cursor, fonts.mono_bold, WIDTH - 216)
    for idx, line in enumerate(cmd_lines[:4]):
        draw.text((108, card_top + 115 + idx * 46), line, font=fonts.mono_bold, fill=CYAN)

    status_y = card_top + 145 + max(1, len(cmd_lines[:4])) * 46 + 24
    if local_t >= 1.35:
        draw.text((108, status_y), "> applying production guardrail...", font=fonts.mono, fill=MUTED)
    if local_t >= 1.95:
        draw.text((108, status_y + 58), "[OK] verified & zero-drift ready", font=fonts.mono_bold, fill=EMERALD)


def render_topic_act_3(draw: ImageDraw.ImageDraw, fonts: FontSet, topic: dict[str, Any], local_t: float) -> None:
    """6.0s - 9.5s: 3 staggered animated engineering rules."""
    enter = ease_out_cubic(local_t / 0.4)
    y_off = int((1.0 - enter) * 30)

    draw_pill(draw, WIDTH // 2, 270 + y_off, "3 KEY TAKEAWAYS", fonts.badge, EMERALD, WHITE, fill=(6, 78, 59))
    draw_centered_text(draw, 370 + y_off, "WHAT TO DO", fonts.h1, WHITE)
    draw_centered_text(draw, 460 + y_off, "IN PRODUCTION", fonts.h1, EMERALD)

    accents = [CYAN, EMERALD, AMBER]
    points = list(topic["points"])[:3]
    for idx, point in enumerate(points):
        start_t = 0.15 + idx * 0.5
        p = ease_out_cubic((local_t - start_t) / 0.45)
        if p <= 0:
            continue
        slide_x = int((1.0 - p) * 60)
        accent = accents[idx % len(accents)]
        cy0 = 610 + idx * 245
        cy1 = cy0 + 215
        draw.rounded_rectangle([72 + slide_x, cy0, WIDTH - 72 + slide_x, cy1], radius=24, fill=SLATE_CARD, outline=accent, width=2)

        ccx, ccy = 144 + slide_x, (cy0 + cy1) // 2
        draw.ellipse([ccx - 34, ccy - 34, ccx + 34, ccy + 34], fill=SLATE_CARD_ALT, outline=accent, width=3)
        num_str = str(idx + 1)
        nb = draw.textbbox((0, 0), num_str, font=fonts.h3)
        draw.text((ccx - (nb[2] - nb[0]) // 2, ccy - (nb[3] - nb[1]) // 2 - nb[1]), num_str, font=fonts.h3, fill=accent)

        wrapped = wrap_text(draw, str(point), fonts.body, WIDTH - 300)
        line_h = 44
        block_h = len(wrapped[:3]) * line_h
        start_ty = (cy0 + cy1) // 2 - block_h // 2 - 4
        for li, line in enumerate(wrapped[:3]):
            draw.text((206 + slide_x, start_ty + li * line_h), line, font=fonts.body, fill=WHITE)


def render_topic_act_4(draw: ImageDraw.ImageDraw, fonts: FontSet, topic: dict[str, Any], local_t: float) -> None:
    """9.5s - 12.0s: Recap CTA & save prompt."""
    enter = ease_out_cubic(local_t / 0.45)
    y_off = int((1.0 - enter) * 35)

    draw_pill(draw, WIDTH // 2, 340 + y_off, str(topic["pillar"]).upper(), fonts.badge, EMERALD, WHITE, fill=(6, 78, 59))
    draw_centered_text(draw, 465 + y_off, "SAVE THIS FOR", fonts.h1, WHITE)
    draw_centered_text(draw, 560 + y_off, "YOUR NEXT DEPLOY", fonts.h1, CYAN)

    card_y0 = 720 + y_off
    draw.rounded_rectangle([96, card_y0, WIDTH - 96, card_y0 + 340], radius=28, fill=SLATE_CARD, outline=CYAN, width=3)
    draw_checkmark(draw, WIDTH // 2, card_y0 + 82, 54, EMERALD)
    draw_centered_text(draw, card_y0 + 148, f"{topic['headline_top']} {topic['headline_accent']}", fonts.h3, WHITE)
    draw_centered_text(draw, card_y0 + 218, "Follow @deploy.sys for daily DevOps tips", fonts.body, MUTED)


def render_topic_frame(base_bg: Image.Image, fonts: FontSet, topic: dict[str, Any], frame_idx: int) -> Image.Image:
    t = frame_idx / FPS
    img = base_bg.copy()
    draw = ImageDraw.Draw(img)

    if t < 3.0:
        render_topic_act_1(draw, fonts, topic, t)
    elif t < 6.0:
        render_topic_act_2(draw, fonts, topic, t - 3.0)
    elif t < 9.5:
        render_topic_act_3(draw, fonts, topic, t - 6.0)
    else:
        render_topic_act_4(draw, fonts, topic, t - 9.5)

    draw_chrome(draw, fonts, t)
    return img


# ---------------------------------------------------------------------------
# Specialized Blue-Green demo Reel renderer
# ---------------------------------------------------------------------------

def render_act_1(draw: ImageDraw.ImageDraw, fonts: FontSet, local_t: float) -> None:
    """0.0s - 3.0s: Hook + Terminal rollout."""
    enter = ease_out_cubic(local_t / 0.55)
    y_off = int((1.0 - enter) * 45)

    draw_pill(draw, WIDTH // 2, 290 + y_off, "DEPLOYMENT STRATEGY", fonts.badge, CYAN, WHITE, fill=(14, 52, 78))
    draw_centered_text(draw, 390 + y_off, "STOP SHIPPING", fonts.h1, WHITE)
    draw_centered_text(draw, 485 + y_off, "DOWNTIME.", fonts.h1, CYAN)
    draw_centered_text(draw, 605 + y_off, "How Blue-Green deploys keep prod 100% online", fonts.body, MUTED)

    card_top = 740 + int((1.0 - ease_out_cubic(max(0.0, (local_t - 0.25) / 0.5))) * 50)
    card_bot = card_top + 520
    draw.rounded_rectangle([72, card_top, WIDTH - 72, card_bot], radius=24, fill=(11, 18, 34), outline=SLATE_BORDER, width=2)
    for idx, col in enumerate(((248, 113, 113), (251, 191, 36), (52, 211, 153))):
        draw.ellipse([108 + idx * 32, card_top + 28, 124 + idx * 32, card_top + 44], fill=col)
    draw.text((225, card_top + 22), "prod-cluster  •  bash", font=fonts.small, fill=MUTED)
    draw.line([(72, card_top + 72), (WIDTH - 72, card_top + 72)], fill=SLATE_BORDER, width=2)

    cmd = "$ kubectl apply -f green-v2.1.yaml"
    typed_len = int(min(len(cmd), max(0.0, (local_t - 0.45) / 0.9) * len(cmd)))
    cursor = "_" if (int(local_t * 6) % 2 == 0 and typed_len < len(cmd)) else ""
    draw.text((108, card_top + 115), cmd[:typed_len] + cursor, font=fonts.mono_bold, fill=CYAN)

    lines = [
        (1.45, "deployment.apps/api-green configured", MUTED),
        (1.80, "pod/api-green-7f9c   1/1   Running", EMERALD),
        (2.10, "pod/api-green-4b2a   1/1   Running", EMERALD),
        (2.40, "healthcheck /healthz -> 200 OK", WHITE),
    ]
    for idx, (appear_t, msg, col) in enumerate(lines):
        if local_t >= appear_t:
            draw.text((108, card_top + 190 + idx * 66), msg, font=fonts.mono, fill=col)


def draw_env_card(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    title: str,
    version: str,
    pct: int,
    status_text: str,
    accent: tuple[int, int, int],
    pods_ready: int,
) -> None:
    is_active = pct > 0
    border = accent if is_active else SLATE_BORDER
    draw.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=SLATE_CARD, outline=border, width=3 if is_active else 2)
    draw.text((x0 + 28, y0 + 28), title, font=fonts.h3, fill=accent)
    draw.text((x0 + 28, y0 + 80), version, font=fonts.small, fill=MUTED)
    draw.text((x0 + 28, y0 + 145), f"{pct}% TRAFFIC", font=fonts.metric, fill=WHITE)

    bx0, bx1, by = x0 + 28, x1 - 28, y0 + 225
    draw.rounded_rectangle([bx0, by, bx1, by + 16], radius=8, fill=(30, 41, 59))
    if pct > 0:
        fill_x1 = max(bx0 + 16, int(bx0 + (bx1 - bx0) * (pct / 100.0)))
        draw.rounded_rectangle([bx0, by, fill_x1, by + 16], radius=8, fill=accent)

    pod_y = y0 + 275
    pod_w = (x1 - x0 - 56 - 24) // 4
    for i in range(4):
        px0 = x0 + 28 + i * (pod_w + 8)
        pod_col = accent if i < pods_ready else (51, 65, 85)
        draw.rounded_rectangle([px0, pod_y, px0 + pod_w, pod_y + 52], radius=10, fill=pod_col)

    draw.text((x0 + 28, y0 + 360), status_text, font=fonts.small, fill=EMERALD if pods_ready == 4 else AMBER)


def render_act_2(draw: ImageDraw.ImageDraw, fonts: FontSet, local_t: float) -> None:
    enter = ease_out_cubic(local_t / 0.45)
    y_off = int((1.0 - enter) * 35)

    draw_pill(draw, WIDTH // 2, 270 + y_off, "STEP 01  •  ZERO-DOWNTIME", fonts.badge, CYAN, WHITE, fill=(14, 52, 78))
    draw_centered_text(draw, 355 + y_off, "SPIN UP GREEN", fonts.h1, WHITE)
    draw_centered_text(draw, 445 + y_off, "BESIDE BLUE", fonts.h1, EMERALD)

    rx0, rx1, ry0, ry1 = 220, WIDTH - 220, 590, 725
    draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=22, fill=SLATE_CARD, outline=CYAN, width=3)
    draw_centered_text(draw, ry0 + 24, "INGRESS LOAD BALANCER", fonts.body_bold, WHITE)
    draw_centered_text(draw, ry0 + 72, "api.deploy.sys  ->  Routing to BLUE", fonts.small, CYAN)

    blue_cx, green_cx = 294, 786
    draw.line([(WIDTH // 2 - 40, ry1), (blue_cx, 835)], fill=CYAN, width=6)
    draw.line([(WIDTH // 2 + 40, ry1), (green_cx, 835)], fill=SLATE_BORDER, width=3)

    dot_p = (local_t * 1.4) % 1.0
    dx = int((WIDTH // 2 - 40) + (blue_cx - (WIDTH // 2 - 40)) * dot_p)
    dy = int(ry1 + (835 - ry1) * dot_p)
    draw.ellipse([dx - 10, dy - 10, dx + 10, dy + 10], fill=WHITE)

    ready_pods = min(4, 1 + int(local_t / 0.6))
    green_status = "/healthz: 200 OK" if ready_pods == 4 else f"Booting pods ({ready_pods}/4)..."
    draw_env_card(draw, fonts, 72, 845, 516, 1280, "BLUE", "Release v2.0 (Live)", 100, "Serving Prod", CYAN, 4)
    draw_env_card(draw, fonts, 564, 845, 1008, 1280, "GREEN", "Release v2.1 (New)", 0, green_status, EMERALD, ready_pods)
    draw_centered_text(draw, 1345, "Users stay on Blue while Green passes smoke tests", fonts.body, MUTED)


def render_act_3(draw: ImageDraw.ImageDraw, fonts: FontSet, local_t: float) -> None:
    enter = ease_out_cubic(local_t / 0.4)
    y_off = int((1.0 - enter) * 30)

    draw_pill(draw, WIDTH // 2, 270 + y_off, "STEP 02  •  ATOMIC CUTOVER", fonts.badge, EMERALD, WHITE, fill=(6, 78, 59))
    draw_centered_text(draw, 355 + y_off, "SHIFT TRAFFIC", fonts.h1, WHITE)
    draw_centered_text(draw, 445 + y_off, "ZERO DROPS", fonts.h1, EMERALD)

    shift = ease_in_out_cubic((local_t - 0.35) / 1.4)
    green_pct = int(round(shift * 100))
    blue_pct = 100 - green_pct

    rx0, rx1, ry0, ry1 = 200, WIDTH - 200, 585, 720
    route_col = lerp_color(CYAN, EMERALD, shift)
    draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=22, fill=SLATE_CARD, outline=route_col, width=3)
    draw_centered_text(draw, ry0 + 24, "INGRESS LOAD BALANCER", fonts.body_bold, WHITE)
    target_lbl = "Switching -> GREEN v2.1" if green_pct < 100 else "Live on GREEN v2.1 (100%)"
    draw_centered_text(draw, ry0 + 72, target_lbl, fonts.small, route_col)

    blue_cx, green_cx = 294, 786
    draw.line([(WIDTH // 2 - 40, ry1), (blue_cx, 825)], fill=lerp_color(CYAN, SLATE_BORDER, shift), width=max(2, int(6 - 4 * shift)))
    draw.line([(WIDTH // 2 + 40, ry1), (green_cx, 825)], fill=lerp_color(SLATE_BORDER, EMERALD, shift), width=max(2, int(2 + 5 * shift)))

    dot_p = (local_t * 1.6) % 1.0
    dx = int((WIDTH // 2 + 40) + (green_cx - (WIDTH // 2 + 40)) * dot_p)
    dy = int(ry1 + (825 - ry1) * dot_p)
    draw.ellipse([dx - 10, dy - 10, dx + 10, dy + 10], fill=EMERALD)

    draw_env_card(
        draw, fonts, 72, 835, 516, 1245, "BLUE", "v2.0 (Warm Standby)", blue_pct,
        "Ready for Rollback" if blue_pct == 0 else "Draining...", CYAN, 4,
    )
    draw_env_card(
        draw, fonts, 564, 835, 1008, 1245, "GREEN", "v2.1 (Production)", green_pct,
        "Serving 100% Prod" if green_pct == 100 else "Receiving Traffic", EMERALD, 4,
    )

    draw.rounded_rectangle([72, 1290, WIDTH - 72, 1445], radius=22, fill=SLATE_CARD_ALT, outline=SLATE_BORDER, width=2)
    metrics = [(240, "0", "DROPPED REQ", EMERALD), (540, "18ms", "P99 LATENCY", CYAN), (840, "< 1s", "ROLLBACK", WHITE)]
    for mx, val, lbl, col in metrics:
        draw_centered_text(draw, 1315, val, fonts.metric, col, cx=mx)
        draw_centered_text(draw, 1388, lbl, fonts.badge, MUTED, cx=mx)


def render_act_4(draw: ImageDraw.ImageDraw, fonts: FontSet, local_t: float) -> None:
    enter = ease_out_cubic(local_t / 0.45)
    y_off = int((1.0 - enter) * 35)

    draw_pill(draw, WIDTH // 2, 270 + y_off, "DEVOPS CHECKLIST", fonts.badge, EMERALD, WHITE, fill=(6, 78, 59))
    draw_centered_text(draw, 355 + y_off, "3 RULES BEFORE", fonts.h1, WHITE)
    draw_centered_text(draw, 445 + y_off, "YOU SWITCH", fonts.h1, CYAN)

    items = [
        (0.20, "1. Gate on /healthz Probes", "Never shift traffic until readiness passes 200 OK.", CYAN),
        (0.65, "2. Keep Blue Warm Briefly", "If error rate spikes, revert LB in under a second.", EMERALD),
        (1.10, "3. Backward-Safe DB Migrations", "Both v2.0 & v2.1 must run cleanly on the same schema.", AMBER),
    ]
    for idx, (start_t, title, desc, accent) in enumerate(items):
        p = ease_out_cubic((local_t - start_t) / 0.45)
        if p <= 0:
            continue
        slide_x = int((1.0 - p) * 60)
        cy0 = 620 + idx * 215
        cy1 = cy0 + 180
        draw.rounded_rectangle([72 + slide_x, cy0, WIDTH - 72 + slide_x, cy1], radius=24, fill=SLATE_CARD, outline=accent, width=2)
        ccx, ccy = 142 + slide_x, cy0 + 90
        draw.ellipse([ccx - 32, ccy - 32, ccx + 32, ccy + 32], fill=(15, 23, 42), outline=accent, width=3)
        draw_checkmark(draw, ccx, ccy, 34, accent)
        draw.text((202 + slide_x, cy0 + 36), title, font=fonts.h3, fill=WHITE)
        draw.text((202 + slide_x, cy0 + 98), desc, font=fonts.small, fill=MUTED)

    cta_p = ease_out_cubic((local_t - 1.55) / 0.45)
    if cta_p > 0:
        cta_y = 1315 + int((1.0 - cta_p) * 30)
        draw.rounded_rectangle([140, cta_y, WIDTH - 140, cta_y + 115], radius=28, fill=(14, 52, 78), outline=CYAN, width=3)
        draw_centered_text(draw, cta_y + 34, "Save this for your next Friday deploy", fonts.body_bold, WHITE)


def render_frame(base_bg: Image.Image, fonts: FontSet, frame_idx: int) -> Image.Image:
    t = frame_idx / FPS
    img = base_bg.copy()
    draw = ImageDraw.Draw(img)

    if t < 3.0:
        render_act_1(draw, fonts, t)
    elif t < 6.0:
        render_act_2(draw, fonts, t - 3.0)
    elif t < 9.0:
        render_act_3(draw, fonts, t - 6.0)
    else:
        render_act_4(draw, fonts, t - 9.0)

    draw_chrome(draw, fonts, t)
    return img


def synthesize_audio(wav_path: Path) -> None:
    """Create a gentle 12s ambient synth chord + soft pulse track (48kHz stereo)."""
    sr = 48000
    n_samples = int(sr * DURATION_SEC)
    t = np.linspace(0.0, DURATION_SEC, n_samples, endpoint=False, dtype=np.float64)

    chords = [
        (220.00, 261.63, 329.63, 493.88),
        (174.61, 220.00, 261.63, 329.63),
        (130.81, 196.00, 246.94, 329.63),
        (196.00, 246.94, 293.66, 329.63),
    ]
    signal = np.zeros_like(t)
    for idx, freqs in enumerate(chords):
        mask = (t >= idx * 3.0) & (t < (idx + 1) * 3.0)
        local = t[mask] - idx * 3.0
        env = np.sin(np.pi * np.clip(local / 3.0, 0.0, 1.0)) ** 0.35
        chord_wave = sum(np.sin(2.0 * np.pi * f * t[mask]) for f in freqs) / len(freqs)
        signal[mask] += chord_wave * env * 0.16

    for beat_idx in range(int(DURATION_SEC * 2)):
        bt = beat_idx * 0.5
        mask = (t >= bt) & (t < bt + 0.12)
        dt = t[mask] - bt
        tick = np.sin(2.0 * np.pi * 110.0 * dt) * np.exp(-dt * 38.0)
        signal[mask] += tick * 0.18

    for act_t in (0.0, 3.0, 6.0, 9.0):
        mask = (t >= act_t) & (t < act_t + 0.45)
        dt = t[mask] - act_t
        chime = np.sin(2.0 * np.pi * 659.25 * dt) * np.exp(-dt * 9.0)
        signal[mask] += chime * 0.12

    fade_len = int(0.4 * sr)
    signal[:fade_len] *= np.linspace(0.0, 1.0, fade_len)
    signal[-fade_len:] *= np.linspace(1.0, 0.0, fade_len)

    pcm = np.clip(signal * 32767.0, -32767, 32767).astype(np.int16)
    stereo = np.column_stack((pcm, pcm)).ravel()

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())


def _encode_frames(
    output_path: Path,
    frame_fn: Any,
    *,
    preview_dir: Path | None = None,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    preview_frames = {45: "act1.png", 135: "act2.png", 240: "act3.png", 320: "act4.png"}
    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "audio.wav"
        synthesize_audio(wav_path)

        cmd = [
            ffmpeg_exe,
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{WIDTH}x{HEIGHT}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(wav_path),
            "-c:v",
            "libx264",
            "-profile:v",
            "main",
            "-level",
            "4.0",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(FPS),
            "-g",
            str(FPS * 2),
            "-keyint_min",
            str(FPS * 2),
            "-sc_threshold",
            "0",
            "-b:v",
            "3500k",
            "-maxrate",
            "8000k",
            "-bufsize",
            "16000k",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            "-shortest",
            str(output_path),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        try:
            for idx in range(TOTAL_FRAMES):
                frame = frame_fn(idx)
                if preview_dir is not None and idx in preview_frames:
                    frame.save(preview_dir / preview_frames[idx])
                proc.stdin.write(frame.tobytes())
        finally:
            proc.stdin.close()

        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        if proc.stderr is not None:
            proc.stderr.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret}:\n{stderr}")
    return output_path


def render_reel(output_path: Path, preview_dir: Path | None = None) -> Path:
    """Render the specialized Blue-Green demo Reel."""
    base_bg = build_base_background()
    fonts = FontSet()
    return _encode_frames(
        output_path,
        lambda idx: render_frame(base_bg, fonts, idx),
        preview_dir=preview_dir,
    )


def render_topic_reel(topic: dict[str, Any], output_path: Path, preview_dir: Path | None = None) -> Path:
    """Render any DevOps topic dict from content/topics.json into a 9:16 Reel MP4."""
    base_bg = build_base_background()
    fonts = FontSet()
    return _encode_frames(
        output_path,
        lambda idx: render_topic_frame(base_bg, fonts, topic, idx),
        preview_dir=preview_dir,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render a DevOps Instagram Reel MP4.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("media/2026-12-08/blue_green_deploy_reel.mp4"),
        help="Output MP4 path",
    )
    parser.add_argument("--spec-json", type=Path, help="Optional topic JSON file to render")
    parser.add_argument("--preview-dir", type=Path, help="Optional folder to save 4 act preview PNGs")
    args = parser.parse_args(argv)

    if args.spec_json is not None:
        topic = json.loads(args.spec_json.read_text(encoding="utf-8"))
        render_topic_reel(topic, args.output, preview_dir=args.preview_dir)
    else:
        render_reel(args.output, preview_dir=args.preview_dir)
    print(f"Rendered Reel to {args.output.resolve()} ({args.output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
