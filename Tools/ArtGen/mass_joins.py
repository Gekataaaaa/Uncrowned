"""
How a one-way slab meets the terrain mass: four ways on one test scene (style D with the lit road).
Scene: a tall pier with a lower slab against its face, a slab alone in the air, a low pier with a slab at its own
height (a bridge), another pier.

Run:  python Tools/ArtGen/mass_joins.py   ->  Art/Previews/mass_joins.png
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

import mass_styles as ms
import mass_lit as ml
from mass_styles import P, OUT, dark

ROCKS = [(0, 5, 4.4), (18, 22, 2.2), (27, 31, 2.2)]
SLABS = [(5, 10, 2.25), (12, 16, 3.3), (22, 27, 2.2)]


def scene():
    ms.broken_stair = lambda: ([(-20, 400, 0)], ROCKS, [])
    ms.heights.__globals__["broken_stair"] = ms.broken_stair


BRACKET = "steps"


def bracket(put, c, side, y, kind):
    """Under a slab's end at a wall: c the slab's first column at the wall, side +1 away from a wall on its left, y the row under the slab."""
    def at(k, wy, col): put(c + side * k, wy, col)
    if kind == "steps":
        for i, n in enumerate((14, 11, 8, 5)):
            for k in range(n):
                for r in range(3):
                    at(k, y - i * 3 - r, OUT if k == n - 1 or r == 2 and i == 3 else (P[5] if r == 0 and i == 0 else P[4] if r == 0 else P[3] if r == 1 else P[2]))
    elif kind == "curve":   # one carved corbel stone, its underside a quarter curve into the wall
        R = 13
        for k in range(R + 1):
            depth = int(round((R * R - k * k) ** 0.5))
            for r in range(depth + 1):
                edge = r == depth or k == R
                col = OUT if edge else P[5] if r == 0 else P[2] if r >= depth - 2 or k >= R - 1 else P[4] if k < 3 else P[3]
                at(k, y - r, col)
    elif kind == "strut":   # a stone strut on the slant from the wall up to the slab
        L = 16
        for i in range(L):
            for t in range(4):
                col = OUT if t in (0, 3) else P[4] if t == 1 else P[2]
                at(i + t - 1, y - L + 1 + i, col)
        for k in range(-1, 5):   # its foot in the wall
            at(k - 1, y - L - 1, OUT); at(k - 1, y - L, P[3])
    elif kind in ("stone", "timber", "iron", "arc"):
        L = 20
        if kind == "arc":   # a curved stone brace, bowed out like the inside of an arch
            pts = []
            for i in range(200):
                t = i / 199 * math.pi / 2
                pts.append((L * math.sin(t), -L * math.cos(t)))   # from (0, -L) at the wall to (L, 0) under the slab
            done = set()
            for (xk, yk) in pts:
                nx, ny = math.sin(t := math.atan2(-yk, xk)) * 0, 0
            for xx in range(-1, L + 2):
                for yy in range(-L - 1, 1):
                    r = math.hypot(xx - L, yy + L)   # a quarter arch: its centre below and away from the corner
                    if xx < 0 or yy > 0: continue
                    if r >= L - 4.5 and r <= L + 30 and not (xx > L or yy < -L):
                        dr = r - (L - 4.5)
                        col = OUT if dr < 0.9 else P[5] if dr < 2 else P[4] if dr < 3.2 else P[3] if dr < 4.5 else P[2]
                        if dr >= 4.5 and (xx * 3 + yy * 5) % 13 == 0: col = P[1]
                        if int(math.degrees(math.atan2(-yy, xx))) % 30 == 0 and 0.9 <= dr <= 4.1: col = P[1]
                        at(xx, y + yy, col)
            return
        T = {"stone": 6, "timber": 5, "iron": 3}[kind]
        wood = [(40, 30, 36), (58, 44, 50), (74, 58, 62), (88, 70, 72)]
        for i in range(-1, L + 1):
            for t in range(T):
                if kind == "stone":
                    col = OUT if t in (0, T - 1) else P[5] if t == 1 else P[4] if t == 2 else P[3] if t == 3 else P[2]
                    if i % 9 == 4 and 0 < t < T - 1: col = P[1]
                elif kind == "timber":
                    col = OUT if t in (0, T - 1) else wood[3] if t == 1 else wood[2] if t == 2 else wood[1]
                    if (i * 5 + t * 3) % 11 == 0 and 0 < t < T - 1: col = wood[0]
                    if i in (6, 7, 14, 15) and 0 < t < T - 1: col = P[2] if i % 2 else P[4]   # iron bands
                else:
                    col = OUT if t in (0, T - 1) else (110, 104, 130)
                at(i + t - 1, y - L + 1 + i, col)
        if kind == "stone":   # a pad under the slab and a foot block in the wall
            for k in range(L - 3, L + 4):
                for r in range(3): at(k, y - r, OUT if r == 2 or k in (L - 3, L + 3) else P[4] if r == 0 else P[3])
            for k in range(0, 5):
                for r in range(4): at(k, y - L - 2 + r, OUT if r == 0 or k == 4 else P[3] if r == 3 else P[2])
        if kind == "timber":   # iron plates where it meets wall and slab
            for k in range(L - 2, L + 4): at(k, y, P[2]); at(k, y - 1, OUT)
            for r in range(5): at(0, y - L - 1 + r, P[2]); at(1, y - L - 1 + r, OUT)
        if kind == "iron":   # a triangle frame: a bar under the slab too, rivets, a ring
            for k in range(0, L + 2):
                at(k, y, (110, 104, 130)); at(k, y - 1, OUT)
            for k in (2, L // 2, L): at(k, y, P[7])
            for r in range(L + 2): at(0, y - r, OUT if r % 5 else P[7])
            for dx, dy in ((7, 5), (8, 5), (6, 6), (9, 6), (6, 7), (9, 7), (7, 8), (8, 8)): at(dx, y - dy, (110, 104, 130))
    elif kind == "post":   # the same stone post as the free ends, set against the wall
        for wy in range(0, y + 1):
            for k in range(6):
                col = OUT if k in (0, 5) else P[4] if k == 1 else P[3] if k < 4 else P[2]
                if (wy % 16) == 0 and 0 < k < 5: col = P[2]
                at(k + 1, wy, col)
        for k in range(0, 8):
            at(k, y, OUT if k in (0, 7) else P[4]); at(k, 0, OUT if k in (0, 7) else P[3])
    elif kind == "block":   # one chunky block with a cut corner
        W, H = 12, 10
        for k in range(W):
            for r in range(H):
                if k + (H - r) > W + 3: continue
                edge = r == H - 1 or k == W - 1 or k + (H - r) == W + 3
                col = OUT if edge else P[5] if r == 0 else P[4] if k < 2 else P[3] if r < 6 else P[2]
                at(k, y - r, col)


def slabs(img, cap, road, x0p, yhi, T, pad, how):
    px = img.load()
    H, w = img.height, img.width
    cp, rp = cap.load(), road.load()

    def put(c, wy, col):
        row = yhi - 1 - wy
        if 0 <= c < w and 0 <= row < H: px[c, row] = col

    def inside(c, wy):   # behind the rock face: the mass hides it
        C = c + pad
        return 0 <= C < len(T) and wy < T[C]

    for a, b, y in SLABS:
        top = round(y * 16)
        c0, c1 = int(a * 16) - x0p, int(b * 16) - x0p
        wallL = T[c0 - 1 + pad] >= top - 1
        wallR = T[c1 + pad] >= top - 1
        thick = 7
        for c in range(c0, c1):
            X = c + x0p
            for k in range(12):
                if not inside(c, top + 11 - k): put(c, top + 11 - k, rp[X % road.width, k][:3])
            under = thick + ((X * 7) % 5 < 2)
            if how == "rock":   # the underside tapers like a ledge broken off the rock
                fromL = c - c0 if not wallL else 99
                fromR = c1 - 1 - c if not wallR else 99
                if wallL and wallR:   # held at both ends: an arch
                    span = (c1 - c0) / 2
                    dist = min(c - c0, c1 - 1 - c)
                    under = thick + max(0, int(12 * (1 - dist / span) ** 2))
                elif wallL or wallR:
                    span = c1 - c0
                    dist = (c - c0) if wallL else (c1 - 1 - c)
                    under = thick + max(0, int(14 * (1 - dist / span) ** 1.6))
                if not (wallL or wallR):
                    m = min(c - c0, c1 - 1 - c)
                    under = thick + min(m // 2, 12)
            edge = 3
            if not wallL and c - c0 < 3: edge = c - c0
            if not wallR and c1 - 1 - c < 3: edge = c1 - 1 - c
            for d in range(under + 1):
                wy = top - 1 - d
                if inside(c, wy): continue
                if d == under or edge == 0: put(c, wy, OUT); continue
                q = cp[X % 64, d] if d < 18 else (0, 0, 0, 0)
                col = q[:3] if q[3] else ms.dark(P[3], 0.2 + 0.5 * d / max(1, under))
                if edge == 1: col = dark(col, 0.8)
                elif edge == 2: col = dark(col, 0.4)
                put(c, wy, col)
        if how in ("corbel", "posts"):   # something under the end at the wall holds it up
            for side, c, wall in ((1, c0, wallL), (-1, c1 - 1, wallR)):
                if wall: bracket(put, c, side, top - 1 - thick - 1, BRACKET)
        if how == "posts":   # a stone post under every end in the air, down to the ground
            for c, wall in ((c0 + 3, wallL), (c1 - 9, wallR)):
                if wall: continue
                for wy in range(0, top - 1 - thick - 1):
                    for k in range(6):
                        col = OUT if k in (0, 5) else P[4] if k == 1 else P[3] if k < 4 else P[2]
                        if (wy % 16) == 0 and 0 < k < 5: col = P[2]
                        put(c + k, wy, col)
                for k in range(-1, 7):   # its cap
                    put(c + k, top - 1 - thick - 1, OUT if k in (-1, 6) else P[4])
                    put(c + k, 0, OUT if k in (-1, 6) else P[3])


def main():
    scene()
    cap, body = ms.style_hewn()
    road = ml.lit_road("flags", 33)
    font = ImageFont.load_default()
    S = 3
    x0, x1, ylo, yhi = 1, 31, -8, 96
    rows = []
    global BRACKET
    for name, how, br in (("C2  as you saw it: thin strut", "posts", "strut"),
                          ("C2a  a thick hewn stone strut, a pad under the slab, a foot in the wall", "posts", "stone"),
                          ("C2b  a dark timber beam with iron bands and plates", "posts", "timber"),
                          ("C2c  an iron triangle bracket with rivets", "posts", "iron"),
                          ("C2d  a curved stone brace", "posts", "arc")):
        BRACKET = br
        img = ml.render(cap, body, road, x0, x1, ylo=ylo, yhi=yhi, lit=True)
        x0p = int(x0 * 16)
        T = ms.heights(x0p - 40, img.width + 80)
        slabs(img, cap, road, x0p, yhi, T, 40, how)
        row = Image.new("RGB", (img.width * S, img.height * S + 22), (14, 11, 20))
        row.paste(img.resize((img.width * S, img.height * S), Image.NEAREST), (0, 22))
        ImageDraw.Draw(row).text((6, 5), name, fill=(232, 214, 150), font=font)
        rows.append(row)
    sheet = Image.new("RGB", (rows[0].width * 2 + 12, (rows[0].height + 8) * 3), (8, 6, 12))
    for i, r in enumerate(rows):
        sheet.paste(r, ((i % 2) * (r.width + 12), (i // 2) * (r.height + 8)))
    out = os.path.join(ms.ROOT, "Art", "Previews", "mass_brackets.png")
    sheet.save(out)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
