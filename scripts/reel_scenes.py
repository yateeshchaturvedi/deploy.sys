"""Composable animated scene primitives for 1080x1920 DevOps Reels."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1080
HEIGHT = 1920
FPS = 30

# Palette matching @deploy.sys dark-slate technical aesthetic
BG_TOP = np.array([9, 13, 22], dtype=np.float32)
BG_BOT = np.array([15, 23, 42], dtype=np.float32)

CYAN = (34, 211, 238)
CYAN_DIM = (14, 116, 144)
VIOLET = (167, 139, 250)
VIOLET_DIM = (91, 68, 168)
EMERALD = (52, 211, 153)
EMERALD_DIM = (16, 110, 78)
AMBER = (251, 191, 36)
AMBER_DIM = (146, 98, 16)
CORAL = (248, 113, 113)
CORAL_DIM = (153, 45, 52)

SLATE_CARD = (19, 27, 46)
SLATE_CARD_ALT = (13, 20, 36)
SLATE_DARK = (10, 15, 28)
SLATE_BORDER = (46, 61, 88)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
DIM = (100, 116, 139)

SAFE_LEFT = 72
SAFE_RIGHT = WIDTH - 72
CONTENT_W = SAFE_RIGHT - SAFE_LEFT  # 936 px


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont:
    font_path = Path("C:/Windows/Fonts") / filename
    return ImageFont.truetype(str(font_path), size=size)


class FontSet:
    """Loaded font hierarchy for Reel rendering."""

    def __init__(self) -> None:
        self.hero = _load_font("segoeuib.ttf", 78)
        self.h1 = _load_font("segoeuib.ttf", 64)
        self.h2 = _load_font("segoeuib.ttf", 48)
        self.h3 = _load_font("segoeuib.ttf", 34)
        self.body = _load_font("segoeui.ttf", 31)
        self.body_bold = _load_font("segoeuib.ttf", 31)
        self.small = _load_font("segoeui.ttf", 26)
        self.small_bold = _load_font("segoeuib.ttf", 26)
        self.badge = _load_font("segoeuib.ttf", 23)
        self.mono = _load_font("consola.ttf", 26)
        self.mono_bold = _load_font("consolab.ttf", 28)
        self.mono_sm = _load_font("consola.ttf", 22)
        self.metric = _load_font("segoeuib.ttf", 46)


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    if x < 0.5:
        return 4.0 * x * x * x
    return 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def lerp_color(
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    """Word-wrap text cleanly inside max_width pixels."""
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


def fit_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> str:
    """Truncate single-line text with ellipsis if wider than max_width."""
    if draw.textlength(text, font=font) <= max_width:
        return text
    trimmed = text
    while len(trimmed) > 3 and draw.textlength(trimmed + "...", font=font) > max_width:
        trimmed = trimmed[:-1]
    return trimmed + "..."


def build_base_background() -> Image.Image:
    """Create dark-slate gradient backdrop with subtle dual glow and 90px grid."""
    y_grad = np.linspace(0.0, 1.0, HEIGHT, dtype=np.float32)[:, None, None]
    arr = BG_TOP * (1.0 - y_grad) + BG_BOT * y_grad
    arr = np.broadcast_to(arr, (HEIGHT, WIDTH, 3)).copy()

    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    cyan_glow = np.exp(-(((xx - 190) / 520.0) ** 2 + ((yy - 340) / 520.0) ** 2))
    violet_glow = np.exp(-(((xx - 900) / 540.0) ** 2 + ((yy - 1340) / 580.0) ** 2))
    arr[:, :, 0] += cyan_glow * 7.0 + violet_glow * 14.0
    arr[:, :, 1] += cyan_glow * 28.0 + violet_glow * 12.0
    arr[:, :, 2] += cyan_glow * 44.0 + violet_glow * 42.0

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)
    grid_color = (22, 31, 52)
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
    fill: tuple[int, int, int] = (15, 23, 42),
    pad_x: int = 26,
    pad_y: int = 11,
) -> tuple[int, int, int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x0 = cx - tw // 2 - pad_x
    x1 = cx + tw // 2 + pad_x
    y0 = y
    y1 = y + th + pad_y * 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=(y1 - y0) // 2, fill=fill, outline=border, width=2)
    draw.text((cx - tw // 2, y0 + pad_y - bbox[1]), text, font=font, fill=text_color)
    return x0, y0, x1, y1


def draw_chrome(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    t: float,
    total_duration: float,
    pillar: str,
) -> None:
    """Draw sleek top progress bar and safe-zone @deploy.sys + pillar header."""
    prog = max(0.015, min(1.0, t / max(0.1, total_duration)))
    draw.rectangle([0, 0, WIDTH, 8], fill=(17, 24, 39))
    bar_w = int(WIDTH * prog)
    bar_col = lerp_color(CYAN, VIOLET if prog < 0.65 else EMERALD, prog)
    draw.rectangle([0, 0, bar_w, 8], fill=bar_col)

    draw.text((SAFE_LEFT, 96), "@deploy.sys", font=fonts.mono_bold, fill=CYAN)

    pill_text = pillar.upper()
    bbox = draw.textbbox((0, 0), pill_text, font=fonts.badge)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 22, 10
    x1 = SAFE_RIGHT
    x0 = x1 - tw - pad_x * 2
    y0 = 88
    y1 = y0 + th + pad_y * 2
    draw.rounded_rectangle([x0, y0, x1, y1], radius=(y1 - y0) // 2, fill=(15, 23, 42), outline=SLATE_BORDER, width=2)
    draw.text((x0 + pad_x, y0 + pad_y - bbox[1]), pill_text, font=fonts.badge, fill=MUTED)


def draw_callout(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    y0: int,
    lines: list[str],
    accent: tuple[int, int, int],
    *,
    height: int = 165,
) -> None:
    """Draw left-accent summary callout card."""
    draw.rounded_rectangle(
        [SAFE_LEFT, y0, SAFE_RIGHT, y0 + height],
        radius=20,
        fill=SLATE_CARD,
        outline=SLATE_BORDER,
        width=2,
    )
    draw.rounded_rectangle([SAFE_LEFT, y0 + 8, SAFE_LEFT + 9, y0 + height - 8], radius=4, fill=accent)
    wrapped: list[str] = []
    for raw in lines:
        wrapped.extend(wrap_text(draw, raw, fonts.body, CONTENT_W - 84))
    wrapped = wrapped[:3]
    line_h = 42
    ty = y0 + (height - len(wrapped) * line_h) // 2 - 2
    for idx, line in enumerate(wrapped):
        draw_centered_text(draw, ty + idx * line_h, line, fonts.body, WHITE, cx=WIDTH // 2 + 4)


def draw_node_box(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    title: str,
    subtitle: str = "",
    *,
    border: tuple[int, int, int] = SLATE_BORDER,
    fill: tuple[int, int, int] = SLATE_CARD,
    title_color: tuple[int, int, int] = WHITE,
    sub_color: tuple[int, int, int] = MUTED,
    border_w: int = 2,
) -> tuple[int, int]:
    """Draw centered architecture box and return its bottom-center anchor."""
    draw.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=fill, outline=border, width=border_w)
    cx = (x0 + x1) // 2
    max_w = (x1 - x0) - 28
    t_str = fit_text(draw, title, fonts.body_bold, max_w)
    if subtitle:
        s_str = fit_text(draw, subtitle, fonts.small, max_w)
        draw_centered_text(draw, y0 + (y1 - y0) // 2 - 34, t_str, fonts.body_bold, title_color, cx=cx)
        draw_centered_text(draw, y0 + (y1 - y0) // 2 + 8, s_str, fonts.small, sub_color, cx=cx)
    else:
        draw_centered_text(draw, y0 + (y1 - y0) // 2 - 18, t_str, fonts.body_bold, title_color, cx=cx)
    return cx, y1


def draw_lock_badge(draw: ImageDraw.ImageDraw, cx: int, cy: int, color: tuple[int, int, int] = EMERALD) -> None:
    """Draw small padlock badge for encrypted passthrough packet animation."""
    draw.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(10, 20, 32), outline=color, width=3)
    draw.arc([cx - 8, cy - 13, cx + 8, cy + 1], start=180, end=360, fill=color, width=3)
    draw.rounded_rectangle([cx - 10, cy - 3, cx + 10, cy + 11], radius=3, fill=color)


def draw_scene_header(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    y_base: int,
    title: str,
    subtitle: str,
    *,
    title_color: tuple[int, int, int] = CYAN,
    badge: str | None = None,
    badge_color: tuple[int, int, int] = CYAN,
) -> int:
    """Draw consistent scene header and return next available y coordinate."""
    y = y_base
    if badge:
        draw_pill(draw, WIDTH // 2, y, badge, fonts.badge, badge_color, WHITE, fill=SLATE_CARD)
        y += 66
    title_lines = wrap_text(draw, title, fonts.h1, CONTENT_W)
    for line in title_lines[:2]:
        draw_centered_text(draw, y, line, fonts.h1, title_color)
        y += 72
    if subtitle:
        sub_lines = wrap_text(draw, subtitle, fonts.body_bold, CONTENT_W - 40)
        y += 12
        for line in sub_lines[:2]:
            draw_centered_text(draw, y, line, fonts.body_bold, WHITE)
            y += 42
    return y + 32


# ---------------------------------------------------------------------------
# Data structures for composable scenes
# ---------------------------------------------------------------------------

@dataclass
class FlowNode:
    title: str
    subtitle: str = ""
    color: tuple[int, int, int] = SLATE_BORDER


@dataclass
class FlowCase:
    badge_label: str
    payload_text: str
    accent: tuple[int, int, int]
    target_idx: int
    mid_idx: int = 0
    callout: str = ""


@dataclass
class SceneSpec:
    kind: str
    duration_sec: float
    renderer: Callable[[ImageDraw.ImageDraw, FontSet, float, float], None]


def render_hook_compare(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    local_t: float,
    dur: float,
    *,
    headline_top: str,
    headline_accent: str,
    subtitle: str,
    left_title: str,
    left_sub: str,
    right_title: str,
    right_sub: str,
    vs_label: str = "vs",
    bar_color: tuple[int, int, int] = VIOLET,
    left_accent: tuple[int, int, int] = CYAN,
    right_accent: tuple[int, int, int] = VIOLET,
    footer_note: str = "",
) -> None:
    """Scene 1: Bold conceptual hook + side-by-side preview cards."""
    enter = ease_out_cubic(local_t / 0.5)
    y_off = int((1.0 - enter) * 40)

    top_lines = wrap_text(draw, headline_top, fonts.hero, CONTENT_W)
    y = 430 + y_off
    for line in top_lines[:2]:
        draw_centered_text(draw, y, line, fonts.hero, WHITE)
        y += 88

    acc_lines = wrap_text(draw, headline_accent, fonts.hero, CONTENT_W)
    for line in acc_lines[:2]:
        draw_centered_text(draw, y, line, fonts.hero, CYAN)
        y += 88

    bar_p = ease_out_cubic((local_t - 0.15) / 0.5)
    bar_half = int(280 * bar_p)
    if bar_half > 8:
        draw.rounded_rectangle([WIDTH // 2 - bar_half, y + 12, WIDTH // 2 + bar_half, y + 20], radius=4, fill=bar_color)

    sub_y = y + 66
    sub_lines = wrap_text(draw, subtitle, fonts.h3, CONTENT_W - 60)[:3]
    for idx, line in enumerate(sub_lines):
        draw_centered_text(draw, sub_y + idx * 46, line, fonts.h3, MUTED)

    card_p = ease_out_cubic((local_t - 0.35) / 0.55)
    cy0 = max(1040, sub_y + len(sub_lines) * 46 + 52) + int((1.0 - card_p) * 35)
    cy1 = cy0 + 195
    draw_node_box(
        draw, fonts, 108, cy0, 468, cy1,
        left_title, left_sub,
        border=lerp_color(SLATE_BORDER, left_accent, card_p),
        fill=SLATE_CARD,
        border_w=3,
    )
    draw_centered_text(draw, (cy0 + cy1) // 2 - 18, vs_label, fonts.body_bold, MUTED, cx=WIDTH // 2)
    draw_node_box(
        draw, fonts, 612, cy0, 972, cy1,
        right_title, right_sub,
        border=lerp_color(SLATE_BORDER, right_accent, card_p),
        fill=SLATE_CARD,
        border_w=3,
    )

    if footer_note and local_t > 0.8:
        draw_centered_text(draw, cy1 + 54, footer_note, fonts.small, DIM)


def render_architecture_flow(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    local_t: float,
    dur: float,
    *,
    title: str,
    subtitle: str,
    title_color: tuple[int, int, int] = CYAN,
    top_node: FlowNode | None = None,
    mid_nodes: list[FlowNode] | None = None,
    bot_nodes: list[FlowNode] | None = None,
    cases: list[FlowCase] | None = None,
    default_callout: list[str] | None = None,
    packet_style: str = "dot",  # "dot" or "lock"
    callout_accent: tuple[int, int, int] = CYAN,
) -> None:
    """Scenes 2-4: Multi-tier animated topology with live scenario cycling."""
    enter = ease_out_cubic(local_t / 0.4)
    y_off = int((1.0 - enter) * 28)

    y = draw_scene_header(draw, fonts, 210 + y_off, title, subtitle, title_color=title_color)

    mids = mid_nodes or []
    bots = bot_nodes or []
    active_cases = cases or [FlowCase("", "", title_color, 0, 0, "")]
    n_cases = len(active_cases)
    seg = dur / n_cases
    case_idx = min(n_cases - 1, int(local_t / seg))
    case = active_cases[case_idx]
    case_t = (local_t - case_idx * seg) / max(0.2, seg)

    # Top card or live request inspection box
    if case.payload_text:
        req_y0 = y + 8
        req_y1 = req_y0 + 145
        draw.rounded_rectangle(
            [140, req_y0, WIDTH - 140, req_y1],
            radius=20,
            fill=SLATE_DARK,
            outline=case.accent,
            width=3,
        )
        draw.text((178, req_y0 + 22), fit_text(draw, case.badge_label, fonts.small, CONTENT_W - 220), font=fonts.small, fill=MUTED)
        draw.text((178, req_y0 + 68), fit_text(draw, case.payload_text, fonts.mono_bold, CONTENT_W - 220), font=fonts.mono_bold, fill=case.accent)
        top_anchor = (WIDTH // 2, req_y1)
        next_y = req_y1 + 65
    elif top_node is not None:
        ty0, ty1 = y + 10, y + 115
        top_anchor = draw_node_box(
            draw, fonts, 310, ty0, WIDTH - 310, ty1,
            top_node.title, top_node.subtitle,
            border=top_node.color, fill=SLATE_CARD, border_w=2,
        )
        next_y = ty1 + 65
    else:
        top_anchor = (WIDTH // 2, y + 10)
        next_y = y + 40

    # Middle tier (1 or 2 hubs)
    mid_top_anchors: list[tuple[int, int]] = []
    mid_bot_anchors: list[tuple[int, int]] = []
    if len(mids) == 1:
        my0, my1 = next_y, next_y + 135
        mx0, mx1 = 190, WIDTH - 190
        m_border = mids[0].color if mids[0].color != SLATE_BORDER else title_color
        draw.line([top_anchor, (WIDTH // 2, my0)], fill=SLATE_BORDER, width=4)
        mid_top_anchors.append((WIDTH // 2, my0))
        mid_bot_anchors.append(
            draw_node_box(draw, fonts, mx0, my0, mx1, my1, mids[0].title, mids[0].subtitle, border=m_border, border_w=3)
        )
        bot_y0 = my1 + 125
    elif len(mids) == 2:
        my0, my1 = next_y, next_y + 130
        gap = 36
        w = (CONTENT_W - gap) // 2
        left_x0, left_x1 = SAFE_LEFT, SAFE_LEFT + w
        right_x0, right_x1 = left_x1 + gap, SAFE_RIGHT
        for mi, (bx0, bx1, mn) in enumerate(((left_x0, left_x1, mids[0]), (right_x0, right_x1, mids[1]))):
            bcx = (bx0 + bx1) // 2
            active_m = mi == case.mid_idx
            draw.line([top_anchor, (bcx, my0)], fill=case.accent if active_m else SLATE_BORDER, width=4 if active_m else 2)
            mid_top_anchors.append((bcx, my0))
            mid_bot_anchors.append(
                draw_node_box(
                    draw, fonts, bx0, my0, bx1, my1,
                    mn.title, mn.subtitle,
                    border=mn.color if mn.color != SLATE_BORDER else VIOLET,
                    border_w=3 if active_m else 2,
                )
            )
        bot_y0 = my1 + 125
    else:
        mid_top_anchors = [top_anchor]
        mid_bot_anchors = [top_anchor]
        bot_y0 = next_y + 60

    # Bottom tier (2 or 3 targets)
    bot_centers: list[tuple[int, int]] = []
    if bots:
        n_b = len(bots)
        gap = 26
        bw = (CONTENT_W - gap * (n_b - 1)) // n_b
        by0, by1 = bot_y0, bot_y0 + 135
        for bi, bn in enumerate(bots):
            bx0 = SAFE_LEFT + bi * (bw + gap)
            bx1 = bx0 + bw
            bcx = (bx0 + bx1) // 2
            bot_centers.append((bcx, by0))
            is_target = bi == case.target_idx and case_t >= 0.45
            # Draw edges from all mid anchors (cross-mesh if 2 mids, single fan-out if 1 mid)
            for mi, ma in enumerate(mid_bot_anchors):
                is_active_edge = is_target and (len(mid_bot_anchors) == 1 or mi == case.mid_idx)
                draw.line(
                    [ma, (bcx, by0)],
                    fill=case.accent if is_active_edge else SLATE_BORDER,
                    width=4 if is_active_edge else 2,
                )
            draw_node_box(
                draw, fonts, bx0, by0, bx1, by1,
                bn.title, bn.subtitle,
                border=case.accent if is_target else bn.color,
                fill=SLATE_CARD,
                border_w=3 if is_target else 2,
            )
        callout_y = by1 + 95
    else:
        callout_y = bot_y0 + 50

    # Animated traveling packet along top -> mid_top -> mid_bot -> target
    m_idx = min(len(mid_top_anchors) - 1, case.mid_idx)
    dst_m_top = mid_top_anchors[m_idx]
    src_m_bot = mid_bot_anchors[m_idx]
    if bot_centers:
        dst_b = bot_centers[min(len(bot_centers) - 1, case.target_idx)]
        if case_t < 0.42:
            p = ease_in_out_cubic(case_t / 0.42)
            px = int(top_anchor[0] + (dst_m_top[0] - top_anchor[0]) * p)
            py = int(top_anchor[1] + (dst_m_top[1] - top_anchor[1]) * p)
        else:
            p = ease_in_out_cubic((case_t - 0.42) / 0.48)
            px = int(src_m_bot[0] + (dst_b[0] - src_m_bot[0]) * p)
            py = int(src_m_bot[1] + (dst_b[1] - src_m_bot[1]) * p)

        if packet_style == "lock":
            draw_lock_badge(draw, px, py, EMERALD)
        else:
            draw.ellipse([px - 14, py - 14, px + 14, py + 14], fill=case.accent, outline=WHITE, width=2)

    # Bottom callout
    callout_lines = [case.callout] if case.callout else (default_callout or [])
    if callout_lines:
        draw_callout(draw, fonts, min(callout_y, 1390), callout_lines, case.accent if case.callout else callout_accent)


def render_failure_flow(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    local_t: float,
    dur: float,
    *,
    title: str,
    subtitle: str,
    steps: list[tuple[str, str, tuple[int, int, int]]],
    metric_badge: str = "",
    callout: list[str] | None = None,
) -> None:
    """Scene: Animated production breakdown showing cause -> cascade -> outage."""
    enter = ease_out_cubic(local_t / 0.4)
    y_off = int((1.0 - enter) * 28)
    y = draw_scene_header(
        draw, fonts, 200 + y_off, title, subtitle,
        title_color=CORAL, badge="WHY THIS BREAKS IN PROD", badge_color=CORAL,
    )

    n = min(4, len(steps))
    card_h = 148 if n <= 3 else 124
    gap = 46 if n <= 3 else 36
    for idx, (st_title, st_desc, accent) in enumerate(steps[:4]):
        appear = ease_out_cubic((local_t - idx * 0.65) / 0.45)
        if appear <= 0:
            continue
        cy0 = y + idx * (card_h + gap) + int((1.0 - appear) * 25)
        cy1 = cy0 + card_h
        if idx > 0:
            prev_bot = cy0 - gap
            draw.line([(WIDTH // 2, prev_bot), (WIDTH // 2, cy0)], fill=accent, width=4)
            draw.polygon(
                [(WIDTH // 2 - 9, cy0 - 12), (WIDTH // 2 + 9, cy0 - 12), (WIDTH // 2, cy0 - 1)],
                fill=accent,
            )
        draw.rounded_rectangle(
            [SAFE_LEFT, cy0, SAFE_RIGHT, cy1],
            radius=20, fill=SLATE_CARD, outline=accent, width=2,
        )
        # Step indicator dot
        draw.ellipse([SAFE_LEFT + 28, cy0 + card_h // 2 - 14, SAFE_LEFT + 56, cy0 + card_h // 2 + 14], fill=accent)
        draw.text((SAFE_LEFT + 78, cy0 + 22), fit_text(draw, st_title, fonts.body_bold, CONTENT_W - 110), font=fonts.body_bold, fill=WHITE)
        wrapped = wrap_text(draw, st_desc, fonts.small, CONTENT_W - 110)
        for li, line in enumerate(wrapped[:2]):
            draw.text((SAFE_LEFT + 78, cy0 + 64 + li * 34), line, font=fonts.small, fill=MUTED)

    if metric_badge and local_t > 1.8:
        pill_y = y + n * (card_h + gap) - gap + 36
        draw_pill(draw, WIDTH // 2, min(pill_y, 1330), metric_badge, fonts.small_bold, CORAL, CORAL, fill=(45, 18, 26))

    if callout:
        draw_callout(draw, fonts, 1410, callout, CORAL)


def render_layer_compare(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    local_t: float,
    dur: float,
    *,
    title: str,
    subtitle: str,
    bad_heading: str,
    bad_rows: list[tuple[str, str, bool]],  # (label, status, is_alert)
    good_heading: str,
    good_rows: list[tuple[str, str, bool]],  # (label, status, is_good)
    callout: list[str] | None = None,
) -> None:
    """Scene: Side-by-side / stacked visual comparison of Bad vs Production pattern."""
    enter = ease_out_cubic(local_t / 0.4)
    y_off = int((1.0 - enter) * 28)
    y = draw_scene_header(draw, fonts, 200 + y_off, title, subtitle, title_color=CYAN)

    # Top panel: Broken / Naive pattern
    p1 = ease_out_cubic((local_t - 0.15) / 0.45)
    b_y0 = y + int((1.0 - p1) * 25)
    b_h = 84 + len(bad_rows[:4]) * 68 + 18
    draw.rounded_rectangle([SAFE_LEFT, b_y0, SAFE_RIGHT, b_y0 + b_h], radius=22, fill=SLATE_CARD_ALT, outline=CORAL, width=2)
    draw.text((SAFE_LEFT + 28, b_y0 + 22), bad_heading, font=fonts.body_bold, fill=CORAL)
    for idx, (lbl, stat, is_alert) in enumerate(bad_rows[:4]):
        ry = b_y0 + 76 + idx * 68
        col = CORAL if is_alert else MUTED
        draw.rounded_rectangle([SAFE_LEFT + 24, ry, SAFE_RIGHT - 24, ry + 54], radius=12, fill=(32, 20, 32) if is_alert else SLATE_CARD, outline=col if is_alert else SLATE_BORDER, width=2)
        draw.text((SAFE_LEFT + 44, ry + 13), fit_text(draw, lbl, fonts.mono, 540), font=fonts.mono, fill=WHITE)
        sb = draw.textbbox((0, 0), stat, font=fonts.small_bold)
        draw.text((SAFE_RIGHT - 44 - (sb[2] - sb[0]), ry + 13), stat, font=fonts.small_bold, fill=col)

    # Bottom panel: Production pattern
    p2 = ease_out_cubic((local_t - 1.1) / 0.5)
    if p2 > 0:
        g_y0 = b_y0 + b_h + 36 + int((1.0 - p2) * 30)
        g_h = 84 + len(good_rows[:4]) * 68 + 18
        draw.rounded_rectangle([SAFE_LEFT, g_y0, SAFE_RIGHT, g_y0 + g_h], radius=22, fill=SLATE_CARD, outline=EMERALD, width=3)
        draw.text((SAFE_LEFT + 28, g_y0 + 22), good_heading, font=fonts.body_bold, fill=EMERALD)
        for idx, (lbl, stat, is_good) in enumerate(good_rows[:4]):
            ry = g_y0 + 76 + idx * 68
            col = EMERALD if is_good else CYAN
            draw.rounded_rectangle([SAFE_LEFT + 24, ry, SAFE_RIGHT - 24, ry + 54], radius=12, fill=(14, 38, 38) if is_good else SLATE_DARK, outline=col, width=2)
            draw.text((SAFE_LEFT + 44, ry + 13), fit_text(draw, lbl, fonts.mono, 540), font=fonts.mono, fill=WHITE)
            sb = draw.textbbox((0, 0), stat, font=fonts.small_bold)
            draw.text((SAFE_RIGHT - 44 - (sb[2] - sb[0]), ry + 13), stat, font=fonts.small_bold, fill=col)

    if callout:
        draw_callout(draw, fonts, 1410, callout, EMERALD)


def render_timeline_sequence(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    local_t: float,
    dur: float,
    *,
    title: str,
    subtitle: str,
    badge: str = "EXECUTION FLOW",
    steps: list[tuple[str, str, str]],  # (tag, headline, detail)
    accent: tuple[int, int, int] = CYAN,
    callout: list[str] | None = None,
) -> None:
    """Scene: Progressive step-by-step lifecycle / cutover timeline."""
    enter = ease_out_cubic(local_t / 0.4)
    y_off = int((1.0 - enter) * 26)
    y = draw_scene_header(draw, fonts, 200 + y_off, title, subtitle, title_color=accent, badge=badge, badge_color=accent)

    n = min(5, len(steps))
    step_span = (dur - 0.8) / max(1, n)
    active_idx = min(n - 1, int(max(0.0, local_t - 0.2) / step_span))
    row_h = 152 if n <= 4 else 128
    gap = 26 if n <= 4 else 20

    # Vertical spine line
    line_x = SAFE_LEFT + 44
    if n > 1:
        top_cy = y + row_h // 2
        bot_cy = y + (n - 1) * (row_h + gap) + row_h // 2
        draw.line([(line_x, top_cy), (line_x, bot_cy)], fill=SLATE_BORDER, width=4)
        prog_y = int(top_cy + (bot_cy - top_cy) * min(1.0, (local_t - 0.2) / max(0.5, dur - 1.0)))
        draw.line([(line_x, top_cy), (line_x, max(top_cy, prog_y))], fill=EMERALD, width=5)

    for idx, (tag, head, detail) in enumerate(steps[:5]):
        cy0 = y + idx * (row_h + gap)
        cy1 = cy0 + row_h
        is_done = idx < active_idx
        is_curr = idx == active_idx
        node_col = EMERALD if is_done else (accent if is_curr else SLATE_BORDER)
        card_col = accent if is_curr else (EMERALD_DIM if is_done else SLATE_BORDER)

        draw.rounded_rectangle(
            [SAFE_LEFT + 90, cy0, SAFE_RIGHT, cy1],
            radius=18,
            fill=SLATE_CARD if (is_curr or is_done) else SLATE_CARD_ALT,
            outline=card_col,
            width=3 if is_curr else 2,
        )
        cy_mid = (cy0 + cy1) // 2
        draw.ellipse([line_x - 24, cy_mid - 24, line_x + 24, cy_mid + 24], fill=SLATE_DARK, outline=node_col, width=4)
        draw_centered_text(draw, cy_mid - 15, str(idx + 1), fonts.small_bold, WHITE if (is_curr or is_done) else MUTED, cx=line_x)

        # Tag pill on top-right inside card
        tag_str = fit_text(draw, tag, fonts.mono_sm, 240)
        tb = draw.textbbox((0, 0), tag_str, font=fonts.mono_sm)
        draw.text((SAFE_RIGHT - 24 - (tb[2] - tb[0]), cy0 + 20), tag_str, font=fonts.mono_sm, fill=node_col)

        draw.text((SAFE_LEFT + 118, cy0 + 18), fit_text(draw, head, fonts.body_bold, CONTENT_W - 360), font=fonts.body_bold, fill=WHITE)
        wrapped = wrap_text(draw, detail, fonts.small, CONTENT_W - 144)
        for li, line in enumerate(wrapped[:2]):
            draw.text((SAFE_LEFT + 118, cy0 + 60 + li * 32), line, font=fonts.small, fill=MUTED if not is_curr else WHITE)

    if callout:
        draw_callout(draw, fonts, 1410, callout, accent)


def render_code_terminal(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    local_t: float,
    dur: float,
    *,
    title: str,
    subtitle: str,
    filename: str,
    code_lines: list[tuple[str, str]],  # (line_text, role: "normal"|"accent"|"comment"|"ok")
    verify_cmd: str = "",
    verify_out: str = "",
) -> None:
    """Scene: Syntax-tinted production config / CLI walkthrough with verification."""
    enter = ease_out_cubic(local_t / 0.4)
    y_off = int((1.0 - enter) * 26)
    y = draw_scene_header(draw, fonts, 200 + y_off, title, subtitle, title_color=CYAN, badge="PRODUCTION CONFIG", badge_color=CYAN)

    term_y0 = y + 6
    n_lines = min(13, len(code_lines))
    term_h = max(480, 110 + n_lines * 42)
    term_y1 = min(1270, term_y0 + term_h)

    draw.rounded_rectangle([SAFE_LEFT, term_y0, SAFE_RIGHT, term_y1], radius=22, fill=SLATE_DARK, outline=SLATE_BORDER, width=2)
    for idx, col in enumerate((CORAL, AMBER, EMERALD)):
        draw.ellipse([SAFE_LEFT + 28 + idx * 28, term_y0 + 24, SAFE_LEFT + 42 + idx * 28, term_y0 + 38], fill=col)
    draw.text((SAFE_LEFT + 132, term_y0 + 18), filename, font=fonts.small_bold, fill=MUTED)
    draw.line([(SAFE_LEFT, term_y0 + 62), (SAFE_RIGHT, term_y0 + 62)], fill=SLATE_BORDER, width=2)

    reveal_count = max(1, min(n_lines, int(1 + (local_t / max(0.5, dur * 0.55)) * n_lines)))
    role_colors = {
        "normal": WHITE,
        "accent": CYAN,
        "highlight": AMBER,
        "comment": DIM,
        "ok": EMERALD,
    }
    for idx in range(reveal_count):
        line_text, role = code_lines[idx]
        ly = term_y0 + 84 + idx * 42
        if ly + 36 > term_y1 - 14:
            break
        if role in ("accent", "highlight"):
            draw.rounded_rectangle([SAFE_LEFT + 16, ly - 4, SAFE_RIGHT - 16, ly + 34], radius=8, fill=(20, 34, 58))
        col = role_colors.get(role, WHITE)
        draw.text((SAFE_LEFT + 30, ly), fit_text(draw, line_text, fonts.mono, CONTENT_W - 64), font=fonts.mono, fill=col)

    if verify_cmd:
        vy0 = term_y1 + 32
        vy1 = vy0 + 148
        draw.rounded_rectangle([SAFE_LEFT, vy0, SAFE_RIGHT, vy1], radius=20, fill=SLATE_CARD, outline=EMERALD if local_t > dur * 0.6 else SLATE_BORDER, width=2)
        cmd_str = f"$ {verify_cmd}"
        max_cmd_w = CONTENT_W - 56
        if draw.textlength(cmd_str, font=fonts.mono_bold) <= max_cmd_w:
            cmd_font = fonts.mono_bold
        elif draw.textlength(cmd_str, font=fonts.mono) <= max_cmd_w:
            cmd_font = fonts.mono
        else:
            cmd_font = fonts.mono_sm
        draw.text((SAFE_LEFT + 28, vy0 + 22), fit_text(draw, cmd_str, cmd_font, max_cmd_w), font=cmd_font, fill=CYAN)
        if verify_out and local_t > dur * 0.55:
            draw.text((SAFE_LEFT + 28, vy0 + 80), fit_text(draw, verify_out, fonts.mono, CONTENT_W - 56), font=fonts.mono, fill=EMERALD)


def render_decision_matrix(
    draw: ImageDraw.ImageDraw,
    fonts: FontSet,
    local_t: float,
    dur: float,
    *,
    title: str,
    card_a_title: str,
    card_a_accent: tuple[int, int, int],
    card_a_items: list[str],
    card_b_title: str,
    card_b_accent: tuple[int, int, int],
    card_b_items: list[str],
    mono_rows: list[tuple[str, str, str]],  # (tag, key, summary)
    cta_text: str = "Save this  •  @deploy.sys",
) -> None:
    """Scene 5/6: High-contrast decision matrix + quick-reference strip + CTA pill."""
    enter = ease_out_cubic(local_t / 0.45)
    y_off = int((1.0 - enter) * 28)

    y = 215 + y_off
    for line in wrap_text(draw, title, fonts.h1, CONTENT_W)[:2]:
        draw_centered_text(draw, y, line, fonts.h1, WHITE)
        y += 72

    def _draw_card(cy0: int, c_title: str, accent: tuple[int, int, int], items: list[str], delay: float) -> int:
        p = ease_out_cubic((local_t - delay) / 0.45)
        if p <= 0:
            return cy0 + 340
        oy = cy0 + int((1.0 - p) * 24)
        ch = 88 + len(items[:3]) * 76 + 16
        draw.rounded_rectangle([SAFE_LEFT, oy, SAFE_RIGHT, oy + ch], radius=24, fill=SLATE_CARD, outline=accent, width=3)
        draw.text((SAFE_LEFT + 34, oy + 26), fit_text(draw, c_title, fonts.h3, CONTENT_W - 68), font=fonts.h3, fill=accent)
        for idx, item in enumerate(items[:3]):
            iy = oy + 88 + idx * 76
            draw.ellipse([SAFE_LEFT + 36, iy + 14, SAFE_LEFT + 48, iy + 26], fill=accent)
            wrapped = wrap_text(draw, item, fonts.body, CONTENT_W - 104)
            for li, line in enumerate(wrapped[:2]):
                draw.text((SAFE_LEFT + 66, iy + li * 36), line, font=fonts.body, fill=WHITE)
        return oy + ch

    a_bot = _draw_card(y + 34, card_a_title, card_a_accent, card_a_items, 0.05)
    b_bot = _draw_card(a_bot + 28, card_b_title, card_b_accent, card_b_items, 0.25)

    # Compact monospace quick-ref strip
    if mono_rows:
        mp = ease_out_cubic((local_t - 0.5) / 0.45)
        if mp > 0:
            my0 = b_bot + 28 + int((1.0 - mp) * 20)
            mh = 26 + len(mono_rows[:2]) * 48
            draw.rounded_rectangle([SAFE_LEFT, my0, SAFE_RIGHT, my0 + mh], radius=18, fill=SLATE_DARK, outline=SLATE_BORDER, width=2)
            for idx, (tag, key, val) in enumerate(mono_rows[:2]):
                ry = my0 + 22 + idx * 48
                t_col = card_a_accent if idx == 0 else card_b_accent
                draw.text((SAFE_LEFT + 30, ry), tag, font=fonts.mono_bold, fill=t_col)
                draw.text((SAFE_LEFT + 145, ry), fit_text(draw, key, fonts.mono, 330), font=fonts.mono, fill=MUTED)
                draw.text((SAFE_LEFT + 495, ry), fit_text(draw, val, fonts.mono_bold, CONTENT_W - 525), font=fonts.mono_bold, fill=t_col)
            b_bot = my0 + mh

    cta_p = ease_out_cubic((local_t - 1.0) / 0.5)
    if cta_p > 0:
        cta_y = min(1455, b_bot + 36 + int((1.0 - cta_p) * 20))
        draw_pill(draw, WIDTH // 2, cta_y, cta_text, fonts.h3, CYAN, SLATE_DARK, fill=CYAN, pad_x=44, pad_y=18)


@dataclass
class Storyboard:
    """Complete multi-scene Reel specification with variable total duration."""

    topic_id: str
    pillar: str
    scenes: list[SceneSpec] = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        return sum(s.duration_sec for s in self.scenes)

    @property
    def scene_starts(self) -> list[float]:
        starts: list[float] = []
        acc = 0.0
        for s in self.scenes:
            starts.append(acc)
            acc += s.duration_sec
        return starts

    def scaled(self, target_duration: float) -> "Storyboard":
        """Proportionally scale all scene durations to match target_duration."""
        cur = self.total_duration
        if cur <= 0 or target_duration <= 0:
            return self
        factor = target_duration / cur
        return Storyboard(
            topic_id=self.topic_id,
            pillar=self.pillar,
            scenes=[
                SceneSpec(kind=s.kind, duration_sec=s.duration_sec * factor, renderer=s.renderer)
                for s in self.scenes
            ],
        )

    def render_frame(self, base_bg: Image.Image, fonts: FontSet, t: float) -> Image.Image:
        """Render a single composited frame at timestamp t (seconds)."""
        total = max(0.1, self.total_duration)
        clamped_t = max(0.0, min(total - 1e-4, t))

        acc = 0.0
        active_scene = self.scenes[-1]
        local_t = 0.0
        for s in self.scenes:
            if clamped_t < acc + s.duration_sec or s is self.scenes[-1]:
                active_scene = s
                local_t = max(0.0, clamped_t - acc)
                break
            acc += s.duration_sec

        img = base_bg.copy()
        draw = ImageDraw.Draw(img)
        active_scene.renderer(draw, fonts, local_t, active_scene.duration_sec)

        # Smooth fade-out at end of each scene except the final hold
        fade_win = min(0.28, active_scene.duration_sec * 0.15)
        remaining = active_scene.duration_sec - local_t
        if active_scene is not self.scenes[-1] and remaining < fade_win:
            alpha = max(0.08, remaining / fade_win)
            img = Image.blend(base_bg, img, alpha)
            draw = ImageDraw.Draw(img)

        draw_chrome(draw, fonts, clamped_t, total, self.pillar)
        return img
