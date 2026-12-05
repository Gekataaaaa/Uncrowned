"""
Second round of terrain-mass styles (see mass_styles.py), lit from above: the road is the brightest surface with one
bright lip at its front edge, detail sits in the first rows under the top, the rock goes dark and quiet with depth,
and the shape itself is alive: chipped corners, a lip over the face, rubble at the foot of a tall face.

Run:  python Tools/ArtGen/mass_lit.py   ->  Art/Previews/mass_lit.png
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mass_styles as ms
from mass_styles import P, OUT, BONE, BONE_D, dark, voronoi, shade_cells

ROOT = ms.ROOT


def lit_road(kind, seed):
    """64x12, row 0 the far edge, row 11 the near lip: dimmer far off, brightest at the lip."""
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 12))
    px = img.load()
    for x in range(64):
        for y in range(12):
            c = P[4] if y < 3 else P[5]
            if y >= 10: c = P[6]
            if y == 11: c = P[7] if (x * 5) % 13 else P[6]
            if kind == "flags" and 2 < y < 10 and (x + (0 if y < 6 else 9)) % 21 == 0: c = P[4]
            if kind == "flags" and y == 6: c = P[4] if x % 3 else P[5]
            px[x, y] = c + (255,)
    for _ in range({"rock": 7, "flags": 3, "earth": 10, "scree": 14}[kind]):   # pebbles with a shadow
        x, y = rng.randrange(64), rng.randrange(2, 9)
        n = rng.choice([1, 2, 2, 3])
        for dx in range(n):
            px[(x + dx) % 64, y] = P[6] + (255,)
            px[(x + dx) % 64, y + 1] = P[3] + (255,)
    if kind == "earth":
        for _ in range(2):   # a bone in the dust
            x, y = rng.randrange(64), rng.randrange(3, 8)
            for dx in range(5):
                px[(x + dx) % 64, y] = BONE + (255,)
    return img


def cap_from(rows, seed, bottom=(8, 12), cracks=4, notch=True):
    """64x18 cap: rows[i] is the colour list for row i (picked per pixel), the lower edge ragged, cracks going down."""
    rng = random.Random(seed)
    img = Image.new("RGBA", (64, 18))
    px = img.load()
    depth = []
    d = rng.randint(*bottom)
    for x in range(64):
        if rng.random() < 0.3: d = max(bottom[0], min(bottom[1], d + rng.choice([-1, 1])))
        depth.append(d)
    depth[-1] = depth[0]
    for x in range(64):
        for y in range(depth[x]):
            px[x, y] = rng.choice(rows[min(y, len(rows) - 1)]) + (255,)
        px[x, depth[x]] = P[1] + (255,)
    for _ in range(cracks):
        x, y = rng.randrange(64), 2
        for i in range(rng.randrange(4, 9)):
            if y >= depth[x % 64]: break
            px[x % 64, y] = P[1] + (255,)
            px[(x + 1) % 64, y] = dark(px[(x + 1) % 64, y][:3], 0.5) + (255,)
            y += 1
            x += rng.choice([-1, 0, 0, 1])
    if notch:   # chips out of the face just under the lip
        for _ in range(5):
            x = rng.randrange(64)
            for dx in range(rng.choice([2, 3, 4])):
                px[(x + dx) % 64, 2] = P[3] + (255,)
                px[(x + dx) % 64, 3] = P[2] + (255,)
    return img


# --------------------------------------------------------------------------------------------- styles

def f_rock():
    """F: one rock: big quiet slabs, the detail all in a broken band under the lip."""
    rng = random.Random(21)
    idx, gap = voronoi(16, 192, 96, rng, 1.0, 1.6)
    body = shade_cells(idx, gap, rng, [P[2], P[3], P[2]], P[1], 192, 96, gapw=1.0, speck=0.02)
    cap = cap_from([[P[7]], [P[6], P[6], P[5]], [P[5], P[5], P[4]], [P[4], P[5]], [P[4], P[4], P[3]], [P[4], P[3]],
                    [P[3], P[4]], [P[3]]], 22, (8, 12))
    return cap, body, lit_road("rock", 23)


def g_blocks():
    """G: hewn blocks done again: tall courses, no stripes, one coping slab with a bright lip."""
    rng = random.Random(31)
    body = Image.new("RGBA", (192, 96), P[1] + (255,))
    px = body.load()
    y = 0
    for hgt in (26, 22, 24, 24):
        x, left = rng.randrange(192), 192
        while left > 0:
            w = min(left, rng.choice([30, 38, 46, 54]))
            if left - w < 20: w = left
            tone = rng.choice([P[2], P[3], P[2]])
            for yy in range(y + 1, y + hgt):
                for xx in range(1, w):
                    c = tone
                    if yy == y + 1 and xx < w - 2: c = P[P.index(tone) + 1]   # a faint top edge only
                    elif (xx * 7 + yy * 5) % 23 == 0: c = dark(tone, 0.3)
                    px[(x + xx) % 192, yy % 96] = c + (255,)
            for cx, cy in ((1, y + 1), (w - 1, y + 1), (1, y + hgt - 1), (w - 1, y + hgt - 1)):
                px[(x + cx) % 192, cy % 96] = P[1] + (255,)
            if rng.random() < 0.35:
                cx = rng.randrange(6, max(7, w - 6))
                for i in range(rng.randrange(5, hgt - 2)):
                    cx += rng.choice([-1, 0, 0, 1])
                    px[(x + cx) % 192, (y + 2 + i) % 96] = P[1] + (255,)
            x, left = (x + w) % 192, left - w
        y += hgt
    cap = cap_from([[P[7]], [P[6]], [P[5]], [P[5]], [P[5], P[4]], [P[4]], [P[4]], [P[3]]], 32, (8, 8), cracks=2)
    cp = cap.load()
    for x in range(0, 64, 32):   # coping joints
        for yy in range(2, 8): cp[x, yy] = P[2] + (255,)
    return cap, body, lit_road("flags", 33)


def h_earth():
    """H: packed earth over rock: the Pit's floor of dust and old bones on top, dark stone under it."""
    rng = random.Random(41)
    idx, gap = voronoi(10, 192, 96, rng, 1.0, 2.0)
    body = shade_cells(idx, gap, rng, [P[2], P[2], P[3]], P[1], 192, 96, gapw=0.9, speck=0.01)
    cap = cap_from([[P[7], P[6]], [P[6], P[5]], [P[5], P[5], P[4]], [P[5], P[4], P[4]], [P[4], P[4], P[3]],
                    [P[4], P[3]], [P[3], P[4], P[3]], [P[3], P[2]], [P[3], P[2]], [P[2], P[3]]], 42, (12, 16), cracks=2, notch=False)
    cp = cap.load()
    for _ in range(6):   # pebbles and bones caught in the earth
        x, y = rng.randrange(64), rng.randrange(4, 11)
        if rng.random() < 0.4:
            for dx in range(4): cp[(x + dx) % 64, y] = BONE + (255,)
            cp[x % 64, y - 1] = BONE + (255,); cp[(x + 3) % 64, y - 1] = BONE + (255,)
        else:
            cp[x, y] = P[6] + (255,); cp[(x + 1) % 64, y] = P[5] + (255,); cp[x, y + 1] = P[2] + (255,)
    return cap, body, lit_road("earth", 43)


def i_scree():
    """I: scree again, quieter: boulders dark and close in tone, a lit gravel lip on top."""
    cap0, body0 = ms.style_rubble()
    b = np.asarray(body0).astype(float)
    b[..., :3] *= 0.72
    body = Image.fromarray(b.astype(np.uint8))
    cap = cap_from([[P[7], P[6]], [P[6], P[5]], [P[5], P[6], P[4]], [P[4], P[5]], [P[4], P[3]], [P[3]]], 52, (5, 8), cracks=0)
    return cap, body, lit_road("scree", 53)


STYLES = [
    ("D  last time: hewn blocks", None, dict()),
    ("F  one rock, detail under the lip; chipped corners, rubble at the foot", f_rock, dict(chip=True, rubble=True)),
    ("G  hewn blocks again: tall courses, one bright coping; lip over the face", g_blocks, dict(lip=True, rubble=True)),
    ("H  packed earth with bones over dark rock; chipped corners", h_earth, dict(chip=True, rubble=False)),
    ("I  quiet scree under a gravel lip; chipped corners, rubble", i_scree, dict(chip=True, rubble=True)),
]


# --------------------------------------------------------------------------------------------- render

SMOOTH, FALL = 32, (80, 60)   # the old depth light
FLAT = True   # as TerrainMass now: one light over all the stone
TUCK = 8      # a face's rim runs on this far past the lower neighbour's top (TerrainMass.Rim)


def render(cap, body, road, x0, x1, ylo=-40, yhi=112, chip=False, lip=False, rubble=False, lit=True):
    x0p, w = int(x0 * 16), int((x1 - x0) * 16)
    pad = 120
    T = ms.heights(x0p - pad, w + 2 * pad)
    N = len(T)
    R = SMOOTH
    soft = [sum(T[max(0, c - R):c + R + 1]) / len(T[max(0, c - R):c + R + 1]) for c in range(N)]
    H = yhi - ylo
    img = ms.backdrop(x0p, w, ylo, yhi)
    px = img.load()
    cp, bp, rp = cap.load(), body.load(), road.load()
    bw, bh = body.size

    def put(c, wy, col):
        row = yhi - 1 - wy
        if 0 <= c < w and 0 <= row < H: px[c, row] = col

    # road band above every top
    for c in range(w):
        t = T[c + pad]
        for k in range(12):
            q = rp[(x0p + c) % road.width, k]
            put(c, t + 11 - k, q[:3])
    nook = [0.0] * N
    for c in range(1, N - 1):
        for side in (-1, 1):
            if T[c + side] > T[c]:
                j = 0
                while j < 6 and 0 <= c - side * j < N and T[c - side * j] == T[c]:
                    nook[c - side * j] = max(nook[c - side * j], 1 - j / 6); j += 1
    for c in range(w):
        C = c + pad
        t = T[C]
        wx = x0p + c
        for wy in range(ylo, t):
            d = t - 1 - wy
            col = None
            if d < 18:
                q = cp[wx % 64, d]
                if q[3]: col = q[:3]
            if col is None: col = bp[wx % bw, (-wy - 1) % bh][:3]
            depth = d if d < 30 else max(30, soft[C] - 1 - wy)
            if lit:   # light from above: the top stays bright, the face falls into shadow
                if FLAT:   # as TerrainMass.Light: a lit lip, then one shade everywhere
                    q6 = min(1, d / 6); black, cool = 0.28 * q6, 0.5 * q6
                else:
                    black = 0.2 * (depth / 30) ** 1.5 if d < 30 else 0.2 + 0.45 * min(1, (depth - 30) / FALL[0])
                    cool = (0.3 * depth / 30 if SMOOTH > 32 else 0) if d < 30 else 0.3 + 0.7 * min(1, (depth - 30) / FALL[1])
            else:
                black = 0.35 * (depth / 30) ** 1.3 if d < 30 else 0.35 + 0.25 * min(1, (depth - 30) / 60)
                cool = 0 if d < 30 else 0.4 + 0.6 * min(1, (depth - 30) / 50)
            if d < 18: black = max(black, 0.45 * nook[C])
            col = dark(col, cool)
            rim, face = 3, 0
            for j in range(3):
                f = C - j
                if f >= 1 and T[f - 1] - TUCK <= wy < T[f] and T[f - 1] < T[f]: rim, face = j, -1; break
                f = C + j
                if f < N - 1 and T[f + 1] - TUCK <= wy < T[f] and T[f + 1] < T[f]: rim, face = j, 1; break
            if chip and rim < 3 and d <= 2 - rim:   # a corner knocked off
                continue
            if rim == 0: put(c, wy, OUT); continue
            if rim == 1: col = dark(col, 0.8)
            elif rim == 2: col = dark(col, 0.4)
            k = 1 - black
            put(c, wy, (int(col[0] * k), int(col[1] * k), int(col[2] * k)))
    rng = random.Random(x0p)
    for C in range(1, N - 1):
        c = C - pad
        for side in (-1, 1):
            n = C + side
            if T[n] >= T[C]: continue
            t = T[C]
            if lip:   # the coping sticks out a pixel over the face
                put(c + side, t - 1, P[7]); put(c + side, t - 2, P[5]); put(c + side, t - 3, OUT)
                put(c + 2 * side, t - 1, OUT); put(c + side * 2, t - 2, OUT)
            if rubble and t - T[n] >= 20:   # fallen stones at the foot of a tall face
                base, x = T[n], c + side
                for _ in range(rng.randrange(2, 4)):
                    r = rng.choice([1, 2, 2, 3])
                    for yy in range(r + 1):
                        for xx in range(-r, r + 1):
                            if xx * xx + (yy * 1.3) ** 2 > r * r + 1: continue
                            col = P[5] if yy == r or (yy == r - 1 and xx < 0) else P[3] if xx < r - 1 else P[2]
                            put(x + xx * side * -1 + side * (r + 1), base + yy, col)
                    x += side * (2 * r + 1 + rng.randrange(0, 4))
    for a, b, y in ms.broken_stair()[2]:   # slabs from the cap, a lit lip, a rough underside
        top = round(y * 16)
        for X in range(int(a * 16), int(b * 16)):
            c = X - x0p
            if not 0 <= c < w: continue
            for k in range(12): put(c, top + 11 - k, rp[X % road.width, k][:3])
            th = 6 + ((X * 7) % 5 < 2)
            for d in range(th):
                q = cp[X % 64, d]
                put(c, top - 1 - d, q[:3] if q[3] else P[2])
            put(c, top - 1 - th, OUT)
    return img


def main():
    font = ImageFont.load_default()
    S = 3
    rows = []
    for name, fn, opt in STYLES:
        if fn is None:
            cap, body = ms.style_hewn(); road = ms.road("hewn"); opt = dict(lit=False)
        else:
            cap, body, road = fn()
        a = render(cap, body, road, 57, 82, **opt)
        b = render(cap, body, road, 162, 187, **opt)
        row = Image.new("RGB", ((a.width + b.width + 16) * S, a.height * S + 22), (14, 11, 20))
        row.paste(a.resize((a.width * S, a.height * S), Image.NEAREST), (0, 22))
        row.paste(b.resize((b.width * S, b.height * S), Image.NEAREST), ((a.width + 16) * S, 22))
        ImageDraw.Draw(row).text((6, 5), name, fill=(232, 214, 150), font=font)
        rows.append(row)
    sheet = Image.new("RGB", (rows[0].width, sum(r.height + 8 for r in rows)), (8, 6, 12))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height + 8
    out = os.path.join(ROOT, "Art", "Previews", "mass_lit.png")
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
