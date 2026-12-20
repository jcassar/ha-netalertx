"""Draws the integration's logo, in the Cassar & Son Industries style (the CSI mark's green monitor, blue stand,
plug and two-tone bolt), with a small network (a hub and its devices, a new one ringed) on the screen for NetAlertX:

    python tools/gen_logo.py

Writes custom_components/netalertx/brand/icon.png (256 px) and icon@2x.png (512 px), the icon Home Assistant shows for
the integration, and images/logo_wordmark.png and logo_wordmark_dark.png (2048 x 512), the README's banner for light
and dark pages. Drawn 4 times larger, then reduced, for smooth edges. Needs Pillow and Windows' Segoe UI fonts.

Copyright (c) 2026 Cassar & Son Industries L.L.C.
SPDX-License-Identifier: GPL-3.0-or-later
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path("C:/Windows/Fonts")

# The CSI mark's colours, as ha-nagweb's logo uses them.
GREEN = (141, 198, 63, 255)
BLUE = (0, 87, 170, 255)
BLUE_STAND = (21, 101, 176, 255)
BLUE_LIGHT = (47, 115, 186, 255)
PAGE = (255, 255, 255, 255)
LINE_SOFT = (118, 163, 214, 255)
TITLE = {"light": BLUE, "dark": (110, 175, 245, 255)}
SUBTITLE = {"light": (70, 80, 92, 255), "dark": (200, 208, 216, 255)}

S = 4  # supersampling


def _p(points: list[tuple[float, float]], scale: float, dx: float = 0, dy: float = 0) -> list[tuple[float, float]]:
    return [((x + dx) * scale, (y + dy) * scale) for x, y in points]


def draw_mark(size: int) -> Image.Image:
    """The mark on a transparent square, size x size pixels (designed on a 512 grid)."""
    k = size * S / 512
    im = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def box(x0: float, y0: float, x1: float, y1: float) -> list[float]:
        return [x0 * k, y0 * k, x1 * k, y1 * k]

    # Stand: neck and base.
    d.rectangle(box(214, 384, 298, 436), fill=BLUE_STAND)
    d.rounded_rectangle(box(140, 424, 372, 472), radius=24 * k, fill=BLUE_STAND)

    # Screen: green frame, white page.
    d.rounded_rectangle(box(28, 52, 484, 392), radius=62 * k, fill=GREEN)
    d.rounded_rectangle(box(62, 86, 450, 358), radius=34 * k, fill=PAGE)

    # The network: a hub linked to four devices, the new one (top right) in green with a ring around it.
    hub = (196, 222)
    nodes = [(118, 142), (274, 142), (118, 302), (274, 302)]
    for x, y in nodes:
        d.line(_p([hub, (x, y)], k), fill=BLUE_LIGHT, width=round(12 * k))
    d.ellipse(box(hub[0] - 34, hub[1] - 34, hub[0] + 34, hub[1] + 34), fill=BLUE)
    for i, (x, y) in enumerate(nodes):
        if i == 1:
            d.ellipse(box(x - 34, y - 34, x + 34, y + 34), outline=GREEN, width=round(8 * k))
        d.ellipse(box(x - 22, y - 22, x + 22, y + 22), fill=GREEN if i == 1 else BLUE_STAND)

    # Plug on the frame's lower edge, as in the CSI mark: the cord is the frame, a gap shows the prongs.
    d.rectangle(box(346, 352, 404, 398), fill=PAGE)
    d.rounded_rectangle(box(296, 344, 350, 406), radius=14 * k, fill=GREEN)
    d.rounded_rectangle(box(346, 360, 392, 372), radius=6 * k, fill=GREEN)
    d.rounded_rectangle(box(346, 378, 392, 390), radius=6 * k, fill=GREEN)

    # The bolt, on the right of the screen, as in ha-piaware's mark.
    def bolt(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [((330 + (x - 182) * 0.56) * k, (112 + (y - 72) * 0.56) * k) for x, y in points]

    d.polygon(bolt([(262, 72), (352, 72), (298, 196), (360, 196), (196, 410), (240, 252), (182, 252)]), fill=BLUE_STAND)
    d.polygon(bolt([(262, 72), (310, 72), (252, 214), (182, 252)]), fill=BLUE_LIGHT)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def _f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _poly(points: list[tuple[float, float]], cw: bool = True) -> str:
    """A closed polygon, wound clockwise on screen (y down) or counterclockwise."""
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]))
    if (area > 0) != cw:
        points = points[::-1]
    return "M" + "L".join(f"{_f(x)} {_f(y)}" for x, y in points) + "Z"


def _rrect(x0: float, y0: float, x1: float, y1: float, r: float, cw: bool = True) -> str:
    """A rounded rectangle, clockwise or counterclockwise."""
    if cw:
        return (f"M{_f(x0 + r)} {_f(y0)}H{_f(x1 - r)}A{_f(r)} {_f(r)} 0 0 1 {_f(x1)} {_f(y0 + r)}V{_f(y1 - r)}"
                f"A{_f(r)} {_f(r)} 0 0 1 {_f(x1 - r)} {_f(y1)}H{_f(x0 + r)}A{_f(r)} {_f(r)} 0 0 1 {_f(x0)} {_f(y1 - r)}"
                f"V{_f(y0 + r)}A{_f(r)} {_f(r)} 0 0 1 {_f(x0 + r)} {_f(y0)}Z")
    return (f"M{_f(x0 + r)} {_f(y0)}A{_f(r)} {_f(r)} 0 0 0 {_f(x0)} {_f(y0 + r)}V{_f(y1 - r)}"
            f"A{_f(r)} {_f(r)} 0 0 0 {_f(x0 + r)} {_f(y1)}H{_f(x1 - r)}A{_f(r)} {_f(r)} 0 0 0 {_f(x1)} {_f(y1 - r)}"
            f"V{_f(y0 + r)}A{_f(r)} {_f(r)} 0 0 0 {_f(x1 - r)} {_f(y0)}Z")


def _circle(x: float, y: float, r: float, cw: bool = True) -> str:
    sweep = 1 if cw else 0
    return (f"M{_f(x - r)} {_f(y)}A{_f(r)} {_f(r)} 0 1 {sweep} {_f(x + r)} {_f(y)}"
            f"A{_f(r)} {_f(r)} 0 1 {sweep} {_f(x - r)} {_f(y)}Z")


def _bar(a: tuple[float, float], b: tuple[float, float], w: float) -> str:
    (x0, y0), (x1, y1) = a, b
    n = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / n * w / 2, (x1 - x0) / n * w / 2
    return _poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)])


def mark_path() -> str:
    """The mark in one color, as one SVG path on the 512 grid (nonzero fill: holes are wound the other way).

    It is the card's netalertx:logo icon, for the sidebar and anywhere Home Assistant takes an icon.
    """
    hub = (196, 222)
    nodes = [(118, 142), (274, 142), (118, 302), (274, 302)]

    def bolt(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(330 + (x - 182) * 0.56, 112 + (y - 72) * 0.56) for x, y in points]

    parts = [
        _poly([(214, 384), (298, 384), (298, 436), (214, 436)]),
        _rrect(140, 424, 372, 472, 24),
        _rrect(28, 52, 484, 392, 62),
        _rrect(62, 86, 450, 358, 34, cw=False),
        _poly([(346, 358), (404, 358), (404, 392), (346, 392)], cw=False),  # the gap in the frame for the plug
        _rrect(296, 344, 350, 406, 14),
        _rrect(346, 360, 392, 372, 6),
        _rrect(346, 378, 392, 390, 6),
        *(_bar(hub, n, 20) for n in nodes),  # a bit wider than the color mark, for 24 px
        _circle(*hub, 34),
        _circle(*nodes[1], 38), _circle(*nodes[1], 30, cw=False),  # the new device's ring
        *(_circle(x, y, 22) for x, y in nodes),
        _poly(bolt([(262, 72), (352, 72), (298, 196), (360, 196), (196, 410), (240, 252), (182, 252)])),
    ]
    return "".join(parts)


def _hex(c: tuple[int, int, int, int]) -> str:
    return "#%02x%02x%02x" % c[:3]


def mark_svg() -> str:
    """The mark in color as an SVG, the same shapes as draw_mark: the card's header shows it."""
    hub = (196, 222)
    nodes = [(118, 142), (274, 142), (118, 302), (274, 302)]

    def bolt(points: list[tuple[float, float]]) -> str:
        return " ".join(f"{_f(330 + (x - 182) * 0.56)},{_f(112 + (y - 72) * 0.56)}" for x, y in points)

    def rect(x0: float, y0: float, x1: float, y1: float, color: tuple, r: float = 0) -> str:
        rx = f' rx="{_f(r)}"' if r else ""
        return f'<rect x="{_f(x0)}" y="{_f(y0)}" width="{_f(x1 - x0)}" height="{_f(y1 - y0)}"{rx} fill="{_hex(color)}"/>'

    parts = [
        rect(214, 384, 298, 436, BLUE_STAND),
        rect(140, 424, 372, 472, BLUE_STAND, 24),
        rect(28, 52, 484, 392, GREEN, 62),
        rect(62, 86, 450, 358, PAGE, 34),
        *(f'<line x1="{hub[0]}" y1="{hub[1]}" x2="{x}" y2="{y}" stroke="{_hex(BLUE_LIGHT)}" stroke-width="12"/>'
          for x, y in nodes),
        f'<circle cx="{hub[0]}" cy="{hub[1]}" r="34" fill="{_hex(BLUE)}"/>',
        f'<circle cx="{nodes[1][0]}" cy="{nodes[1][1]}" r="30" fill="none" stroke="{_hex(GREEN)}" stroke-width="8"/>',
        *(f'<circle cx="{x}" cy="{y}" r="22" fill="{_hex(GREEN if i == 1 else BLUE_STAND)}"/>'
          for i, (x, y) in enumerate(nodes)),
        rect(346, 352, 404, 398, PAGE),
        rect(296, 344, 350, 406, GREEN, 14),
        rect(346, 360, 392, 372, GREEN, 6),
        rect(346, 378, 392, 390, GREEN, 6),
        f'<polygon points="{bolt([(262, 72), (352, 72), (298, 196), (360, 196), (196, 410), (240, 252), (182, 252)])}" '
        f'fill="{_hex(BLUE_STAND)}"/>',
        f'<polygon points="{bolt([(262, 72), (310, 72), (252, 214), (182, 252)])}" fill="{_hex(BLUE_LIGHT)}"/>',
    ]
    return '<svg class="logo" viewBox="0 0 512 512" aria-hidden="true">' + "".join(parts) + "</svg>"


def draw_wordmark(theme: str) -> Image.Image:
    """The banner: the mark, the name and what it does."""
    w, h = 2048, 512
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    mark = draw_mark(440).resize((440 * S, 440 * S), Image.Resampling.LANCZOS)
    im.alpha_composite(mark, (30 * S, 36 * S))
    d = ImageDraw.Draw(im)
    title = ImageFont.truetype(str(FONTS / "segoeuib.ttf"), 180 * S)
    sub = ImageFont.truetype(str(FONTS / "segoeui.ttf"), 66 * S)
    d.text((520 * S, 282 * S), "NetAlertX", font=title, fill=TITLE[theme], anchor="ls")
    d.text((526 * S, 404 * S), "The devices on your network, in Home Assistant", font=sub, fill=SUBTITLE[theme], anchor="ls")
    return im.resize((w, h), Image.Resampling.LANCZOS)


def main() -> None:
    brand = ROOT / "custom_components" / "netalertx" / "brand"
    images = ROOT / "images"
    brand.mkdir(parents=True, exist_ok=True)
    images.mkdir(exist_ok=True)
    draw_mark(256).save(brand / "icon.png", optimize=True)
    draw_mark(512).save(brand / "icon@2x.png", optimize=True)
    draw_wordmark("light").save(images / "logo_wordmark.png", optimize=True)
    draw_wordmark("dark").save(images / "logo_wordmark_dark.png", optimize=True)
    card = ROOT / "custom_components" / "netalertx" / "frontend" / "netalertx-card.js"
    text = card.read_text(encoding="utf-8")
    text = re.sub(r"^const NAX_LOGO_SVG = '.*';$", f"const NAX_LOGO_SVG = '{mark_svg()}';", text, count=1, flags=re.M)
    text = re.sub(r'^const NAX_LOGO_PATH = ".*";$', f'const NAX_LOGO_PATH = "{mark_path()}";', text, count=1, flags=re.M)
    card.write_text(text, encoding="utf-8", newline="\n")
    for path in (card, brand / "icon.png", brand / "icon@2x.png", images / "logo_wordmark.png", images / "logo_wordmark_dark.png"):
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
