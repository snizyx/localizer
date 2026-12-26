#!/usr/bin/env python3
"""Regenerates the social images and favicon.ico from the brand assets.

    uv run --with pillow python site/scripts/images.py

Writes
- site/public/og.png (1200×630), the link preview of every page on locale.dev;
- brand/social-preview.png (1280×640), the same card for the GitHub repository's social preview, which is
  uploaded by hand (Settings → General → Social preview; GitHub has no API for it);
- site/public/favicon.ico (16, 32 and 48 px, from brand/logo-512.png).

The card shows the mark, the name, the tagline and the domain next to a terminal that prints a CLI's help in
Japanese (the home page's hero), on the site's dark background. Text is set in the first font of each list
that is present on the machine, so the images differ slightly between systems; the committed files were
made on macOS with SF Pro, SF Mono and Hiragino Sans.
"""

from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "brand"
PUBLIC = ROOT / "site" / "public"

BACKGROUND = "#17181c"  # Starlight's dark --sl-color-black, hsl(224 10% 10%)
NAME = "#ffffff"
TAGLINE = "#c7d2fe"  # --sl-color-accent-high in the dark theme
SUBTITLE = "#9ca3af"
DOMAIN = "#a5b4fc"  # the prompt color in the home page's terminal
# The home page's terminal (.hero-term in site/src/styles/custom.css).
TERM_BACKGROUND = "#0f172a"
TERM_BAR = "#1e293b"
TERM_DOT = "#475569"
TERM_BORDER = "#334155"
TERM_TEXT = "#e2e8f0"
TERM_PROMPT = DOMAIN

# The hero's terminal, line by line: the prompt is drawn in TERM_PROMPT.
TERMINAL = [
    "$ LANG=ja_JP.UTF-8 taskctl --help",
    "taskctl は小さなタスクリストを管理します。",
    "",
    "使い方:",
    "  taskctl [command]",
    "",
    "利用可能なコマンド:",
    "  add         タスクを追加します。",
    "  done        タスクを完了にします。",
    "  list        タスクを一覧表示します。",
]

# A face is a path and either a collection index or a variable-font instance.
# (bold, regular) pairs for the name and the tagline.
SANS = [
    (("/System/Library/Fonts/SFNS.ttf", "Bold"), ("/System/Library/Fonts/SFNS.ttf", "Regular")),  # macOS
    (("/System/Library/Fonts/HelveticaNeue.ttc", 1), ("/System/Library/Fonts/HelveticaNeue.ttc", 0)),
    (
        ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", None),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", None),
    ),
    (
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None),  # Debian, Ubuntu
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", None),
    ),
    (
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", None),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", None),
    ),
]
# The terminal's Latin text.
MONO = [
    ("/System/Library/Fonts/SFNSMono.ttf", "Regular"),  # macOS
    ("/System/Library/Fonts/Menlo.ttc", 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", None),  # Debian, Ubuntu
    ("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf", None),
]
# The terminal's Japanese text (wide characters).
CJK = [
    ("/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc", 0),  # macOS: Hiragino Sans
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),  # Debian, Ubuntu: fonts-noto-cjk
    ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 0),  # Fedora, Arch
]


def load(face: tuple[str, int | str | None], size: int) -> ImageFont.FreeTypeFont:
    path, variant = face
    if isinstance(variant, int):
        return ImageFont.truetype(path, size, index=variant)
    font = ImageFont.truetype(path, size)
    if variant:
        font.set_variation_by_name(variant)
    return font


def first(faces, what: str):
    """The first face (or tuple of faces) of `faces` that loads, as a function of the size."""
    for candidate in faces:
        pair = candidate if isinstance(candidate[0], tuple) else (candidate,)
        try:
            for face in pair:
                load(face, 10)
        except OSError:
            continue
        if len(pair) == 1:
            return lambda size: load(pair[0], size)
        return tuple((lambda size, face=face: load(face, size)) for face in pair)
    sys.exit(f"images.py: none of the {what} fonts is installed; add one")


def fit(draw: ImageDraw.ImageDraw, text: str, font, size: int, width: int):
    """The font at `size`, or smaller if `text` would be wider than `width`."""
    while size > 12 and draw.textlength(text, font=font(size)) > width:
        size -= 1
    return font(size)


def wide(ch: str) -> bool:
    return unicodedata.east_asian_width(ch) in ("W", "F")


def runs(text: str):
    """`text` split into runs of narrow and wide characters: (is_wide, run)."""
    out: list[tuple[bool, str]] = []
    for ch in text:
        if out and out[-1][0] == wide(ch):
            out[-1] = (out[-1][0], out[-1][1] + ch)
        else:
            out.append((wide(ch), ch))
    return out


def line_width(draw, text: str, mono, cjk) -> float:
    return sum(draw.textlength(run, font=cjk if is_wide else mono) for is_wide, run in runs(text))


def draw_line(draw, x: float, baseline: float, text: str, mono, cjk, fill: str) -> None:
    """Draws `text` with Latin in `mono` and Japanese in `cjk`, on one baseline."""
    for is_wide, run in runs(text):
        font = cjk if is_wide else mono
        draw.text((x, baseline), run, font=font, fill=fill, anchor="ls")
        x += draw.textlength(run, font=font)


def card(width: int, height: int) -> Image.Image:
    """The social card at `width`×`height` (about 1.9:1 to 2:1)."""
    bold, regular = first(SANS, "sans-serif")
    mono_at, cjk_at = first(MONO, "monospace"), first(CJK, "Japanese")
    s = height / 630  # every size below is for a card 630 px high
    margin = round(72 * s)

    image = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(image)

    # The terminal, on the right: its font size is the largest at which the longest line fits.
    term_w = round(500 * s)
    term_x = width - margin - term_w
    pad = round(26 * s)
    size = round(21 * s)
    while size > 10 and max(line_width(draw, l, mono_at(size), cjk_at(size)) for l in TERMINAL) > term_w - 2 * pad:
        size -= 1
    mono, cjk = mono_at(size), cjk_at(size)
    leading = round(size * 1.6)
    bar = round(42 * s)
    term_h = bar + pad + leading * len(TERMINAL) + pad // 2
    term_y = (height - term_h) // 2
    radius = round(16 * s)
    box = (term_x, term_y, term_x + term_w, term_y + term_h)

    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (box[0], box[1] + round(18 * s), box[2], box[3] + round(18 * s)), radius, fill=(0, 0, 0, 150)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(round(24 * s)))
    image.paste(shadow, (0, 0), shadow)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(box, radius, fill=TERM_BACKGROUND, outline=TERM_BORDER, width=max(1, round(1.5 * s)))
    draw.rounded_rectangle((box[0], box[1], box[2], box[1] + bar), radius, fill=TERM_BAR, corners=(True, True, False, False))
    draw.line((box[0], box[1] + bar, box[2], box[1] + bar), fill=TERM_BORDER, width=max(1, round(1 * s)))
    dot = round(6 * s)
    for i in range(3):
        cx, cy = term_x + pad + i * round(22 * s), term_y + bar // 2
        draw.ellipse((cx - dot, cy - dot, cx + dot, cy + dot), fill=TERM_DOT)
    baseline = term_y + bar + pad + size
    for i, text in enumerate(TERMINAL):
        if i == 0 and text.startswith("$ "):
            draw.text((term_x + pad, baseline), "$", font=mono, fill=TERM_PROMPT, anchor="ls")
            draw_line(draw, term_x + pad + draw.textlength("$ ", font=mono), baseline, text[2:], mono, cjk, TERM_TEXT)
        else:
            draw_line(draw, term_x + pad, baseline, text, mono, cjk, TERM_TEXT)
        baseline += leading

    # The words, on the left.
    column = term_x - margin - round(48 * s)
    mark_size = round(96 * s)
    top = round(118 * s)
    mark = Image.open(BRAND / "logo-1024.png").convert("RGBA").resize((mark_size, mark_size), Image.LANCZOS)
    image.paste(mark, (margin, top), mark)
    name_x = margin + mark_size + round(26 * s)
    draw.text((name_x, top + mark_size // 2), "Localizer", font=fit(draw, "Localizer", bold, round(84 * s), column - (name_x - margin)), fill=NAME, anchor="lm")

    tagline = ["Your CLI, in your", "users’ language"]
    font = fit(draw, max(tagline, key=len), regular, round(52 * s), column)
    y = round(318 * s)
    for text in tagline:
        draw.text((margin, y), text, font=font, fill=TAGLINE, anchor="ls")
        y += round(62 * s)
    subtitle = "AI translations for Go and Python CLIs"
    draw.text((margin, round(436 * s)), subtitle, font=fit(draw, subtitle, regular, round(28 * s), column), fill=SUBTITLE, anchor="ls")
    draw.text((margin, height - margin), "locale.dev", font=bold(round(38 * s)), fill=DOMAIN, anchor="ls")
    return image


def save(image: Image.Image, out: Path) -> Path:
    image.save(out, optimize=True)
    return out


def favicon() -> Path:
    out = PUBLIC / "favicon.ico"
    logo = Image.open(BRAND / "logo-512.png").convert("RGBA")
    logo.save(out, sizes=[(16, 16), (32, 32), (48, 48)], bitmap_format="bmp")
    return out


if __name__ == "__main__":
    for path in (
        save(card(1200, 630), PUBLIC / "og.png"),
        save(card(1280, 640), BRAND / "social-preview.png"),
        favicon(),
    ):
        print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes)")
