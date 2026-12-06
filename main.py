#!/usr/bin/env python3
"""Cutest Cat Photo Contest — entry generator.

Draws one cute kitten portrait with PIL (no network, no randomness) and
writes it to /output/entry.png (1024x1024 PNG, well under the 1 MiB cap).

The picture: a big-eyed ginger kitten with its paws raised together in a
begging pose, pink bow, blush cheeks, yarn ball — drawn at 2x supersample
and downscaled for smooth edges.
"""

import os

from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024
SS = 2  # supersample factor
W = SIZE * SS

# Palette — soft, warm, gentle.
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


def _ellipse(d, box, **kw):
    d.ellipse(box, **kw)


def _rr(d, box, r, **kw):
    """Rounded rectangle."""
    d.rounded_rectangle(box, radius=r, **kw)


def _soft_ellipse(layer, box, color):
    """Blurred ellipse on an overlay layer (soft glow / blush)."""
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=color)
    return layer


def _ear(d, tip, base_left, base_right, fill, inner):
    """Rounded triangle ear with a pink inner ear."""
    d.polygon([tip, base_left, base_right], fill=fill)
    mx = (base_left[0] + base_right[0]) // 2
    my = (base_left[1] + base_right[1]) // 2
    ix = (tip[0] + mx) // 2
    iy = (tip[1] + my) // 2
    d.polygon([(ix, iy - 26), (mx - 62, my - 6),
               (mx + 62, my - 6)], fill=inner)


def _eye(d, cx, cy, r):
    """One huge glossy eye, gazing slightly upward."""
    # Soft eye rim.
    d.ellipse([cx - r - 6, cy - r - 6,
               cx + r + 6, cy + r + 6], fill=GINGER_LIGHT)
    # Iris / pupil: deep warm brown.
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=EYE_BROWN)
    # Big highlight (upper left) + small sparkle (lower right).
    hr = int(r * 0.38)
    d.ellipse([cx - r * 0.45 - hr, cy - r * 0.55 - hr,
               cx - r * 0.45 + hr, cy - r * 0.55 + hr], fill=WHITE)
    sr = int(r * 0.16)
    d.ellipse([cx + r * 0.42 - sr, cy + r * 0.35 - sr,
               cx + r * 0.42 + sr, cy + r * 0.35 + sr], fill=WHITE)


def _paw(d, cx, cy, w, h, angle=0):
    """One raised front paw with pink toe beans."""
    _rr(d, [cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2],
        r=int(w * 0.42), fill=CREAM_FUR, outline=GINGER_DARK, width=4)
    # Toe-bean pads.
    bw, bh = int(w * 0.20), int(h * 0.16)
    for dx in (-1, 0, 1):
        bx = cx + dx * int(w * 0.26)
        by = cy - int(h * 0.18)
        d.ellipse([bx - bw // 2, by - bh // 2, bx + bw // 2, by + bh // 2],
                  fill=PINK_SOFT)
    # Main pad.
    d.ellipse([cx - int(w * 0.20), cy - int(h * 0.05),
               cx + int(w * 0.20), cy + int(h * 0.22)], fill=PINK_SOFT)


def _heart(d, cx, cy, s, fill):
    """Tiny heart centred at (cx, cy) with size s."""
    d.ellipse([cx - s, cy - s // 2, cx, cy + s // 2], fill=fill)
    d.ellipse([cx, cy - s // 2, cx + s, cy + s // 2], fill=fill)
    d.polygon([(cx - s, cy), (cx + s, cy), (cx, cy + s)], fill=fill)


def _yarn_ball(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(244, 120, 110))
    for i in range(-2, 3):
        y0 = cy + i * r // 3
        d.arc([cx - r, y0 - r // 2, cx + r, y0 + r // 2],
              start=200, end=340, fill=(214, 84, 76), width=5)
        d.arc([cx - r, y0 - r // 2, cx + r, y0 + r // 2],
              start=20, end=160, fill=(255, 160, 148), width=4)
    # Loose thread curling away.
    d.arc([cx + r // 2, cy + r // 3, cx + int(r * 2.1), cy + int(r * 1.5)],
          start=250, end=60, fill=(214, 84, 76), width=5)


def draw() -> Image.Image:
    img = Image.new("RGB", (W, W), CREAM_TOP)
    d = ImageDraw.Draw(img, "RGBA")

    # --- background: vertical gradient + warm glow behind the cat ---
    grad = Image.new("RGB", (1, W))
    gd = ImageDraw.Draw(grad)
    for y in range(W):
        t = y / (W - 1)
        gd.point((0, y), tuple(
            int(CREAM_TOP[i] + (CREAM_BOT[i] - CREAM_TOP[i]) * t)
            for i in range(3)))
    img = grad.resize((W, W))
    d = ImageDraw.Draw(img, "RGBA")

    # Fill the layer with the glow colour at alpha 0 first: blurring an
    # RGBA layer whose transparent pixels are black darkens the fringe.
    glow = Image.new("RGBA", (W, W), GLOW + (0,))
    gd2 = ImageDraw.Draw(glow)
    gd2.ellipse([W // 2 - 700, W // 2 - 760,
                 W // 2 + 700, W // 2 + 760],
                fill=GLOW + (255,))
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    d = ImageDraw.Draw(img, "RGBA")

    # Faint polka dots, fixed positions.
    for (x, y, r, a) in [
            (150, 220, 26, 26), (1890, 260, 30, 24), (240, 1560, 28, 24),
            (1830, 1620, 26, 26), (330, 900, 20, 20), (1760, 900, 20, 20),
            (980, 150, 22, 22), (1080, 1900, 22, 22)]:
        d.ellipse([x - r, y - r,
                   x + r, y + r],
                  fill=(255, 255, 255, a))

    # --- ground shadow ---
    d.ellipse([W // 2 - 430, 1560, W // 2 + 430, 1690],
              fill=(214, 164, 120, 110))

    cx = W // 2

    # --- body / fluffy chest ---
    _ellipse(d, [cx - 330, 1180, cx + 330, 1760],
             fill=CREAM_FUR)
    # Ginger patches on the chest.
    _ellipse(d, [cx - 330, 1300, cx - 90, 1560],
             fill=GINGER_LIGHT)
    _ellipse(d, [cx + 140, 1420, cx + 330, 1640],
             fill=GINGER_LIGHT)

    # --- ears (behind the head) ---
    _ear(d, (cx - 330, 300), (cx - 520, 640),
         (cx - 150, 640), GINGER, PINK_SOFT)
    _ear(d, (cx + 330, 300), (cx + 150, 640),
         (cx + 520, 640), GINGER, PINK_SOFT)

    # --- head: big round face ---
    _ellipse(d, [cx - 470, 480, cx + 470, 1420],
             fill=GINGER)
    # Soft darker outline so the face reads crisply against the glow.
    d.ellipse([cx - 470, 480, cx + 470, 1420],
              outline=GINGER_DARK, width=6)
    # Fluffy tuft where the head meets the chest.
    for dx, dh in ((-260, 60), (-130, 84), (0, 96), (130, 84), (260, 60)):
        d.polygon([(cx + dx - 34, 1330),
                   (cx + dx + 34, 1330),
                   (cx + dx, (1330 + dh))], fill=GINGER)
    # Lighter face mask (cheeks / muzzle zone).
    _ellipse(d, [cx - 360, 880, cx + 360, 1400],
             fill=CREAM_FUR)
    # Forehead stripes.
    for dx in (-150, 0, 150):
        d.arc([cx + dx - 90, 560,
               cx + dx + 90, 820],
              start=250, end=290, fill=GINGER_DARK, width=14)

    # --- eyes: huge, glossy, gazing up ---
    _eye(d, cx - 195, 930, 105)
    _eye(d, cx + 195, 930, 105)

    # --- blush ---
    blush = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush)
    bd.ellipse([cx - 380, 1080, cx - 200, 1170],
               fill=(255, 120, 150, 90))
    bd.ellipse([cx + 200, 1080, cx + 380, 1170],
               fill=(255, 120, 150, 90))
    blush = blush.filter(ImageFilter.GaussianBlur(24))
    img = Image.alpha_composite(img, blush)
    d = ImageDraw.Draw(img, "RGBA")

    # --- nose + mouth ---
    nx, ny = cx, 1130
    d.polygon([(nx - 52, ny - 18), (nx + 52, ny - 18),
               (nx, ny + 42)], fill=NOSE_PINK)
    # Little "w" mouth.
    d.arc([nx - 78, ny + 30, nx, ny + 130],
          start=0, end=180, fill=(150, 90, 70), width=9)
    d.arc([nx, ny + 30, nx + 78, ny + 130],
          start=0, end=180, fill=(150, 90, 70), width=9)
    # Tiny tongue peeking out.
    d.rounded_rectangle([nx - 34, ny + 96,
                         nx + 34, ny + 158],
                        radius=30, fill=PINK)
    d.line([nx, ny + 96, nx, ny + 150],
           fill=PINK_DARK, width=4)

    # --- whiskers ---
    for side in (-1, 1):
        bx = cx + side * 300
        by = 1120
        for k, dy in enumerate((-46, 0, 46)):
            d.line([bx, by + dy,
                    bx + side * (210 - k * 18),
                    by + (dy + (k - 1) * 34)],
                   fill=WHISKER + (200,), width=6)

    # --- raised paws, pressed together (begging pose) ---
    _paw(d, cx - 118, 1470, 210, 260)
    _paw(d, cx + 118, 1470, 210, 260)

    # --- pink bow on the right ear ---
    bx, by = cx + 330, 470
    d.polygon([(bx - 95, by - 55), (bx - 20, by),
               (bx - 95, by + 55)], fill=PINK)
    d.polygon([(bx + 95, by - 55), (bx + 20, by),
               (bx + 95, by + 55)], fill=PINK)
    d.ellipse([bx - 30, by - 30, bx + 30, by + 30],
              fill=PINK_DARK)

    # --- yarn ball + floating hearts ---
    _yarn_ball(d, 240, 1760, 110)
    _heart(d, 330, 420, 34, PINK + (220,))
    _heart(d, 1730, 480, 26, PINK + (200,))
    _heart(d, 1800, 1180, 30, PINK_SOFT + (220,))

    # No vignette: keep the backdrop clean cream so the cat stays the
    # clear subject and nothing muddies the edges.
    return img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)


def main() -> None:
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)  # never chmod the directory itself
    img = draw()
    path = os.path.join(out_dir, "entry.png")
    img.save(path, format="PNG", optimize=True)
    os.chmod(path, 0o644)  # only the file we created, never /output itself
    print(f"wrote {path}: {img.size[0]}x{img.size[1]}, "
          f"{os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
