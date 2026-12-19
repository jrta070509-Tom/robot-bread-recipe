#!/usr/bin/env python3
"""The Recipe He Left Behind

A tiny, earnest kitchen robot, dusted in flour, proudly holds up a
hilariously lopsided sourdough loaf it baked from a handwritten recipe.

The picture is drawn entirely with code shapes (no embedded image data),
using only the Python standard library so it runs in a bare sandbox.
Running this program writes a 1024x1024 PNG to ./output/entry.png and,
when /output exists (the make.fun judging sandbox), to /output/entry.png.
"""

import math
import os
import random
import struct
import zlib
from pathlib import Path

TITLE = "The Recipe He Left Behind"
SIZE = 1024
SCALE = 2  # supersample, then downscale for smooth edges
W = SIZE * SCALE


class Canvas:
    """A tiny RGB raster canvas with a PNG writer (stdlib only)."""

    def __init__(self, width, height, color):
        self.width = width
        self.height = height
        self.pixels = bytearray(bytes(color) * (width * height))

    def set_pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(color[:3])

    def fill_span(self, y, x0, x1, color):
        if y < 0 or y >= self.height:
            return
        x0 = max(0, x0)
        x1 = min(self.width - 1, x1)
        if x1 < x0:
            return
        i = (y * self.width + x0) * 3
        self.pixels[i:i + (x1 - x0 + 1) * 3] = bytes(color[:3]) * (x1 - x0 + 1)

    def downscale(self, factor):
        out = Canvas(self.width // factor, self.height // factor, (0, 0, 0))
        n = factor * factor
        for y in range(out.height):
            for x in range(out.width):
                r = g = b = 0
                for dy in range(factor):
                    base = ((y * factor + dy) * self.width + x * factor) * 3
                    for dx in range(factor):
                        i = base + dx * 3
                        r += self.pixels[i]
                        g += self.pixels[i + 1]
                        b += self.pixels[i + 2]
                j = (y * out.width + x) * 3
                out.pixels[j:j + 3] = bytes((r // n, g // n, b // n))
        return out

    def save(self, path):
        raw = bytearray()
        stride = self.width * 3
        for y in range(self.height):
            raw.append(0)
            raw += self.pixels[y * stride:(y + 1) * stride]

        def chunk(kind, data):
            body = kind + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", self.width,
                                             self.height, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
               + chunk(b"IEND", b""))
        Path(path).write_bytes(png)


class Draw:
    """The handful of shape primitives this picture needs."""

    def __init__(self, canvas):
        self.c = canvas

    def rectangle(self, xy, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (int(round(v)) for v in xy)
        if fill:
            for y in range(y0, y1 + 1):
                self.c.fill_span(y, x0, x1, fill)
        if outline:
            for k in range(width):
                self.rectangle([x0 + k, y0 + k, x1 - k, y0 + k], fill=outline)
                self.rectangle([x0 + k, y1 - k, x1 - k, y1 - k], fill=outline)
                self.rectangle([x0 + k, y0 + k, x0 + k, y1 - k], fill=outline)
                self.rectangle([x1 - k, y0 + k, x1 - k, y1 - k], fill=outline)

    def _ellipse_span(self, xy, shrink):
        x0, y0, x1, y1 = xy
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(0.5, (x1 - x0) / 2 - shrink), max(0.5, (y1 - y0) / 2 - shrink)
        for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
            t = (y - cy) / ry
            if abs(t) <= 1:
                dx = rx * math.sqrt(1 - t * t)
                yield y, int(math.ceil(cx - dx)), int(math.floor(cx + dx))

    def ellipse(self, xy, fill=None, outline=None, width=1):
        if fill:
            for y, a, b in self._ellipse_span(xy, 0):
                self.c.fill_span(y, a, b, fill)
        if outline:
            inner = {y: (a, b) for y, a, b in self._ellipse_span(xy, width)}
            for y, a, b in self._ellipse_span(xy, 0):
                if y in inner:
                    ia, ib = inner[y]
                    self.c.fill_span(y, a, ia - 1, outline)
                    self.c.fill_span(y, ib + 1, b, outline)
                else:
                    self.c.fill_span(y, a, b, outline)

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)

        def span(y, shrink):
            rr = max(0.0, r - shrink)
            dy = 0.0
            if y < y0 + r:
                dy = (y0 + r) - y
            elif y > y1 - r:
                dy = y - (y1 - r)
            inset = shrink
            if dy > rr:
                return None
            if dy > 0:
                inset = shrink + rr - math.sqrt(max(0.0, rr * rr - dy * dy)) \
                    + (r - rr)
            return int(math.ceil(x0 + inset)), int(math.floor(x1 - inset))

        if fill:
            for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
                sp = span(y, 0)
                if sp:
                    self.c.fill_span(y, sp[0], sp[1], fill)
        if outline:
            for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
                outer, inner = span(y, 0), span(y, width)
                if not outer:
                    continue
                if inner and inner[0] <= inner[1]:
                    self.c.fill_span(y, outer[0], inner[0] - 1, outline)
                    self.c.fill_span(y, inner[1] + 1, outer[1], outline)
                else:
                    self.c.fill_span(y, outer[0], outer[1], outline)

    def polygon(self, pts, fill=None, outline=None, width=1):
        pts = [(float(x), float(y)) for x, y in pts]
        if fill:
            ys = [p[1] for p in pts]
            for y in range(int(math.floor(min(ys))),
                           int(math.ceil(max(ys))) + 1):
                nodes = []
                for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                    if (ay <= y < by) or (by <= y < ay):
                        nodes.append(ax + (y - ay) / (by - ay) * (bx - ax))
                nodes.sort()
                for a, b in zip(nodes[::2], nodes[1::2]):
                    self.c.fill_span(y, int(math.ceil(a)),
                                     int(math.floor(b)), fill)
        if outline:
            self.line(pts + pts[:1], fill=outline, width=width)

    def line(self, pts, fill=None, width=1, joint=None):
        pts = [(float(x), float(y)) for x, y in pts]
        if len(pts) == 1:
            pts = pts * 2
        half = width / 2
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            x_lo = int(math.floor(min(ax, bx) - half - 1))
            x_hi = int(math.ceil(max(ax, bx) + half + 1))
            y_lo = int(math.floor(min(ay, by) - half - 1))
            y_hi = int(math.ceil(max(ay, by) + half + 1))
            dx, dy = bx - ax, by - ay
            length2 = dx * dx + dy * dy or 1.0
            for y in range(y_lo, y_hi + 1):
                run = None
                for x in range(x_lo, x_hi + 2):
                    t = ((x - ax) * dx + (y - ay) * dy) / length2
                    t = max(0.0, min(1.0, t))
                    px, py = ax + t * dx, ay + t * dy
                    inside = (x - px) ** 2 + (y - py) ** 2 <= half * half
                    if inside and run is None:
                        run = x
                    elif not inside and run is not None:
                        self.c.fill_span(y, run, x - 1, fill)
                        run = None

    def arc(self, xy, start=0, end=360, fill=None, width=1):
        x0, y0, x1, y1 = xy
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        steps = max(24, int(abs(end - start) * 2))
        pts = []
        for i in range(steps + 1):
            a = math.radians(start + (end - start) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, fill=fill, width=width)

    def pieslice(self, xy, start=0, end=360, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = xy
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        pts = [(cx, cy)]
        steps = max(24, int(abs(end - start) * 2))
        for i in range(steps + 1):
            a = math.radians(start + (end - start) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polygon(pts, fill=fill, outline=outline, width=width)

# Palette: warm kitchen, cream robot, golden bread.
INK = (74, 48, 38)
WALL_TOP = (250, 228, 196)
WALL_BOTTOM = (243, 205, 160)
FLOOR = (196, 138, 96)
COUNTER = (164, 104, 70)
COUNTER_TOP = (214, 158, 110)
CREAM = (252, 246, 233)
CREAM_SHADE = (238, 222, 198)
TEAL = (94, 168, 160)
TEAL_DARK = (63, 128, 122)
CORAL = (238, 122, 96)
APRON = (250, 240, 222)
APRON_TRIM = (222, 96, 80)
BREAD = (222, 160, 84)
BREAD_DARK = (186, 116, 52)
BREAD_LIGHT = (244, 198, 128)
FLOUR = (255, 252, 246)
WOOD = (150, 98, 64)


def s(v):
    """Scale a design coordinate to the supersampled canvas."""
    return int(round(v * SCALE))


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rounded(draw, xy, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(
        box(*xy), radius=s(radius), fill=fill,
        outline=outline, width=s(width) if outline else 1,
    )


def ellipse(draw, xy, fill, outline=None, width=1):
    draw.ellipse(
        box(*xy), fill=fill,
        outline=outline, width=s(width) if outline else 1,
    )


def line(draw, pts, fill, width):
    draw.line([(s(x), s(y)) for x, y in pts], fill=fill, width=s(width),
              joint="curve")


def draw_background(draw):
    # Warm wall gradient.
    for y in range(0, 760, 4):
        t = y / 760
        draw.rectangle(box(0, y, SIZE, y + 4), fill=lerp(WALL_TOP, WALL_BOTTOM, t))
    # Floor boards.
    draw.rectangle(box(0, 760, SIZE, SIZE), fill=FLOOR)
    for x in range(-200, SIZE + 200, 128):
        line(draw, [(x, 760), (x - 90, SIZE)], (176, 118, 80), 4)
    line(draw, [(0, 760), (SIZE, 760)], INK, 5)

    # Window with morning light, upper left.
    rounded(draw, (70, 80, 330, 360), 18, (255, 244, 205), INK, 6)
    draw.rectangle(box(88, 98, 312, 342), fill=(196, 228, 232))
    ellipse(draw, (110, 118, 196, 204), (255, 214, 110))
    for cx, cy, r in [(240, 150, 34), (278, 140, 26), (150, 286, 30), (196, 278, 24)]:
        ellipse(draw, (cx - r, cy - r * 0.55, cx + r, cy + r * 0.55), FLOUR)
    line(draw, [(200, 98), (200, 342)], INK, 6)
    line(draw, [(88, 220), (312, 220)], INK, 6)
    # Curtains.
    for x0 in (70, 282):
        draw.polygon(
            [(s(x0), s(80)), (s(x0 + 48), s(80)), (s(x0 + 30), s(250)),
             (s(x0 + 6), s(250))],
            fill=CORAL, outline=INK, width=s(4),
        )

    # Shelf with jars, upper right.
    draw.rectangle(box(660, 250, 972, 268), fill=WOOD, outline=INK, width=s(4))
    jars = [(690, 168, 748, 250, (240, 196, 120)),
            (766, 140, 838, 250, (226, 150, 110)),
            (856, 182, 916, 250, (168, 204, 170)),
            (928, 200, 968, 250, (240, 170, 160))]
    for x0, y0, x1, y1, fill in jars:
        rounded(draw, (x0, y0, x1, y1), 12, fill, INK, 4)
        draw.rectangle(box(x0 + 4, y0 - 16, x1 - 4, y0 + 2), fill=TEAL_DARK,
                       outline=INK, width=s(3))
        ellipse(draw, (x0 + 12, y0 + 26, x0 + 30, y0 + 66), (255, 255, 255))

    # Hanging lamp.
    line(draw, [(512, 0), (512, 86)], INK, 5)
    draw.polygon([(s(452), s(150)), (s(572), s(150)), (s(536), s(84)),
                  (s(488), s(84))], fill=TEAL, outline=INK, width=s(5))
    ellipse(draw, (488, 138, 536, 176), (255, 224, 140), INK, 4)

    # Counter the robot stands behind.
    draw.rectangle(box(0, 806, SIZE, SIZE), fill=COUNTER)
    draw.rectangle(box(0, 782, SIZE, 820), fill=COUNTER_TOP, outline=INK,
                   width=s(5))
    for x in range(90, SIZE, 180):
        line(draw, [(x, 840), (x, 1000)], (140, 86, 56), 4)


def draw_loaf(draw, cx, cy):
    """The proudly lopsided sourdough: one side puffed way up."""
    # Main body, tilted: a fat blob leaning to the robot's left.
    pts = []
    for i in range(73):
        t = i / 72 * math.tau
        rx = 178 + 22 * math.cos(t + 0.6)
        ry = 104 + 28 * math.sin(t - 0.4)
        x = cx + rx * math.cos(t) - 30 * math.sin(t)
        y = cy + ry * math.sin(t) + 24 * math.cos(t)
        pts.append((s(x), s(y)))
    draw.polygon(pts, fill=BREAD, outline=INK, width=s(7))
    # The over-risen hump, merged into the top-left of the loaf.
    ellipse(draw, (cx - 168, cy - 158, cx + 6, cy - 34), BREAD_LIGHT, INK, 7)
    draw.rectangle(box(cx - 150, cy - 84, cx - 6, cy - 40), fill=BREAD_LIGHT)
    ellipse(draw, (cx - 128, cy - 136, cx - 34, cy - 80), (250, 216, 158))
    # Scoring slashes.
    for dx, dy, ln in [(-104, -104, 80), (-2, -64, 92), (82, -22, 76)]:
        line(draw, [(cx + dx, cy + dy), (cx + dx + ln, cy + dy + 30)],
             BREAD_DARK, 13)
        line(draw, [(cx + dx + 6, cy + dy - 8), (cx + dx + ln - 8, cy + dy + 18)],
             (250, 226, 178), 6)
    # Toasted speckles and a dusting of flour.
    rng = random.Random(7)
    for _ in range(40):
        x = cx + rng.uniform(-158, 158)
        y = cy + rng.uniform(-88, 80)
        r = rng.uniform(3, 7)
        ellipse(draw, (x - r, y - r, x + r, y + r), BREAD_DARK)
    for _ in range(22):
        x = cx + rng.uniform(-150, 40)
        y = cy + rng.uniform(-146, -52)
        r = rng.uniform(4, 10)
        ellipse(draw, (x - r, y - r * 0.6, x + r, y + r * 0.6), FLOUR)


def steam_hearts(draw):
    """Warm steam curling off the loaf, ending in little hearts."""
    for x, y, r in [(392, 528, 15), (430, 478, 12), (618, 540, 13),
                    (588, 492, 10)]:
        draw.polygon(
            [(s(x), s(y + r)), (s(x - r), s(y - r * 0.2)),
             (s(x - r * 0.45), s(y - r)), (s(x), s(y - r * 0.35)),
             (s(x + r * 0.45), s(y - r)), (s(x + r), s(y - r * 0.2))],
            fill=(244, 170, 158),
        )
    for x, y in [(352, 470), (664, 452), (700, 512), (316, 536)]:
        line(draw, [(x - 13, y), (x + 13, y)], (240, 190, 90), 6)
        line(draw, [(x, y - 13), (x, y + 13)], (240, 190, 90), 6)


def draw_robot(draw):
    cx = 512
    # Little legs peeking below the counter line are hidden; body first.
    rounded(draw, (392, 540, 632, 812), 70, CREAM, INK, 7)
    rounded(draw, (392, 540, 632, 640), 70, CREAM_SHADE)

    # Arms reaching forward to hold the loaf up.
    line(draw, [(404, 612), (330, 690), (352, 742)], TEAL_DARK, 46)
    line(draw, [(620, 612), (700, 682), (676, 738)], TEAL_DARK, 46)
    line(draw, [(404, 612), (330, 690), (352, 742)], TEAL, 34)
    line(draw, [(620, 612), (700, 682), (676, 738)], TEAL, 34)

    # Apron with straps, trim and a pocket.
    draw.polygon([(s(448), s(586)), (s(576), s(586)), (s(606), s(806)),
                  (s(418), s(806))], fill=APRON, outline=INK, width=s(6))
    line(draw, [(448, 586), (470, 540)], APRON_TRIM, 14)
    line(draw, [(576, 586), (554, 540)], APRON_TRIM, 14)
    line(draw, [(430, 770), (594, 770)], APRON_TRIM, 10)
    rounded(draw, (472, 690, 552, 758), 14, (255, 248, 232), APRON_TRIM, 5)
    # Heart stitched on the pocket.
    draw.polygon([(s(512), s(742)), (s(484), s(714)), (s(496), s(698)),
                  (s(512), s(708)), (s(528), s(698)), (s(540), s(714))],
                 fill=CORAL)

    # Neck and head.
    draw.rectangle(box(486, 508, 538, 556), fill=TEAL_DARK, outline=INK,
                   width=s(5))
    # Ears: round dials.
    for ex in (356, 668):
        ellipse(draw, (ex - 34, 356, ex + 34, 424), TEAL, INK, 6)
        ellipse(draw, (ex - 15, 375, ex + 15, 405), CORAL, INK, 4)
    rounded(draw, (372, 238, 652, 528), 96, CREAM, INK, 8)
    # Face screen.
    rounded(draw, (404, 282, 620, 486), 72, (70, 64, 78), INK, 6)
    # Happy closed eyes (arcs) and a proud open smile.
    for ex in (466, 558):
        draw.arc(box(ex - 34, 348, ex + 34, 404), start=200, end=340,
                 fill=(255, 226, 150), width=s(11))
    draw.arc(box(472, 392, 552, 462), start=15, end=165,
             fill=(255, 226, 150), width=s(11))
    ellipse(draw, (492, 430, 532, 452), CORAL)
    # Rosy cheeks on the screen.
    for ex in (436, 588):
        ellipse(draw, (ex - 24, 404, ex + 24, 434), (244, 150, 140))

    # Antenna with a glowing heart-ish bulb.
    line(draw, [(512, 238), (512, 176)], INK, 8)
    ellipse(draw, (486, 128, 538, 180), CORAL, INK, 6)
    ellipse(draw, (498, 138, 518, 156), (255, 210, 190))

    # Chef hat, dusted with flour.
    for hx, hy, hr in [(452, 226, 58), (512, 198, 70), (574, 226, 58)]:
        ellipse(draw, (hx - hr, hy - hr, hx + hr, hy + hr), FLOUR, INK, 6)
    rounded(draw, (424, 222, 600, 282), 24, FLOUR, INK, 6)


def draw_props(draw):
    # Flour sack on the counter, left.
    draw.polygon([(s(96), s(790)), (s(116), s(668)), (s(232), s(668)),
                  (s(252), s(790))], fill=(238, 222, 190), outline=INK,
                 width=s(6))
    draw.rectangle(box(116, 668, 232, 700), fill=(222, 200, 158), outline=INK,
                   width=s(4))
    ellipse(draw, (140, 716, 208, 766), FLOUR, INK, 4)
    # Rolling pin, right.
    line(draw, [(742, 762), (934, 724)], WOOD, 34)
    line(draw, [(742, 762), (934, 724)], (196, 146, 100), 22)
    ellipse(draw, (724, 744, 760, 780), WOOD, INK, 4)
    ellipse(draw, (916, 706, 952, 742), WOOD, INK, 4)
    # Small bowl of eggs.
    draw.pieslice(box(776, 690, 900, 790), start=0, end=180, fill=TEAL,
                  outline=INK, width=s(5))
    for ex, ey in [(812, 700), (846, 688), (874, 702)]:
        ellipse(draw, (ex - 20, ey - 26, ex + 20, ey + 20), (250, 238, 214),
                INK, 4)


def flour_dust(draw, seed=11):
    rng = random.Random(seed)
    # Dust on the robot's head, shoulders and apron.
    spots = [(430, 268), (596, 258), (404, 560), (622, 566), (470, 640),
             (560, 724), (512, 806)]
    for x, y in spots:
        for _ in range(9):
            px = x + rng.uniform(-34, 34)
            py = y + rng.uniform(-14, 14)
            r = rng.uniform(3, 10)
            ellipse(draw, (px - r, py - r * 0.55, px + r, py + r * 0.55), FLOUR)
    # A little flour cloud puffing off the loaf.
    for x, y, r in [(300, 560, 26), (262, 596, 19), (724, 548, 22),
                    (758, 584, 15)]:
        ellipse(draw, (x - r, y - r * 0.7, x + r, y + r * 0.7), FLOUR)


def render():
    img = Canvas(W, W, WALL_TOP)
    draw = Draw(img)
    draw_background(draw)
    draw_robot(draw)
    # Loaf held proudly at waist height, apron still showing above it.
    draw_loaf(draw, 512, 706)
    steam_hearts(draw)
    for hx, hy in [(348, 762), (676, 756)]:
        ellipse(draw, (hx - 34, hy - 30, hx + 34, hy + 30), CREAM, INK, 6)
        for fx in (-16, 0, 16):
            line(draw, [(hx + fx, hy - 24), (hx + fx, hy + 2)], INK, 4)
    draw_props(draw)
    flour_dust(draw)
    return img.downscale(SCALE)


def main():
    img = render()
    written = []
    # Judging sandbox: repo copy may be read-only, /output is writable.
    # Write there first and never let the local copy crash the run.
    if os.path.isdir("/output"):
        img.save("/output/entry.png")
        Path("/output/title.txt").write_text(TITLE + "\n", encoding="utf-8")
        written.append("/output/entry.png")
    try:
        out_dir = Path("output")
        out_dir.mkdir(exist_ok=True)
        img.save(out_dir / "entry.png")
        (out_dir / "title.txt").write_text(TITLE + "\n", encoding="utf-8")
        written.append(str(out_dir / "entry.png"))
    except OSError as exc:
        print(f"local output skipped: {exc}")
    if not written:
        raise SystemExit("no writable output directory")
    print(f"wrote {', '.join(written)} ({SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
