"""
Texture styles for the terrain mass (Assets/Scripts/Core/TerrainMass.cs): the ground and all rock blocks of a
location are one shape, filled with a body texture laid on the world grid and a cap that follows the top.

Each style is two pictures in the zone's palette:
  cap   64x18, tiles sideways, drawn from the top of every column down (transparent pixels show the body)
  body  96x96, seamless both ways, on the world grid

The preview renders every style on two stretches of 1-1 location 2 (the Broken Stair) with the same depth shading,
rims and corner shadows as the game, over the location's backdrop.

Run:  python Tools/ArtGen/mass_styles.py          ->  Art/Previews/mass_styles.png
      python Tools/ArtGen/mass_styles.py write    ->  mass_cap, mass_body, road_top of the zones in IN_GAME
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ZONE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "1-1_PitOfExiles")
OUT = (39, 40, 51)

# The Pit's stone, darkest to lightest (its ground_tile's own colours, plus two between).
P = [(20, 16, 29), (24, 19, 34), (30, 24, 42), (39, 32, 53), (48, 40, 67), (58, 49, 82), (74, 66, 104), (94, 84, 128)]
BONE = (128, 118, 150)
BONE_D = (92, 84, 112)


def dark(c, k):
    r, g, b = c[:3]
    return (int(r * (1 - 0.36 * k)), int(g * (1 - 0.40 * k)), int(min(255, b * (1 - 0.26 * k) + 6 * k)))


def wrapd(a, b, n):
    d = abs(a - b) % n
    return min(d, n - d)


# ------------------------------------------------------------------------------------------- styles

def style_bricks():
    """What the game has now: the ground tile's rows, the lower course repeated."""
    t = Image.open(os.path.join(ZONE, "cave2", "ground_tile.png")).convert("RGBA")
    tw, th = t.size
    cap = Image.new("RGBA", (64, 18))
    for x in range(0, 64, tw):
        cap.paste(t.crop((0, 0, tw, 18)), (x, 0))
    body = Image.new("RGBA", (96, 96))
    course = t.crop((0, 18, tw, 30))
    for y in range(0, 96, 12):
        for x in range(0, 96 + tw, tw):
            body.paste(course, (x, y))
    # 36 does not divide 96: wrap the course so the body tiles
    body = Image.new("RGBA", (108, 96))
    for y in range(0, 96, 12):
        for x in range(0, 108, tw):
            body.paste(course, (x, y))
    return cap, body


def voronoi(n, w, h, rng, sx=1.0, sy=1.0):
    pts = [(rng.uniform(0, w), rng.uniform(0, h)) for _ in range(n)]
    ys, xs = np.mgrid[0:h, 0:w]
    d1 = np.full((h, w), 1e9)
    d2 = np.full((h, w), 1e9)
    idx = np.zeros((h, w), int)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xs - px); dx = np.minimum(dx, w - dx) * sx
        dy = np.abs(ys - py); dy = np.minimum(dy, h - dy) * sy
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < d1
        d2 = np.where(closer, d1, np.minimum(d2, d))
        idx = np.where(closer, i, idx)
        d1 = np.where(closer, d, d1)
    return idx, d2 - d1


def shade_cells(idx, gap, rng, tones, mortar, w, h, gapw=1.2, speck=0.06):
    """Stones from a cell map: lit top-left rims, dark bottom-right rims, a few specks."""
    img = Image.new("RGBA", (w, h))
    px = img.load()
    tone = {i: rng.choice(tones) for i in np.unique(idx)}
    for y in range(h):
        for x in range(w):
            if gap[y, x] < gapw:
                px[x, y] = mortar + (255,)
                continue
            i = idx[y, x]
            c = tone[i]
            up = idx[(y - 1) % h, x] != i or gap[(y - 1) % h, x] < gapw
            lf = idx[y, (x - 1) % w] != i or gap[y, (x - 1) % w] < gapw
            dn = idx[(y + 1) % h, x] != i or gap[(y + 1) % h, x] < gapw
            rt = idx[y, (x + 1) % w] != i or gap[y, (x + 1) % w] < gapw
            if up or lf:
                c = P[min(len(P) - 1, P.index(c) + 1)] if c in P else c
            elif dn or rt:
                c = dark(c, 0.6)
            elif rng.random() < speck:
                c = dark(c, 0.35)
            px[x, y] = c + (255,)
    return img


def style_wild():
    """Wild cave rock: irregular stones of every size, packed in dark grit."""
    rng = random.Random(3)
    idx, gap = voronoi(92, 192, 96, rng, 1.0, 1.35)
    body = shade_cells(idx, gap, rng, [P[3], P[3], P[4], P[2]], P[1], 192, 96)
    cap = Image.new("RGBA", (64, 18))
    c = cap.load()
    for x in range(64):
        depth = 6 + int(2 * math.sin(x * 2 * math.pi / 64 * 3) + 1.5 * math.sin(x * 2 * math.pi / 64 * 7 + 1))
        for y in range(depth):
            col = P[5] if y < 3 else P[4]
            n = (x * 7 + y * 5) % 13
            if n == 0: col = P[6]
            elif n == 6: col = P[3]
            c[x, y] = col + (255,)
        c[x, 0] = P[7] + (255,) if (x * 7) % 9 else P[6] + (255,)
        c[x, depth] = P[1] + (255,)
    return cap, body


def style_strata():
    """Layers of packed earth and shale, wavy, with old bones caught in them (the Pit's dead)."""
    rng = random.Random(5)
    body = Image.new("RGBA", (192, 96))
    px = body.load()
    bands, y = [], 0
    while y < 96:
        t = rng.choice([4, 5, 6, 8, 10, 3])
        t = min(t, 96 - y)
        bands.append((y, t, rng.choice([P[2], P[3], P[3], P[4], P[2]])))
        y += t
    for x in range(192):
        wob = 1.6 * math.sin(x * 2 * math.pi / 192 * 3) + 0.9 * math.sin(x * 2 * math.pi / 192 * 8 + 2)
        for y in range(96):
            yy = (y - wob) % 96
            for (b0, t, c) in bands:
                if b0 <= yy < b0 + t:
                    f = yy - b0
                    col = c
                    if f < 1: col = P[min(7, P.index(c) + 1)]
                    elif f >= t - 1: col = dark(c, 0.5)
                    elif (x + int(yy) * 3) % 11 == 0: col = dark(c, 0.3)
                    break
            px[x, y] = col + (255,)
    d = ImageDraw.Draw(body)
    for _ in range(18):   # cracks
        x, y = rng.randrange(192), rng.randrange(96)
        for i in range(rng.randrange(3, 7)):
            px[(x + i // 2) % 192, (y + i) % 96] = P[0] + (255,)
    for _ in range(4):   # bones
        x, y = rng.randrange(8, 180), rng.randrange(8, 88)
        L = rng.randrange(5, 9)
        for i in range(L):
            px[x + i, y] = BONE + (255,)
            px[x + i, y + 1] = BONE_D + (255,)
        for k in (0, L - 1):
            px[x + k, y - 1] = BONE + (255,)
            px[x + k, y + 2] = BONE_D + (255,)
    for _ in range(2):   # a skull
        x, y = rng.randrange(8, 180), rng.randrange(10, 86)
        for yy in range(4):
            for xx in range(5):
                if (xx, yy) in ((0, 0), (4, 0), (0, 3), (4, 3)): continue
                px[x + xx, y + yy] = BONE + (255,)
        px[x + 1, y + 1] = P[0] + (255,); px[x + 3, y + 1] = P[0] + (255,)
        px[x + 2, y + 3] = BONE_D + (255,)
    cap = Image.new("RGBA", (64, 18))
    c = cap.load()
    for x in range(64):
        depth = 6 + (1 if (x * 5) % 7 < 3 else 0)
        for y in range(depth):
            col = P[5] if y < 2 else P[4]
            if y >= 2 and (x * 3 + y * 7) % 5 == 0: col = P[6]   # gravel
            if y >= 2 and (x * 11 + y * 5) % 13 == 0: col = P[3]
            c[x, y] = col + (255,)
        c[x, 0] = P[7] + (255,) if x % 6 else P[6] + (255,)
        c[x, depth] = dark(P[3], 0.6) + (255,)
    return cap, body


def style_hewn():
    """Big hewn blocks, uneven widths, chipped corners, some cracked: an old quarry wall."""
    rng = random.Random(8)
    body = Image.new("RGBA", (96, 96), P[1] + (255,))
    px = body.load()
    heights = [16, 20, 12, 18, 14, 16]
    y = 0
    for hgt in heights:
        x = rng.randrange(96)
        left = 96
        while left > 0:
            w = min(left, rng.choice([18, 24, 30, 36, 14]))
            if left - w < 10: w = left
            tone = rng.choice([P[3], P[4], P[3], P[2]])
            cracked = rng.random() < 0.3
            for yy in range(y + 1, y + hgt):
                for xx in range(1, w):
                    X = (x + xx) % 96
                    c = tone
                    if yy == y + 1: c = P[min(7, P.index(tone) + 2)]
                    elif yy == y + 2: c = P[min(7, P.index(tone) + 1)]
                    elif xx == 1: c = P[min(7, P.index(tone) + 1)]
                    elif yy == y + hgt - 1 or xx == w - 1: c = dark(tone, 0.6)
                    elif (xx * 7 + yy * 3) % 17 == 0: c = dark(tone, 0.3)
                    px[X, yy % 96] = c + (255,)
            for (cx, cy) in ((1, y + 1), (w - 1, y + 1), (1, y + hgt - 1), (w - 1, y + hgt - 1)):
                if rng.random() < 0.6: px[(x + cx) % 96, cy % 96] = P[1] + (255,)
            if cracked:
                cx, cy = rng.randrange(4, max(5, w - 4)), y + 2
                for i in range(hgt - 3):
                    cx += rng.choice([-1, 0, 0, 1])
                    px[(x + cx) % 96, (cy + i) % 96] = P[0] + (255,)
            x = (x + w) % 96
            left -= w
        y += hgt
    cap = Image.new("RGBA", (64, 18))
    c = cap.load()
    joints = {0, 22, 41}
    for x in range(64):
        for y in range(7):
            col = P[5] if y < 5 else dark(P[4], 0.4)
            if y == 0: col = P[7]
            if y == 1: col = P[6]
            if x in joints: col = P[1] if y > 0 else P[5]
            elif (x - 1) in joints and 0 < y < 5: col = P[6]
            c[x, y] = col + (255,)
        c[x, 7] = P[0] + (255,)
    return cap, body


def style_rubble():
    """Packed scree: rounded boulders of every size, dark gaps, a rib or a skull among them."""
    rng = random.Random(11)
    w, h = 192, 96
    body = Image.new("RGBA", (w, h), P[0] + (255,))
    px = body.load()
    stones = []
    for _ in range(8000):
        r = rng.choice([3, 4, 4, 5, 6, 7, 9, 11])
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if all(math.hypot(wrapd(x, sx, w), wrapd(y, sy, h)) > r + sr + 0.6 for sx, sy, sr in stones):
            stones.append((x, y, r))
    for sx, sy, r in stones:
        base = rng.choice([P[3], P[3], P[4], P[2]])
        if r <= 4: base = rng.choice([P[2], P[3]])
        for yy in range(int(sy - r - 1), int(sy + r + 2)):
            for xx in range(int(sx - r - 1), int(sx + r + 2)):
                dx, dy = xx + 0.5 - sx, (yy + 0.5 - sy) * 1.15
                dd = math.hypot(dx, dy)
                if dd > r: continue
                nx, ny = dx / r, dy / r
                lit = -0.6 * nx - 0.8 * ny
                c = base
                if dd > r - 1.1: c = dark(base, 0.5) if lit < 0.2 else P[min(7, P.index(base) + 1)]
                elif lit > 0.45: c = P[min(7, P.index(base) + 1)]
                elif lit < -0.45: c = dark(base, 0.45)
                px[xx % w, yy % h] = c + (255,)
    for _ in range(1):   # a skull in the scree
        x, y = rng.randrange(8, 180), rng.randrange(10, 86)
        for yy in range(4):
            for xx in range(5):
                if (xx, yy) in ((0, 0), (4, 0), (0, 3), (4, 3)): continue
                px[x + xx, y + yy] = BONE + (255,)
        px[x + 1, y + 1] = P[0] + (255,); px[x + 3, y + 1] = P[0] + (255,)
    cap = Image.new("RGBA", (64, 18))
    c = cap.load()
    for x in range(64):
        depth = 4 + int(1.5 + 1.5 * math.sin(x * 2 * math.pi / 64 * 4))
        for y in range(depth):
            col = P[5] if (x * 5 + y * 3) % 4 else P[4]
            if (x * 13 + y * 7) % 9 == 0: col = P[6]
            c[x, y] = col + (255,)
        c[x, 0] = P[7] + (255,) if (x // 3) % 3 else P[6] + (255,)
        c[x, depth] = P[1] + (255,)
    return cap, body


def road(kind):
    """64x12 top of the road going back (drawn above the ground line), tiles sideways. Row 11 meets the cap."""
    rng = random.Random({"wild": 1, "strata": 2, "hewn": 3, "scree": 4}[kind])
    img = Image.new("RGBA", (64, 12))
    px = img.load()
    for x in range(64):
        for y in range(12):
            f = y / 11   # 0 far edge .. 1 near edge
            if kind == "wild":
                c = P[3] if f < 0.35 else P[4]
                n = (x * 7 + y * 13) % 11
                if n == 0: c = P[5]
                if n == 5: c = P[2]
            elif kind == "strata":
                c = P[3] if y < 4 else P[4]
                if (x * 3 + y * 5) % 9 == 0: c = P[5]
                if (x * 11 + y) % 17 == 0: c = P[2]
            elif kind == "hewn":
                rowlen = 16 if y < 5 else 22
                off = 0 if y < 5 else 7
                c = P[3] if y < 5 else P[4]
                if (x + off) % rowlen == 0 or y in (4,): c = P[2]
                elif (x + off) % rowlen == 1 or y in (5, 0): c = P[5] if y else P[4]
            else:
                c = P[3] if f < 0.4 else P[4]
                c = rng.choice([c, c, c, P[5], P[2]])
            px[x, y] = c + (255,)
    if kind in ("wild", "scree"):   # a few stones on the road
        for _ in range(5):
            x, y = rng.randrange(64), rng.randrange(3, 10)
            for dx in range(rng.choice([2, 3])):
                px[(x + dx) % 64, y] = P[6] + (255,)
                px[(x + dx) % 64, y + 1] = P[2] + (255,)
    return img


STYLES = [
    ("A  now: bricks of the ground tile", style_bricks, None),
    ("B  wild cave rock", style_wild, "wild"),
    ("C  strata with old bones", style_strata, "strata"),
    ("D  big hewn blocks", style_hewn, "hewn"),
    ("E  packed scree", style_rubble, "scree"),
]

# ------------------------------------------------------------------------------------------- 1-1 location 2


def broken_stair():
    """Ground, rocks and slabs of 1-1 location 2 (PitOfExiles.BrokenStair), world units."""
    ground = [(-20, 9, 0), (9, 14.33, 0), (14.33, 19.67, 0.25), (19.67, 81, 0), (81, 87.67, 0), (87.67, 94.33, -0.5),
              (94.33, 400, 0)]
    rocks = [(29, 77, 1.5), (35, 71, 3), (41, 65, 4.5), (105, 137, 2), (113, 123, 4),
             (165, 169, 1.5), (169, 174, 3), (174, 179, 4.5), (179, 191, 1.5), (200, 205, 3.6)]
    slabs = [(126, 133, 4.25), (196.5, 199.5, 2.25)]
    return ground, rocks, slabs


def heights(x0p, w):
    ground, rocks, _ = broken_stair()
    top = []
    for c in range(w):
        wx = (x0p + c + 0.5) / 16
        h = next((g[2] for g in ground if g[0] <= wx < g[1]), 0)
        for a, b, y in rocks:
            if a <= wx < b: h = max(h, y)
        top.append(round(h * 16))
    return top


def render(cap, body, x0, x1, ylo=-40, yhi=112, roadimg=None):
    """One stretch, world pixels x0..x1 (units) and rows ylo..yhi (pixels, ground line 0), as the game draws it."""
    x0p, w = int(x0 * 16), int((x1 - x0) * 16)
    pad = 40
    T = heights(x0p - pad, w + 2 * pad)
    soft = [sum(T[max(0, c - 32):c + 33]) / len(T[max(0, c - 32):c + 33]) for c in range(len(T))]
    H = yhi - ylo
    img = backdrop(x0p, w, ylo, yhi)
    px = img.load()
    cp, bp = cap.load(), body.load()
    bw, bh = body.size
    nook = [0.0] * len(T)
    for c in range(1, len(T) - 1):
        for side in (-1, 1):
            if T[c + side] > T[c]:
                j = 0
                while j < 6 and 0 <= c - side * j < len(T) and T[c - side * j] == T[c]:
                    nook[c - side * j] = max(nook[c - side * j], 1 - j / 6); j += 1
    # road band above every top (behind the mass)
    road = roadimg or Image.open(os.path.join(ZONE, "cave2", "road_top.png")).convert("RGBA")
    for c in range(w):
        t = T[c + pad]
        rp = road.load()
        for k in range(12):
            wy = t + 12 - k - 1
            row = yhi - 1 - wy
            if 0 <= row < H:
                q = rp[(x0p + c) % road.width, k]
                if q[3]: px[c, row] = q[:3]
    for c in range(w):
        C = c + pad
        t = T[C]
        wx = x0p + c
        for wy in range(ylo, t):
            row = yhi - 1 - wy
            if not (0 <= row < H): continue
            d = t - 1 - wy
            col = None
            if d < 18:
                q = cp[wx % 64, d]
                if q[3]: col = q[:3]
            if col is None:
                col = bp[wx % bw, (-wy - 1) % bh][:3]
            depth = d if d < 30 else max(30, soft[C] - 1 - wy)
            black = 0.35 * (depth / 30) ** 1.3 if d < 30 else 0.35 + 0.25 * min(1, (depth - 30) / 60)
            cool = 0 if d < 30 else 0.4 + 0.6 * min(1, (depth - 30) / 50)
            if d < 18: black = max(black, 0.4 * nook[C])
            col = dark(col, cool)
            rim = 3
            for j in range(3):
                f = C - j
                if f >= 1 and T[f - 1] <= wy < T[f]: rim = j; break
                f = C + j
                if f < len(T) - 1 and T[f + 1] <= wy < T[f]: rim = j; break
            if rim == 0: px[c, row] = OUT; continue
            if rim == 1: col = dark(col, 0.8)
            elif rim == 2: col = dark(col, 0.4)
            k = 1 - black
            px[c, row] = (int(col[0] * k), int(col[1] * k), int(col[2] * k))
    # slabs
    plat = Image.open(os.path.join(ZONE, "cave2", "platform.png")).convert("RGBA")
    for a, b, y in broken_stair()[2]:
        for X in range(int(a * 16), int(b * 16)):
            c = X - x0p
            if not 0 <= c < w: continue
            for k in range(plat.height):
                q = plat.getpixel((X % plat.width, k))
                row = yhi - round(y * 16) + k
                if q[3] and 0 <= row < H: px[c, row] = q[:3]
    return img


_back = None


def backdrop(x0p, w, ylo, yhi):
    global _back
    if _back is None:
        sky = Image.open(os.path.join(ZONE, "cave2", "0_sky.png")).convert("RGBA")
        b = Image.new("RGBA", (3520, 180))
        for x in range(0, 3520, 320): b.paste(sky, (x, 0))
        for f in ("1_far", "2_mid"):
            b.alpha_composite(Image.open(os.path.join(ZONE, "cave2", f + ".png")).convert("RGBA"))
        _back = np.asarray(b.convert("RGB")).astype(float) / 1.3
    H = yhi - ylo
    out = np.zeros((H, w, 3))
    for row in range(H):
        wy = yhi - 1 - row
        br = 150 - 1 - wy   # backdrop row 150 is the ground line
        if 0 <= br < 180:
            xs = (np.arange(w) + x0p // 3) % 3520   # parallax: the backdrop moves slower
            out[row] = _back[br, xs]
    return Image.fromarray(out.astype(np.uint8))


def main():
    rows = []
    font = ImageFont.load_default()
    S = 3
    for name, fn, rk in STYLES:
        cap, body = fn()
        rd = road(rk) if rk else None
        a = render(cap, body, 57, 82, roadimg=rd)
        b = render(cap, body, 162, 187, roadimg=rd)
        sw = Image.new("RGB", (64 + 8 + body.width, 96), (14, 11, 20))
        sw.paste(cap.convert("RGB"), (0, 0))
        sw.paste(body.convert("RGB"), (72, 0))
        row = Image.new("RGB", ((a.width + b.width + 16) * S + sw.width * 2 + 16, a.height * S + 22), (14, 11, 20))
        row.paste(a.resize((a.width * S, a.height * S), Image.NEAREST), (0, 22))
        row.paste(b.resize((b.width * S, b.height * S), Image.NEAREST), ((a.width + 16) * S, 22))
        row.paste(sw.resize((sw.width * 2, sw.height * 2), Image.NEAREST), ((a.width + b.width + 16) * S + 16, 22))
        ImageDraw.Draw(row).text((6, 5), name, fill=(232, 214, 150), font=font)
        rows.append(row)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height + 8 for r in rows)), (8, 6, 12))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height + 8
    out = os.path.join(ROOT, "Art", "Previews", "mass_styles.png")
    sheet.save(out)
    print(out, sheet.size)


# Zones that use a style in the game: the art goes to the zone's folder and every location folder in it
# (the rooms scripts copy the zone's files into the locations, so both stay the same). Every folder gets the style
# in the colours of its own ground_tile (3-3's rooms differ); 1-1 keeps the ramp P was drawn with.
ZONES = ["1-1_PitOfExiles", "1-2_WeepingHollows", "1-3_ChasmOfEchoes", "1-4_JailersDescent", "1-5_HallOfEyes",
         "2-1_AshenWilds", "2-2_ShatteredMarch", "3-1_GildedGate", "3-2_CathedralOfTheEye", "3-3_RoyalHalls"]
ARENAS = ["1-1_CageGraveyard", "1-2_TearLake", "1-3_EchoLedge", "1-4_WardensHall", "1-5_BossArena", "2-1_BurningGrove",
          "2-2_FortCourtyard", "3-1_GuardYard", "3-2_Apse", "3-3_ThroneRoom"]   # the bosses' arenas: their own stone
IN_GAME = {z: (style_hewn, "lit-flags") for z in ZONES + ARENAS}   # "lit-...": mass_lit.lit_road, brighter than the walls
PIT = list(P)


def ramp(tile_path):
    """Eight tones dark to light from a ground tile: one shade under its darkest, then its pixels taken at fixed
    percentiles of brightness, so the stone that covers most of the tile sets the tones and a thin trim or a carpet
    stripe does not."""
    t = Image.open(tile_path).convert("RGB")
    px = sorted(t.getdata(), key=lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2])
    n = len(px)
    out = [dark(px[0], 0.5)] + [px[min(n - 1, int(n * q))] for q in (0.02, 0.15, 0.35, 0.55, 0.75, 0.9, 0.995)]
    for i in range(1, 8):   # tones are looked up by value: keep them apart
        while out[i] in out[:i]: out[i] = tuple(min(255, v + 2) for v in out[i])
    return out


FACE_TO_BACK = 1.4   # the stone's face this many times as bright as the backdrop behind it (1-1 as approved)
HUE_TO_BACK = 0.2    # and this much of the backdrop's own colour in it
ROAD_TO_BACK = 3.4   # the lit road at most this many times the backdrop


def fit(tones, folder, fn):
    """The tones brightened or dimmed so the stone stands FACE_TO_BACK over this folder's backdrop as the game shows
    it, and leaned a little toward the backdrop's colour, so it sits in the same light (mass_light.py measures)."""
    import numpy as np
    import mass_styles as same
    import mass_light
    back = mass_light.backdrop(folder)
    if back is None: return tones
    band = back[60:150].reshape(-1, 3)
    back_l = float((band / 255.0 @ mass_light.W).mean())
    back_c = band.mean(0)
    same.P[:] = P[:] = tones
    cap, body = fn()
    face = float(mass_light.lum(np.asarray(body.convert("RGBA")).astype(float)[:30]).mean() * 0.68)
    k = min(1.8, max(0.35, FACE_TO_BACK * back_l / max(face, 1e-4)))
    bl = max(1e-4, float(back_c / 255.0 @ mass_light.W))
    out = []
    for c in tones:
        c = np.array(c, float) * k
        l = float(c / 255.0 @ mass_light.W)
        c = c * (1 - HUE_TO_BACK) + back_c * (l / bl) * HUE_TO_BACK   # same brightness, the backdrop's colour
        out.append(tuple(int(min(255, max(0, v))) for v in c))
    from mass_lit import lit_road   # the road no more than ROAD_TO_BACK over the backdrop: squeeze the upper tones
    same.P[:] = P[:] = out
    road_l = float(mass_light.lum(np.asarray(lit_road("flags", 33).convert("RGBA")).astype(float)).mean())
    if road_l > ROAD_TO_BACK * back_l:
        lf = FACE_TO_BACK * back_l
        s = max(0.2, (ROAD_TO_BACK * back_l - lf) / max(1e-4, road_l - lf))
        sq = []
        for c in out:
            c = np.array(c, float)
            l = float(c / 255.0 @ mass_light.W)
            if l > lf: c = c * (lf + (l - lf) * s) / l
            sq.append(tuple(int(min(255, max(0, v))) for v in c))
        out = sq
    for i in range(1, 8):
        while out[i] in out[:i]: out[i] = tuple(min(255, v + 2) for v in out[i])
    return out


def write():
    import glob
    from mass_lit import lit_road
    bg = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds")
    for zone, (fn, rk) in IN_GAME.items():
        base = os.path.join(bg, zone)
        for d in [base] + sorted(p for p in glob.glob(os.path.join(base, "*")) if os.path.isdir(p)):
            tile = os.path.join(d, "ground_tile.png")
            if not os.path.exists(tile): continue
            P[:] = PIT if zone == "1-1_PitOfExiles" else fit(ramp(tile), d, fn)   # 1-1 stays as approved: the reference
            import mass_styles as same   # mass_lit reads the palette of the imported module, not of __main__
            same.P[:] = P
            cap, body = fn()
            rd = lit_road(rk[4:], 33) if rk.startswith("lit-") else road(rk)
            cap.save(os.path.join(d, "mass_cap.png"))
            body.save(os.path.join(d, "mass_body.png"))
            rd.save(os.path.join(d, "road_top.png"))
            print("wrote", os.path.relpath(d, bg), P[1], P[7])
    P[:] = PIT
    import mass_styles as same
    same.P[:] = PIT


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["write"]: write()
    else: main()
