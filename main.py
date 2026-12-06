#!/usr/bin/env python3
"""Cutest Cat Photo Contest - entry generator (pure standard library).

Draws one cute kitten portrait with nothing but the Python standard
library (math / os / struct / sys / zlib) and writes it to
/output/entry.png: 1024x1024 PNG, well under the 1 MiB cap.

The picture: a big-eyed ginger kitten with its paws raised together in a
begging pose, pink bow, blush cheeks, yarn ball, on a cream background.
Everything is rasterised by hand into an RGB bytearray at 2x resolution
and box-downsampled for smooth edges; the PNG file is encoded by hand
too (zlib + struct, filter 0). No randomness, no network, deterministic.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024          # final image size
SS = 2               # supersample factor
W = SIZE * SS        # working canvas size
OUT_DIR = "/output"
OUT_PATH = os.path.join(OUT_DIR, "entry.png")

# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 246, 232)
CREAM_BOT = (255, 224, 192)
GLOW = (255, 214, 170)
GINGER = (244, 164, 96)
GINGER_DARK = (226, 138, 66)
GINGER_LIGHT = (255, 196, 130)
CREAM_FUR = (255, 240, 214)
WHITE = (255, 255, 255)
PINK = (255, 150, 178)
PINK_DARK = (238, 110, 145)
PINK_SOFT = (255, 183, 197)
EYE_BROWN = (74, 52, 32)
NOSE_PINK = (235, 110, 130)
WHISKER = (120, 96, 80)
MOUTH = (150, 90, 70)
YARN = (244, 120, 110)
YARN_DARK = (214, 84, 76)
YARN_LIGHT = (255, 160, 148)
SHADOW = (214, 164, 120)
BLUSH = (255, 120, 150)

# ---------------------------------------------------------------- canvas
# Working buffer: W x W RGB bytes, row-major.
BUF = bytearray(W * W * 3)


def _off(x, y):
    return (y * W + x) * 3


def mix(fg, bg, alpha):
    """Blend one channel set: fg over bg at alpha (0..255)."""
    inv = 255 - alpha
    return ((fg[0] * alpha + bg[0] * inv) // 255,
            (fg[1] * alpha + bg[1] * inv) // 255,
            (fg[2] * alpha + bg[2] * inv) // 255)


def fill_row(y, x0, x1, rgb):
    """Fill [x0, x1) on row y with a solid colour (clipped)."""
    if x0 < 0:
        x0 = 0
    if x1 > W:
        x1 = W
    n = x1 - x0
    if n <= 0 or y < 0 or y >= W:
        return
    o = _off(x0, y)
    BUF[o:o + n * 3] = bytes(rgb) * n


def fill_rect(x0, y0, x1, y1, rgb):
    for y in range(max(0, y0), min(W, y1)):
        fill_row(y, x0, x1, rgb)


def bg_vertical_gradient():
    """Cream gradient, light at the top, warmer at the bottom."""
    for y in range(W):
        t = y / (W - 1)
        rgb = tuple(int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
                    for i in range(3))
        o = y * W * 3
        BUF[o:o + W * 3] = bytes(rgb) * W


def bg_at(y):
    """Background gradient colour at row y (used to blend soft shapes)."""
    t = y / (W - 1)
    return tuple(int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
                 for i in range(3))


# ------------------------------------------------------------- rasteriser
def ellipse(cx, cy, rx, ry, rgb):
    """Solid filled ellipse, scanline by scanline."""
    for y in range(max(0, cy - ry), min(W, cy + ry + 1)):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem <= 0:
            continue
        hw = int(rx * math.sqrt(rem))
        fill_row(y, cx - hw, cx + hw + 1, rgb)


def ellipse_soft(cx, cy, rx, ry, rgb, alpha, base):
    """Filled ellipse blended over a constant base colour (per row).

    `base` is either one RGB tuple or a callable base(y) -> RGB tuple.
    Used for soft shapes (shadow, dots) over the vertical gradient.
    """
    fn = base if callable(base) else (lambda _y: base)
    for y in range(max(0, cy - ry), min(W, cy + ry + 1)):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem <= 0:
            continue
        hw = int(rx * math.sqrt(rem))
        fill_row(y, cx - hw, cx + hw + 1, mix(rgb, fn(y), alpha))


def ellipse_glow(cx, cy, rx, ry, rgb):
    """Big warm glow: concentric ellipses, alpha rising towards the
    centre, each blended over the gradient background row by row.
    A cheap stand-in for a wide Gaussian blur."""
    steps = 12
    for i in range(steps):
        s = 1.0 - i * 0.065
        a = 16 + int(58 * (i / (steps - 1)) ** 1.4)
        rxi = int(rx * s)
        ryi = int(ry * s)
        for y in range(max(0, cy - ryi), min(W, cy + ryi + 1)):
            dy = (y - cy) / ryi
            rem = 1.0 - dy * dy
            if rem <= 0:
                continue
            hw = int(rxi * math.sqrt(rem))
            fill_row(y, cx - hw, cx + hw + 1, mix(rgb, bg_at(y), a))


def ellipse_blush(cx, cy, rx, ry, rgb, alpha_max):
    """Soft blush: concentric ellipses fading outwards, blended over
    the cream face fur."""
    steps = 6
    for i in range(steps):
        s = 1.0 - i * 0.14
        a = int(10 + (alpha_max - 10) * (i / (steps - 1)) ** 1.5)
        ellipse_soft(cx, cy, int(rx * s), int(ry * s), rgb, a, CREAM_FUR)


def polygon(points, rgb):
    """Solid filled polygon (even-odd scanline fill)."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0, y1 = max(0, min(ys)), min(W - 1, max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yy0 = points[i]
            x1, yy1 = points[(i + 1) % n]
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                t = (y - yy0) / (yy1 - yy0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_row(y, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])) + 1,
                     rgb)


def polygon_soft(points, rgb, alpha, base):
    """Filled polygon blended over a per-row base colour."""
    if len(points) < 3:
        return
    fn = base if callable(base) else (lambda _y: base)
    ys = [p[1] for p in points]
    y0, y1 = max(0, min(ys)), min(W - 1, max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yy0 = points[i]
            x1, yy1 = points[(i + 1) % n]
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                t = (y - yy0) / (yy1 - yy0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_row(y, int(math.ceil(xs[k])),
                     int(math.floor(xs[k + 1])) + 1, mix(rgb, fn(y), alpha))


def round_rect(x0, y0, x1, y1, r, rgb):
    """Filled rounded rectangle."""
    fill_rect(x0 + r, y0, x1 - r, y1, rgb)
    fill_rect(x0, y0 + r, x1, y1 - r, rgb)
    for (ccx, ccy) in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(ccx, ccy, r, r, rgb)


def stamp(cx, cy, r, rgb):
    """Small filled disc, used to draw thick lines and arcs."""
    ellipse(cx, cy, r, r, rgb)


def line(x0, y0, x1, y1, rgb, width):
    """Thick straight line drawn as a chain of discs."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    steps = max(1, int(length / max(2, width // 2)))
    r = width // 2
    for i in range(steps + 1):
        t = i / steps
        stamp(int(x0 + dx * t), int(y0 + dy * t), r, rgb)


def arc(cx, cy, rx, ry, start_deg, end_deg, rgb, width):
    """Thick elliptical arc (degrees, clockwise from 3 o'clock)."""
    if end_deg < start_deg:
        end_deg += 360
    span = end_deg - start_deg
    length = math.radians(span) * (rx + ry) / 2.0
    steps = max(2, int(length / max(2, width // 2)))
    r = width // 2
    for i in range(steps + 1):
        a = math.radians(start_deg + span * i / steps)
        stamp(int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)), r, rgb)


# -------------------------------------------------------------- PNG writer
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(rgb_bytes, width, height):
    """Encode raw RGB bytes as a PNG (filter 0 on every scanline)."""
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw += rgb_bytes[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + _chunk(b"IEND", b""))


def downsample():
    """Box-average the 2x working canvas down to SIZE x SIZE."""
    out = bytearray(SIZE * SIZE * 3)
    src = BUF
    for y in range(SIZE):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) // 4
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1]
                          + src[i1 + 4] + 2) // 4
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2]
                          + src[i1 + 5] + 2) // 4
            o += 3
    return bytes(out)


# ---------------------------------------------------------------- the cat
def ear(tip, base_left, base_right, fill, inner):
    """Pointed ear: outer triangle plus a smaller pink inner triangle."""
    polygon([tip, base_left, base_right], fill)
    mx = (base_left[0] + base_right[0]) // 2
    my = (base_left[1] + base_right[1]) // 2
    ix = (tip[0] + mx) // 2
    iy = (tip[1] + my) // 2
    polygon([(ix, iy - 26), (mx - 62, my - 6), (mx + 62, my - 6)], inner)


def eye(cx, cy, r):
    """One huge glossy eye, gazing slightly upward."""
    ellipse(cx, cy, r + 6, r + 6, GINGER_LIGHT)   # soft rim
    ellipse(cx, cy, r, r, EYE_BROWN)              # deep warm brown
    hr = int(r * 0.38)                            # big highlight
    ellipse(int(cx - r * 0.45), int(cy - r * 0.55), hr, hr, WHITE)
    sr = int(r * 0.16)                            # small sparkle
    ellipse(int(cx + r * 0.42), int(cy + r * 0.35), sr, sr, WHITE)


def paw(cx, cy, w, h):
    """One raised front paw with pink toe beans."""
    x0, y0 = cx - w // 2, cy - h // 2
    x1, y1 = cx + w // 2, cy + h // 2
    round_rect(x0, y0, x1, y1, int(w * 0.42), GINGER_DARK)
    round_rect(x0 + 4, y0 + 4, x1 - 4, y1 - 4, int(w * 0.42) - 4, CREAM_FUR)
    bw, bh = int(w * 0.20), int(h * 0.16)
    for dx in (-1, 0, 1):                         # three toe beans
        bx = cx + dx * int(w * 0.26)
        by = cy - int(h * 0.18)
        ellipse(bx, by, bw // 2, bh // 2, PINK_SOFT)
    ellipse(cx, cy + int(h * 0.08), int(w * 0.20), int(h * 0.135),
            PINK_SOFT)                            # main pad


def heart(cx, cy, s, rgb, alpha=None):
    """Tiny heart centred at (cx, cy), solid pink."""
    polygon([(cx - s, cy), (cx + s, cy), (cx, cy + s)], rgb)
    ellipse(cx - s // 2, cy - s // 4, s // 2, s // 4, rgb)
    ellipse(cx + s // 2, cy - s // 4, s // 2, s // 4, rgb)


def yarn_ball(cx, cy, r):
    """Red yarn ball with curved wraps and a loose thread."""
    ellipse(cx, cy, r, r, YARN)
    for i in range(-2, 3):
        y0 = cy + i * r // 3
        arc(cx, y0, r, r // 2, 200, 340, YARN_DARK, 5)
        arc(cx, y0, r, r // 2, 20, 160, YARN_LIGHT, 4)
    arc(int(cx + r * 1.3), int(cy + r * 0.9), int(r * 0.8), int(r * 0.6),
        250, 420, YARN_DARK, 5)


def bow(bx, by):
    """Pink bow on the right ear."""
    polygon([(bx - 95, by - 55), (bx - 20, by), (bx - 95, by + 55)], PINK)
    polygon([(bx + 95, by - 55), (bx + 20, by), (bx + 95, by + 55)], PINK)
    ellipse(bx, by, 30, 30, PINK_DARK)


def draw():
    cx = W // 2

    # --- background: vertical gradient + warm glow behind the cat ---
    bg_vertical_gradient()
    ellipse_glow(cx, cx, 700, 760, GLOW)

    # Faint polka dots, fixed positions (solid white, as in the reference).
    for (x, y, r, a) in [
            (150, 220, 26, 26), (1890, 260, 30, 24), (240, 1560, 28, 24),
            (1830, 1620, 26, 26), (330, 900, 20, 20), (1760, 900, 20, 20),
            (980, 150, 22, 22), (1080, 1900, 22, 22)]:
        ellipse(x, y, r, r, WHITE)

    # --- ground shadow ---
    ellipse(cx, 1625, 430, 65, SHADOW)

    # --- body / fluffy chest ---
    ellipse(cx, 1470, 330, 290, CREAM_FUR)
    ellipse(cx - 210, 1430, 120, 130, GINGER_LIGHT)   # ginger patches
    ellipse(cx + 235, 1530, 95, 110, GINGER_LIGHT)

    # --- ears (behind the head) ---
    ear((cx - 330, 300), (cx - 520, 640), (cx - 150, 640),
        GINGER, PINK_SOFT)
    ear((cx + 330, 300), (cx + 150, 640), (cx + 520, 640),
        GINGER, PINK_SOFT)

    # --- head: big round face, darker rim for a crisp edge ---
    ellipse(cx, 950, 473, 473, GINGER_DARK)
    ellipse(cx, 950, 470, 470, GINGER)
    # Fluffy tuft where the head meets the chest.
    for dx, dh in ((-260, 60), (-130, 84), (0, 96), (130, 84), (260, 60)):
        polygon([(cx + dx - 34, 1330), (cx + dx + 34, 1330),
                 (cx + dx, 1330 + dh)], GINGER)
    # Lighter face mask (cheeks / muzzle zone).
    ellipse(cx, 1140, 360, 260, CREAM_FUR)
    # Forehead stripes.
    for dx in (-150, 0, 150):
        arc(cx + dx, 690, 90, 130, 250, 290, GINGER_DARK, 14)

    # --- eyes: huge, glossy, gazing up ---
    eye(cx - 195, 930, 105)
    eye(cx + 195, 930, 105)

    # --- blush ---
    ellipse_blush(cx - 290, 1125, 90, 45, BLUSH, 90)
    ellipse_blush(cx + 290, 1125, 90, 45, BLUSH, 90)

    # --- nose + mouth ---
    nx, ny = cx, 1130
    polygon([(nx - 52, ny - 18), (nx + 52, ny - 18), (nx, ny + 42)],
            NOSE_PINK)
    arc(nx - 39, ny + 80, 39, 50, 0, 180, MOUTH, 9)    # little "w" mouth
    arc(nx + 39, ny + 80, 39, 50, 0, 180, MOUTH, 9)
    # Tiny tongue peeking out.
    round_rect(nx - 34, ny + 96, nx + 34, ny + 158, 30, PINK)
    line(nx, ny + 96, nx, ny + 150, PINK_DARK, 4)

    # --- whiskers ---
    for side in (-1, 1):
        bx = cx + side * 300
        by = 1120
        for k, dy in enumerate((-46, 0, 46)):
            line(bx, by + dy, bx + side * (210 - k * 18),
                 by + dy + (k - 1) * 34, WHISKER, 6)

    # --- raised paws, pressed together (begging pose) ---
    paw(cx - 118, 1470, 210, 260)
    paw(cx + 118, 1470, 210, 260)

    # --- pink bow on the right ear ---
    bow(cx + 330, 470)

    # --- yarn ball + floating hearts ---
    yarn_ball(240, 1760, 110)
    heart(330, 420, 34, PINK, 220)
    heart(1730, 480, 26, PINK, 200)
    heart(1800, 1180, 30, PINK_SOFT, 220)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)  # never chmod the directory itself
    draw()
    png = encode_png(downsample(), SIZE, SIZE)
    with open(OUT_PATH, "wb") as f:
        f.write(png)
    os.chmod(OUT_PATH, 0o644)  # only the file we created, never /output
    print("wrote %s: %dx%d, %d bytes"
          % (OUT_PATH, SIZE, SIZE, len(png)))


if __name__ == "__main__":
    main()
