"""
The boss arenas, one per boss, as the user picked them from Art/Previews/arena_options_<zone>.png (2026-12-04):

  1-1 Grave Gnawer      C  cage graveyard: exiles' cages hung on chains from the dark, fallen ones burst and gnawed
  1-2 Mother of Murmurs B  lake of tears: a wall of weeping faces, their tears dripping into a shallow pool
  1-3 Echo Wyrm         B  stone organ: stalactites grown into organ pipes, rings of sound in the dark
  1-4 the Jailer        B  the winch: cell gates on chains, the great winch wheel and its key ring (prop)
  1-5 Eyeless Sovereign B  a mockery of the royal court: spine columns, stolen torn banners, stolen-eye oculi
  2-1 Ashen Stag        C  the sacred oak: a dead oak hung with antlers (prop), standing stones, burnt wood
  2-2 Iron Marshal      C  on the wall: battlements, the burnt border far below, the stair tower (prop)
  3-1 Ser Halvard       C  the Kingsguard yard: shields with the Eye, weapon racks, the training rack (prop)
  3-2 High Seer         A  the apse: lancet windows throwing beams onto the floor, the altar screen (prop)
  3-3 King Aurelian     B  sunset: tall windows, slanting light, curtains; the golden throne stays

An arena's 1_back (320x180, floor top at y=150) is laid once per screen across the arena, so it tiles and repeats
2-3 times: anything big and one of a kind is a prop instead (StageTheme.throne), placed once near the arena's end.
PrototypeBootstrap.BuildBossArena lines the copies up so that prop always stands at x = 230 of the layer: keep
lit things (torches, candles) away from x 190..270.
Flat fills are shaded and crisped like the zones' own layers (pixel-backdrops skill); the game draws them 1.3x darker.

Writes Assets/Resources/Art/Backgrounds/<arena>/1_back.png (+ the floor set for new arena folders),
       Assets/Resources/Art/Backgrounds/Props/<prop>.png, Art/Previews/arenas.png
Run:   python Tools/ArtGen/arenas.py   then   python Tools/ArtGen/arena_fade.py
"""
import math
import os
import random
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import lighting                                    # noqa: E402
from halls_rooms import crisp                       # noqa: E402
from pixel import hexc, OUTLINE                     # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ART = os.path.join(ROOT, "Assets", "Resources", "Art")
BG = os.path.join(ART, "Backgrounds")
PROPS = os.path.join(BG, "Props")
W, H, G = 320, 180, 150


def C(c, a=255):
    if isinstance(c, str):
        return hexc(c, a)
    return tuple(c) if len(c) == 4 else tuple(c[:3]) + (a,)


def mix(a, b, t):
    a, b = C(a), C(b)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Back:
    """A 320-wide layer that tiles: drawn on a sheet three layers wide, the overhang folded round at the end."""

    def __init__(s, w=W, h=H, wrap=True):
        s.wrap, s.w, s.h = wrap, w, h
        s.ox = w if wrap else 0
        s.img = Image.new("RGBA", (w * 3 if wrap else w, h), (0, 0, 0, 0))
        s.fx = Image.new("RGBA", s.img.size, (0, 0, 0, 0))
        s.post = Image.new("RGBA", s.img.size, (0, 0, 0, 0))   # unshaded detail (mortar), laid after the shading
        s.d, s.df, s.dp = ImageDraw.Draw(s.img), ImageDraw.Draw(s.fx), ImageDraw.Draw(s.post)

    def _p(s, pts):
        return [(x + s.ox, y) for x, y in pts]

    def rect(s, x0, y0, x1, y1, c):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
        s.d.rectangle([x0 + s.ox, y0, x1 + s.ox, y1], fill=C(c))

    def poly(s, pts, c):
        s.d.polygon(s._p(pts), fill=C(c))

    def ell(s, x0, y0, x1, y1, c):
        s.d.ellipse([x0 + s.ox, y0, x1 + s.ox, y1], fill=C(c))

    def line(s, pts, c, w=1):
        s.d.line(s._p(pts), fill=C(c), width=w)

    def dot(s, x, y, c):
        s.d.point((x + s.ox, y), fill=C(c))

    def prect(s, x0, y0, x1, y1, c):
        s.dp.rectangle([x0 + s.ox, y0, x1 + s.ox, y1], fill=C(c))

    # see-through light, kept off the shading
    def frect(s, x0, y0, x1, y1, c, a):
        s.df.rectangle([x0 + s.ox, y0, x1 + s.ox, y1], fill=C(c, a))

    def fpoly(s, pts, c, a):
        s.df.polygon(s._p(pts), fill=C(c, a))

    def fell(s, x0, y0, x1, y1, c, a):
        s.df.ellipse([x0 + s.ox, y0, x1 + s.ox, y1], fill=C(c, a))

    def glow(s, x, y, r, c, a=40, ry=None):
        """Light in three dithered rings: the backdrop shows through between its pixels."""
        ry = ry or r
        img = Image.new("RGBA", s.fx.size, (0, 0, 0, 0))
        px = img.load()
        for yy in range(max(0, int(y - ry)), min(s.h, int(y + ry) + 1)):
            for xx in range(int(x - r), int(x + r) + 1):
                d = ((xx - x) / r) ** 2 + ((yy - y) / ry) ** 2
                if d > 1:
                    continue
                band = 3 if d < 0.15 else 2 if d < 0.45 else 1
                if band == 1 and (xx + yy) % 2:
                    continue
                px[xx + s.ox, yy] = C(c, int(a * band / 2))
        s.fx = Image.alpha_composite(s.fx, img)
        s.df = ImageDraw.Draw(s.fx)

    def beam(s, x0, x1, xb0, xb1, y0, y1, c, a=34):
        """A wedge of light, dithered at its edges."""
        img = Image.new("RGBA", s.fx.size, (0, 0, 0, 0))
        px = img.load()
        for y in range(int(y0), int(y1)):
            t = (y - y0) / max(1, y1 - y0)
            l, r = x0 + (xb0 - x0) * t, x1 + (xb1 - x1) * t
            for x in range(int(l), int(r) + 1):
                e = min(x - l, r - x)
                if e < 2 and (x + y) % 2:
                    continue
                px[x + s.ox, y] = C(c, int(a * (1 - 0.5 * t)))
        s.fx = Image.alpha_composite(s.fx, img)
        s.df = ImageDraw.Draw(s.fx)

    def apply_strata(s, body, out):
        c, seed = s.strata
        r = random.Random(seed)
        src, a = np.array(body), np.array(out).astype(float)
        cc = C(c)
        wall = (src[..., 0] == cc[0]) & (src[..., 1] == cc[1]) & (src[..., 2] == cc[2])
        yy, xx = np.indices(wall.shape)
        k = np.ones(wall.shape)
        for i in range(4):
            y0 = 30 + i * 28 + r.randint(-4, 4)
            ph, amp = r.random() * 6, r.randint(3, 6)
            u = 2 * np.pi * xx / s.w
            ya = y0 + amp * np.sin(2 * u + ph) + 2 * np.sin(5 * u + ph * 2)
            yb = ya + 12 + 4 * np.sin(3 * u + ph)
            inside = (yy >= ya) & (yy <= yb)
            edge = ((np.abs(yy - ya) < 2) | (np.abs(yy - yb) < 2)) & ((xx + yy) % 2 == 0)
            k = np.where(inside & ~edge, k * 0.9, k)
        a[..., :3] *= np.where(wall, k, 1.0)[..., None]
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

    def fold(s, img):
        if not s.wrap:
            return img
        w = s.w
        body = img.crop((w, 0, 2 * w, s.h))
        body.alpha_composite(img.crop((0, 0, w, s.h)))
        body.alpha_composite(img.crop((2 * w, 0, 3 * w, s.h)))
        return body

    def finish(s, top_dark=0, crisp_k=1.3, line=0.35, thr=0.05):
        """Shade every flat region, then crisp it so it doesn't melt into murk once the game darkens it."""
        body = s.fold(s.img)
        out = lighting.shade_flat(body, wrap=s.wrap, skip=[C(c) for c in getattr(s, "walls", [])])   # masonry stays flat
        if getattr(s, "strata", None):
            out = s.apply_strata(body, out)
        post = s.fold(s.post)
        hit = np.array(post)[..., 3] > 0
        if hit.any():                                       # mortar only where the wall itself still shows
            wall = np.array(body)
            pa = np.array(post)
            same = np.zeros(hit.shape, bool)
            for c in getattr(s, "walls", []):
                cc = C(c)
                same |= (wall[..., 0] == cc[0]) & (wall[..., 1] == cc[1]) & (wall[..., 2] == cc[2])
            pa[..., 3] = np.where(hit & same, 255, 0)
            o = np.array(out).astype(float)
            m = pa[..., 3] > 0
            o[m, :3] *= pa[m, :3] / 255.0                    # mortar colour as a multiplier on the shaded wall
            out = Image.fromarray(o.astype(np.uint8))
        out = crisp(out, k=crisp_k, thr=thr, line=line)
        if top_dark:
            a = np.array(out).astype(float)
            for y in range(top_dark):
                k = 0.55 + 0.45 * (int(5 * y / top_dark) / 5)
                a[y, :, :3] *= k
            out = Image.fromarray(a.astype(np.uint8))
        out.alpha_composite(s.fold(s.fx))
        return out


# ------------------------------------------------------------------ shared painters

def chain(L, x, y0, y1, c, link="#000"):
    for y in range(int(y0), int(y1), 4):
        if (y // 4) % 2:
            L.rect(x - 1, y, x + 1, y + 3, c)
            L.dot(x, y + 1, link if link != "#000" else mix(c, "#000000", 0.6))
        else:
            L.rect(x, y, x + 1, y + 3, c)


def stalactites(L, c, rim, seed, n=10, big=36, y0=0):
    """Hanging groups, long in the middle of a group, bare vault between."""
    r = random.Random(seed)
    x = r.randint(0, 40)
    while x < W:
        k_n = r.randint(2, 5)
        top = r.randint(big // 2, big)
        for i in range(k_n):
            k = 1 - abs(i - (k_n - 1) / 2) / max(1, k_n / 2)
            ln, w = int(top * (0.35 + 0.65 * k) * r.uniform(0.8, 1.1)), r.randint(2, 3 + int(4 * k))
            xx = x + i * r.randint(6, 11)
            L.poly([(xx - w, y0), (xx + w, y0), (xx + 1, y0 + ln), (xx, y0 + ln)], c)
            L.line([(xx - w, y0), (xx, y0 + ln - 2)], rim)
        x += k_n * 9 + r.randint(30, 90)


def rock_wall(L, c, seed, strata="#000", top=0, bottom=H):
    """A cave wall: one fill with slabs of a second tone and seams, so shade_flat gives it relief."""
    r = random.Random(seed)
    L.rect(-4, top, W + 4, bottom, c)
    # strata: bands a shade darker, applied after the shading (Back.finish) so they carry no outline
    L.strata = (c, seed)


def floor_skirt(L, c, y=G - 6):
    """Rock or stone down to the bottom: the layer stands on the floor and fills behind the road."""
    L.rect(-4, y, W + 4, H, c)


def bones(L, x, y, r, c="#b8ad94"):
    for _ in range(r.randint(3, 6)):
        bx, by = x + r.randint(-12, 12), y - r.randint(0, 3)
        ln = r.randint(4, 8)
        L.rect(bx, by, bx + ln, by + 1, c)
        L.rect(bx - 1, by - 1, bx, by + 2, c)
        L.rect(bx + ln, by - 1, bx + ln + 1, by + 2, c)
    sx = x + r.randint(-6, 6)
    L.ell(sx - 3, y - 6, sx + 3, y - 1, c)
    L.rect(sx - 1, y - 4, sx, y - 3, "#1a1418")
    L.rect(sx + 2, y - 4, sx + 3, y - 3, "#1a1418")


def crystal(L, x, y, h, c, rim):
    w = max(2, h // 4)
    L.poly([(x - w, y), (x - w + 1, y - h + w), (x, y - h), (x + w, y - h + w + 2), (x + w, y)], c)
    L.poly([(x, y - h), (x + w, y - h + w + 2), (x + w, y), (x + 1, y)], rim)
    L.glow(x, y - h // 2, h * 1.6, rim, 26)


def cage(L, x, y, w, h, c, r, skeleton=False, burst=False):
    """A hanging iron cage: a domed top with a ring, 2 px bars, a floor plate."""
    bar = mix(c, "#ffffff", 0.12)
    L.poly([(x - w // 2, y + 6), (x - w // 2 + 3, y + 1), (x + w // 2 - 3, y + 1), (x + w // 2, y + 6)], c)
    L.rect(x - 1, y - 3, x + 1, y + 1, c)
    for i, bx in enumerate(range(x - w // 2, x + w // 2 + 1, 4)):
        if burst and i in (2, 3):
            L.rect(bx, y + 6, bx + 1, y + 10, bar)
            L.poly([(bx, y + h - 2), (bx + 1, y + h - 2), (bx + 5 * (1 if i == 3 else -1), y + h - 10)], bar)
            continue
        L.rect(bx, y + 6, bx + 1, y + h, bar if i % 2 else c)
    L.rect(x - w // 2 - 1, y + h // 2, x + w // 2 + 1, y + h // 2 + 1, c)
    L.rect(x - w // 2 - 1, y + h, x + w // 2 + 1, y + h + 2, c)
    if skeleton:
        L.ell(x - 3, y + h - 12, x + 2, y + h - 7, "#b8ad94")
        L.rect(x - 2, y + h - 7, x, y + h - 1, "#b8ad94")
        L.rect(x - 5, y + h - 5, x + 4, y + h - 4, "#9a907a")


# ------------------------------------------------------------------ 1-1 the cage graveyard

def a_cages():
    L = Back()
    rock_wall(L, "#2a2238", 11)
    stalactites(L, "#1c1628", "#3e3254", 12, big=40)
    r = random.Random(13)
    for x, y, w, h, sk in ((34, 40, 20, 28, False), (104, 22, 18, 26, True), (176, 54, 22, 30, False),
                           (232, 30, 18, 26, False), (292, 46, 20, 28, True)):
        chain(L, x, 0, y - 2, "#4a4250")
        cage(L, x, y, w, h, "#3c3644", r, skeleton=sk)
    # fallen cages along the back of the floor, burst open and gnawed
    floor_skirt(L, "#1e1828")
    cage(L, 64, G - 30, 22, 26, "#3c3644", r, burst=True)
    L.poly([(204, G - 4), (212, G - 26), (232, G - 22), (236, G - 4)], "#2a2432")      # one on its side
    for bx in range(212, 232, 4):
        L.rect(bx, G - 24 + (bx - 212) // 5, bx + 1, G - 6, "#4a4458")
    for x in (120, 160, 262):
        bones(L, x, G - 6, r)
    for x, h in ((12, 14), (148, 10), (310, 16)):
        crystal(L, x, G - 6, h, "#6a3aa0", "#b070f0")
    return L.finish(top_dark=30, thr=0.09)


# ------------------------------------------------------------------ 1-2 the lake of tears

def a_tears():
    L = Back()
    rock_wall(L, "#1c2a34", 21)
    stalactites(L, "#14202a", "#2e4450", 22, big=30)
    r = random.Random(23)
    pool_top = G - 10                                                          # the pool lies on the floor: no gap under it
    for i, x in enumerate(range(24, W, 54)):
        y = 44 + (i % 2) * 22 + r.randint(-4, 4)
        face, lid = "#6a7878", "#4c5a5c"
        L.ell(x - 10, y - 14, x + 10, y + 14, mix("#1c2a34", "#000000", 0.2))      # the hollow it is set in
        L.ell(x - 8, y - 12, x + 8, y + 12, face)
        L.rect(x - 6, y - 4, x - 3, y - 2, "#0e1418"); L.rect(x + 3, y - 4, x + 6, y - 2, "#0e1418")
        L.line([(x - 7, y - 6), (x - 3, y - 7)], lid); L.line([(x + 3, y - 7), (x + 7, y - 6)], lid)
        L.ell(x - 3, y + 4, x + 3, y + 10, "#0e1418")                             # the open mouth
        for sx in (x - 5, x + 4):                                                 # tears: a few drops, never a line
            for yy in (y + 1, y + 5, y + 10):
                L.rect(sx, yy, sx, yy + 1, "#7adcd0")
            for _ in range(2):
                yy = r.randint(y + 20, pool_top - 8)
                L.rect(sx, yy, sx, yy + 1, "#5ab8b0")
            L.rect(sx - 1, pool_top + 2, sx + 1, pool_top + 2, "#6ae0d4")             # where it falls in
    floor_skirt(L, "#14202a", pool_top + 8)
    L.rect(-4, pool_top + 1, W + 4, pool_top + 9, "#1d4a4e")                       # the pool, along the wall
    for x in range(-4, W + 4, 2):
        L.rect(x, pool_top, x, pool_top, "#1d4a4e")
    for x in range(6, W, 17):                                                     # short ripples and rings
        y = pool_top + 3 + (x * 7) % 5
        L.rect(x, y, x + r.randint(2, 5), y, "#4aa8a0")
    for x, h in ((8, 20), (14, 12), (150, 14), (300, 22), (308, 12)):
        crystal(L, x, pool_top + 2, h, "#2a8a86", "#6ae0d4")
    L.glow(160, pool_top + 4, 170, "#6ae0d4", 18, ry=10)
    return L.finish(top_dark=26, thr=0.09)


# ------------------------------------------------------------------ 1-3 the stone organ

def a_organ():
    L = Back()
    rock_wall(L, "#18202e", 31)
    r = random.Random(33)
    pipe, rim = "#2a3448", "#4c5e7c"
    x = 4
    while x < W:
        w = r.randint(7, 12)
        h = int(46 + 58 * abs(math.sin(x * 0.045)) + r.randint(-6, 6))
        L.rect(x, -2, x + w, h, pipe)
        L.rect(x, -2, x + 1, h, rim)
        L.poly([(x, h), (x + w, h), (x + w // 2 + 1, h + r.randint(6, 10))], pipe)
        for yy in range(r.randint(20, 40), h - 10, r.randint(28, 40)):              # growth rings on the pipe
            L.rect(x, yy, x + w, yy + 1, mix(pipe, "#000000", 0.25))
        x += w + r.randint(2, 6)
    floor_skirt(L, "#141a26")
    x = 2
    while x < W:                                                                  # stalagmites answering them
        h, w = r.randint(10, 34), r.randint(4, 7)
        L.poly([(x - w, G - 4), (x - 1, G - 4 - h), (x + 1, G - 4 - h), (x + w, G - 4)], "#222c3e")
        L.line([(x - w + 1, G - 5), (x - 1, G - 3 - h)], rim)
        x += r.randint(14, 30)
    for cx, cy in ((90, 92), (250, 70)):                                           # rings of sound, dotted
        for k in range(1, 5):
            rr = k * 11
            for t in range(0, 360, 4):
                if (t // 4 + k) % 3 == 0:
                    continue
                a = math.radians(t)
                y = cy + math.sin(a) * rr * 0.5
                if a > math.pi and y < cy:
                    L.frect(cx + math.cos(a) * rr, y, cx + math.cos(a) * rr, y, "#8ab8f0", 90 - k * 16)
    return L.finish(top_dark=20, thr=0.09)


# ------------------------------------------------------------------ 1-4 the winch hall

def courses(L, c, top, bottom, bw=16, bh=8, seed=1):
    """Coursed masonry: one shaded fill, the mortar laid over it afterwards as a darkening (no per-brick outlines)."""
    r = random.Random(seed)
    L.rect(-4, top, W + 4, bottom, c)
    L.walls = getattr(L, "walls", []) + [c]
    seam, lit = (200, 200, 200), (255, 255, 255)
    for y in range(top + bh, bottom, bh):
        off = (y // bh) % 2 * (bw // 2)
        for x in range(-bw + off, W + bw, bw):
            L.prect(x, y - bh + 1, x, y - 1, seam)
            L.prect(x + 1, y, x + bw - 2, y, seam)       # broken at every joint: no line runs the whole width
            if r.random() < 0.3:
                L.prect(x + 2, y - bh + 2, x + 2 + r.randint(1, bw - 5), y - bh + 2, (225, 225, 225))   # wear


def a_winch():
    L = Back()
    courses(L, "#3a3034", 0, H, seed=41)
    r = random.Random(43)
    for x in (30, 110, 190, 270):                                                 # cell gates, each on its chain
        L.rect(x - 16, 98, x + 16, G, "#1e1a1e")
        L.ell(x - 16, 84, x + 16, 112, "#1e1a1e")
        L.rect(x - 18, 96, x - 16, G, "#4a3e40"); L.rect(x + 16, 96, x + 18, G, "#4a3e40")
        lift = r.choice((0, 0, 6))
        for bx in range(x - 13, x + 14, 5):
            L.rect(bx, 98 - lift, bx + 1, G - 2 - lift, "#5a565e")
        L.rect(x - 14, 108 - lift, x + 14, 109 - lift, "#4a464e")
        L.rect(x - 14, 128 - lift, x + 14, 129 - lift, "#4a464e")
        if r.random() < 0.6:                                                     # someone inside
            L.rect(x - 4, 118, x - 2, 119, "#c8b088"); L.rect(x + 2, 118, x + 4, 119, "#c8b088")
        chain(L, x, 0, 86, "#5a5056")
        L.rect(x - 3, 84, x + 3, 87, "#5a5056")
    for x in (70, 150, 310):                                                      # torches on wall brackets (230: the winch)
        L.rect(x - 1, 92, x + 1, 102, "#4a3a30"); L.rect(x - 3, 102, x + 3, 104, "#3a3034")
        L.poly([(x - 3, 92), (x, 82), (x + 3, 92)], "#ff9a3c"); L.poly([(x - 1, 92), (x, 86), (x + 1, 92)], "#ffe08a")
        L.glow(x, 88, 22, "#ff9a3c", 36)
    floor_skirt(L, "#2a2226")
    return L.finish(top_dark=34)


# ------------------------------------------------------------------ 1-5 the mockery of the court

def a_court():
    L = Back()
    L.rect(-4, 0, W + 4, H, "#1e1428")
    for y in range(20, G, 26):                                                    # flesh-dark wall panels
        for x in range(0, W, 40):
            L.rect(x + 3, y + 3, x + 36, y + 22, "#24182e")
    r = random.Random(53)
    bone, bone_d = "#b8ac90", "#8a7e68"
    for i, x in enumerate((10, 90, 170, 250)):                                    # spine columns
        L.rect(x - 2, 6, x + 18, 12, bone_d)
        for y in range(12, G, 8):
            L.rect(x + 1, y, x + 15, y + 5, bone)
            L.rect(x - 2, y + 1, x + 18, y + 3, bone_d)
            L.rect(x + 6, y + 5, x + 10, y + 7, bone_d)
        L.rect(x - 4, G - 8, x + 20, G, bone_d)
    for x in (50, 210):                                                          # stolen royal banners, torn and defaced
        L.rect(x - 2, 22, x + 22, 24, "#6a5a3a")
        pts = [(x, 24), (x + 20, 24), (x + 20, 70), (x + 16, 64), (x + 13, 78), (x + 9, 66), (x + 4, 74), (x, 66)]
        L.poly(pts, "#3e5478")
        L.ell(x + 4, 36, x + 16, 44, "#c8c0a8"); L.ell(x + 8, 37, x + 12, 43, "#3a6aa8")
        L.line([(x + 3, 33), (x + 17, 47)], "#8a1e26", 2); L.line([(x + 17, 33), (x + 3, 47)], "#8a1e26", 2)
    for x in (130, 290):                                                         # an oculus of one stolen eye
        L.ell(x - 13, 34, x + 13, 60, bone_d)
        L.ell(x - 10, 37, x + 10, 57, "#140c18")
        L.ell(x - 8, 42, x + 8, 52, "#d8d0bc")
        L.ell(x - 4, 43, x + 4, 51, "#a8202a")
        L.ell(x - 2, 45, x + 2, 49, "#100810")
        L.glow(x, 47, 20, "#c03040", 30)
    for x in (130, 290):                                                         # skull candles under them
        L.ell(x - 4, G - 16, x + 4, G - 9, bone); L.rect(x - 1, G - 22, x + 1, G - 16, "#d8d0b8")
        L.rect(x, G - 25, x, G - 23, "#ffd27a"); L.glow(x, G - 23, 10, "#ffb04a", 40)
    floor_skirt(L, "#170f1f")
    return L.finish(top_dark=26)


# ------------------------------------------------------------------ 2-1 the sacred oak's clearing

def limb(L, x, y, ang, ln, w, depth, r, col):
    x1, y1 = x + math.cos(ang) * ln, y + math.sin(ang) * ln
    L.line([(round(x), round(y)), (round(x1), round(y1))], col, max(1, w))
    if depth <= 0 or ln < 3:
        return
    for k in range(2 if r.random() < 0.75 else 3):
        if r.random() < 0.12:
            continue
        limb(L, x1, y1, ang + r.uniform(-0.6, 0.6) + (k - 0.5) * 0.35, ln * r.uniform(0.55, 0.8), w - 1, depth - 1, r, col)


def tree(L, x, base, h, w, r, col, rim):
    """Flared roots, a tapering trunk, a crown of forking limbs (ashen_rooms.tree)."""
    fork = base - int(h * r.uniform(0.45, 0.6))
    L.poly([(x - w - 2, base + 2), (x - w, base - 4), (x - max(1, w // 2), fork), (x + max(1, w // 2), fork),
            (x + w, base - 4), (x + w + 2, base + 2)], col)
    L.line([(x - w, base - 2), (x - max(1, w // 2), fork + 2)], rim)
    for _ in range(r.randint(3, 4)):
        limb(L, x, fork, -math.pi / 2 + r.uniform(-0.9, 0.9), (fork - (base - h)) * r.uniform(0.5, 0.75), max(1, w // 2 + 1), 3, r, col)


def a_oak():
    L = Back()
    r = random.Random(61)
    for i in range(34):                                                          # the burnt wood: a wall of small crowns
        x = i * 10 + r.randint(-4, 4)
        tree(L, x, 118, r.randint(40, 70), r.randint(1, 2), r, "#1e1618", "#2e2224")
    L.rect(-4, 112, W + 4, H, "#2a2224")                                         # the clearing's ash field rising behind
    for x in range(-4, W, 6):
        L.rect(x, 110 + (x * 13) % 4, x + 4, 113, "#2a2224")
    for i in range(9):                                                           # nearer trees, bigger, fewer
        x = 18 + i * 36 + r.randint(-6, 6)
        tree(L, x, 132, r.randint(70, 100), r.randint(3, 4), r, "#161012", "#3a2a2a")
    for x, w, h in ((44, 9, 26), (150, 12, 20), (238, 8, 30)):                    # standing stones, leaning a little
        L.poly([(x - w, G - 4), (x - w + 2, G - 4 - h), (x + 2, G - 6 - h), (x + w, G - 2 - h), (x + w, G - 4)], "#5a5450")
        L.line([(x - w + 2, G - 5), (x - w + 2, G - 3 - h)], "#7a726c")
    floor_skirt(L, "#241c1e", G - 4)
    for x in range(0, W, 7):                                                     # ash drifts with embers in them
        L.rect(x, G - 6 + (x * 5) % 3, x + 4, G - 4, "#6a625c")
    for x in (96, 196, 300):
        L.ell(x - 7, G - 8, x + 7, G - 3, "#2a1e1a")
        for k in range(5):
            L.dot(x - 5 + k * 2 + (k % 2), G - 6 - (k % 2), "#ff8a3a")
        L.glow(x, G - 6, 14, "#ff7a2a", 40, ry=6)
    return L.finish(top_dark=0)


# ------------------------------------------------------------------ 2-2 on the wall

def a_rampart():
    L = Back()
    r = random.Random(71)
    hs = []
    for x in range(-4, W + 5):                                                   # the burnt border far below: hills
        u = 2 * math.pi * x / W
        hs.append(int(92 + 6 * math.sin(2 * u + 1) + 4 * math.sin(5 * u + 2) + 2 * math.sin(11 * u)))
    for i, x in enumerate(range(-4, W + 5)):
        L.rect(x, hs[i], x, 118, "#3a3242")
    for x in range(0, W, 46):                                                    # far forts on the hill tops
        y = hs[x + 4]
        L.rect(x + 6, y - 14, x + 14, y, "#2e2838")
        L.poly([(x + 6, y - 14), (x + 8, y - 17), (x + 10, y - 13), (x + 14, y - 16), (x + 14, y - 14)], "#2e2838")
        L.rect(x + 14, y - 5, x + 26, y, "#2e2838")
    for x in range(2, W, 9):                                                     # dead wood on the slopes
        y = hs[x + 4] + 6
        tree(L, x, y + 4, r.randint(8, 16), 1, r, "#28202c", "#3a3040")
    L.rect(-4, 112, W + 4, 124, "#2a2430")                                       # the plain below the wall
    # the parapet behind the wall-walk
    stone, top = "#5a5664", "#6e6a78"
    L.rect(-4, 126, W + 4, H, stone)
    for x in range(-2, W + 2, 16):
        L.rect(x, 112, x + 9, 126, stone)                                        # merlons
        L.rect(x, 112, x + 9, 113, top)
        L.rect(x + 1, 118, x + 2, 122, "#2e2a36")                                # an arrow slit in every other
    courses(L, stone, 126, H, bw=14, bh=7, seed=72)
    L.rect(-4, 126, W + 4, 127, top)
    for x in (80, 240):                                                          # a crow on the parapet
        L.rect(x, 108, x + 4, 111, "#14101a"); L.rect(x + 4, 109, x + 6, 110, "#14101a")
    return L.finish(top_dark=0)


# ------------------------------------------------------------------ 3-1 the Kingsguard yard

def a_yard():
    L = Back()
    courses(L, "#8a8478", 30, H, bw=20, bh=10, seed=81)
    L.rect(-4, 20, W + 4, 30, "#a09a8c")                                         # the barracks eaves
    for x in range(-4, W, 8):
        L.rect(x, 14, x + 6, 20, "#6a5a50")                                      # roof tiles above
    r = random.Random(83)
    for x in (40, 200):                                                         # tall barred windows
        L.rect(x - 8, 40, x + 8, 76, "#3a3a44"); L.ell(x - 8, 34, x + 8, 46, "#3a3a44")
        for bx in range(x - 6, x + 7, 4):
            L.rect(bx, 38, bx + 1, 76, "#6a6a74")
        L.rect(x - 10, 76, x + 10, 79, "#a09a8c")
    for x in (100, 140, 260, 300):                                               # Kingsguard shields on pegs
        L.rect(x - 1, 44, x + 1, 47, "#4a3a30")
        L.poly([(x - 9, 47), (x + 9, 47), (x + 9, 60), (x, 70), (x - 9, 60)], "#3a62a8")
        L.line([(x - 9, 47), (x + 9, 47)], "#d8b860")
        L.ell(x - 5, 54, x + 5, 60, "#e8e0cc"); L.ell(x - 2, 55, x + 2, 59, "#2a4a88")
    for x in (120, 280):                                                         # Kingsguard banners
        L.rect(x - 11, 84, x + 11, 86, "#8a6a3a")
        L.poly([(x - 9, 86), (x + 9, 86), (x + 9, 122), (x, 116), (x - 9, 122)], "#3a62a8")
        L.ell(x - 4, 96, x + 4, 101, "#e8e0cc"); L.ell(x - 1, 97, x + 1, 100, "#2a4a88")
    for x in (34, 150):                                                          # spear racks (230 is the training rack's)
        L.rect(x - 14, 116, x + 14, 119, "#6a4a32"); L.rect(x - 14, G - 6, x + 14, G - 4, "#6a4a32")
        L.rect(x - 14, 116, x - 12, G - 4, "#5a3e2a"); L.rect(x + 12, 116, x + 14, G - 4, "#5a3e2a")
        for k in range(6):
            sx = x - 10 + k * 4
            L.rect(sx, 98, sx + 1, G - 6, "#7a5a3a")
            L.poly([(sx - 1, 98), (sx, 92), (sx + 2, 98)], "#b8b8c0")
    floor_skirt(L, "#6a6458")
    return L.finish(top_dark=0)


# ------------------------------------------------------------------ 3-2 the nave before the apse

def a_nave():
    L = Back()
    courses(L, "#9a9284", 0, H, bw=24, bh=12, seed=91)
    glass = ("#3a62a8", "#d8b860", "#a03a4a", "#4a8a6a")
    for i, x in enumerate((40, 120, 200, 280)):                                  # lancet windows
        L.rect(x - 9, 30, x + 9, 96, "#4a4440")
        L.ell(x - 9, 20, x + 9, 40, "#4a4440")
        L.rect(x - 7, 30, x + 7, 94, glass[i % 4]); L.ell(x - 7, 22, x + 7, 38, glass[(i + 1) % 4])
        for y in range(36, 94, 10):
            L.rect(x - 7, y, x + 7, y, "#2a2420")
        L.rect(x, 26, x, 94, "#2a2420")
        L.ell(x - 4, 50, x + 4, 56, "#e8e0cc"); L.ell(x - 2, 51, x + 2, 55, "#2a4a88")   # the Eye in every window
        L.beam(x - 7, x + 7, x + 6, x + 30, 40, G, "#fff4d0", 70)                # its beam onto the floor
        L.ell(x + 4, G - 4, x + 34, G + 2, "#c8bc9c")                           # the lit patch where it lands
    for x in (0, 80, 160, 240):                                                  # piers between the windows
        L.rect(x - 6, 0, x + 6, G, "#aaa294")
        L.rect(x - 6, 0, x - 5, G, "#c8c0b0")
        L.rect(x - 8, 100, x + 8, 104, "#b8b0a0")
    floor_skirt(L, "#7a7264")
    return L.finish(top_dark=18)


# ------------------------------------------------------------------ 3-3 the throne room at sunset

def a_sunset():
    L = Back()
    L.rect(-4, 0, W + 4, H, "#3a2a36")
    for y in range(8, G, 30):
        for x in range(0, W, 32):
            L.rect(x + 2, y, x + 29, y + 26, "#42303c")                          # panelled wall
    for x in (60, 220):                                                          # tall sunset windows
        L.rect(x - 20, 30, x + 20, 128, "#5a3a30")
        L.ell(x - 20, 10, x + 20, 50, "#5a3a30")
        L.rect(x - 17, 30, x + 17, 126, "#e88a4a"); L.ell(x - 17, 13, x + 17, 47, "#f0a85a")
        L.rect(x - 17, 90, x + 17, 126, "#d8743a")
        L.rect(x - 1, 14, x + 1, 126, "#3a2420")
        for y in (52, 78, 104):
            L.rect(x - 17, y, x + 17, y + 1, "#3a2420")
        L.rect(x - 22, 126, x + 22, 130, "#6a4a40")
        L.beam(x - 17, x + 17, x + 30, x + 80, 40, G, "#ffc080", 64)            # slanting light across the hall
        for cx in (x - 30, x + 26):                                              # curtains tied back
            L.poly([(cx, 8), (cx + 8, 8), (cx + 6, 70), (cx + 9, 132), (cx - 1, 132), (cx + 2, 70)], "#7a1e2a")
            L.rect(cx, 66, cx + 8, 69, "#d8b860")
    for x in (140, 300):                                                         # columns between the windows
        L.rect(x - 7, 0, x + 7, G, "#c8c0ac"); L.rect(x - 7, 0, x - 6, G, "#e0d8c4")
        L.rect(x - 9, 4, x + 9, 9, "#d8b860"); L.rect(x - 9, G - 8, x + 9, G, "#d8b860")
    floor_skirt(L, "#2e2028")
    return L.finish(top_dark=0)


# ------------------------------------------------------------------ props (big, one of a kind)

class Prop(Back):
    def __init__(s, w, h):
        super().__init__(w, h, wrap=False)

    def done(s, name):
        out = lighting.shade_flat(s.img)
        a = np.array(out)
        op = a[..., 3] > 0
        edge = np.zeros_like(op)
        pad = np.pad(op, 1)                                                     # no wrap round the edges
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            edge |= pad[1 + dy:1 + dy + op.shape[0], 1 + dx:1 + dx + op.shape[1]]
        edge &= ~op
        a[edge] = OUTLINE
        out = Image.fromarray(a)
        out.alpha_composite(s.fx)
        out.save(os.path.join(PROPS, name + ".png"))
        return out


def p_cell_winch():
    """1-4: the winch that lifts every cell gate, on a stone frame, the key ring on its hook."""
    P = Prop(90, 120)
    wood, wood_d, iron = "#6a4a32", "#4a3222", "#5a565e"
    P.rect(8, 40, 16, 119, "#4a4246"); P.rect(74, 40, 82, 119, "#4a4246")       # stone posts
    P.rect(4, 112, 86, 119, "#3a3438")
    P.rect(8, 36, 82, 42, "#4a4246")
    cx, cy, R = 45, 74, 30
    P.ell(cx - R, cy - R, cx + R, cy + R, wood)
    P.ell(cx - R + 5, cy - R + 5, cx + R - 5, cy + R - 5, (0, 0, 0, 0))
    for k in range(8):
        a = k * math.pi / 4
        P.line([(cx, cy), (cx + math.cos(a) * (R - 3), cy + math.sin(a) * (R - 3))], wood_d, 3)
        P.rect(cx + math.cos(a) * R - 2, cy + math.sin(a) * R - 2, cx + math.cos(a) * R + 2, cy + math.sin(a) * R + 2, wood_d)
    P.ell(cx - 6, cy - 6, cx + 6, cy + 6, iron)
    P.rect(14, cy - 2, 76, cy + 2, iron)                                       # the axle
    chain(P, cx, 0, cy - R + 1, iron)                                          # its chain up into the dark
    P.rect(80, 50, 86, 52, iron)                                               # the hook and the great key ring
    P.ell(76, 52, 90, 66, iron); P.ell(79, 55, 87, 63, (0, 0, 0, 0))
    for k in range(4):
        P.rect(77 + k * 3, 64, 78 + k * 3, 76 + k % 2 * 3, "#b8963a")
    return P.done("cell_winch")


def p_sacred_oak():
    """2-1: the oldest oak of the border woods, dead and charred, hung with antlers by those who still came."""
    P = Prop(150, 170)
    r = random.Random(101)
    col, rim = "#1e1618", "#3e2e2c"
    base, x = 168, 75
    P.poly([(x - 22, base), (x - 14, base - 10), (x - 8, base - 70), (x + 8, base - 70), (x + 14, base - 10), (x + 24, base)], col)
    P.line([(x - 14, base - 10), (x - 8, base - 68)], rim)
    P.ell(x - 5, base - 50, x + 5, base - 34, "#2a140e")                       # the hollow, embers inside
    for k in range(4):
        P.dot(x - 3 + k * 2, base - 40 + k % 2, "#ff8a3a")
    P.glow(x, base - 42, 10, "#ff7a2a", 60)
    for ang, ln in ((-2.5, 46), (-2.0, 52), (-1.5, 44), (-1.1, 54), (-0.6, 46)):
        limb(P, x, base - 68, ang, ln, 5, 4, r, col)
    ay = base - 82                                                              # a great stag's antlers nailed to the trunk
    P.poly([(x - 4, ay), (x + 4, ay), (x + 3, ay + 10), (x, ay + 13), (x - 3, ay + 10)], "#a89c88")   # the skull, face on
    P.rect(x - 2, ay + 4, x - 1, ay + 5, "#2a2020"); P.rect(x + 1, ay + 4, x + 2, ay + 5, "#2a2020")
    for sd in (-1, 1):
        pts = [(x + sd * 3, ay + 1), (x + sd * 10, ay - 4), (x + sd * 16, ay - 14), (x + sd * 18, ay - 26)]
        P.line(pts, "#c0b49c", 2)                                                # the beam sweeping out and up
        for tx, ty, ex, ey in ((8, -3, 9, -12), (14, -11, 21, -16), (16, -18, 13, -27), (17, -22, 24, -30)):
            P.line([(x + sd * tx, ay + ty), (x + sd * ex, ay + ey)], "#c0b49c")  # tines
    P.rect(x - 1, ay - 2, x, ay - 1, "#4a4040")                                 # the nail
    for sx, w, h in ((30, 8, 16), (122, 10, 12)):                               # stones round its roots
        P.poly([(sx - w, base), (sx - w + 2, base - h), (sx + w - 1, base - h - 2), (sx + w, base)], "#5a5450")
    return P.done("sacred_oak")


def p_wall_tower():
    """2-2: the stair tower at the wall's corner; the garrison comes up out of its door."""
    P = Prop(70, 170)
    stone = "#5a5664"
    P.rect(6, 30, 64, 169, stone)
    for y in range(36, 169, 8):
        off = (y // 8) % 2 * 6
        for x in range(6 + off, 64, 12):
            P.rect(x, y, x, y + 6, "#46424e")
    for x in range(4, 66, 12):
        P.rect(x, 20, x + 7, 30, stone)
    P.rect(4, 28, 66, 32, "#6e6a78")
    P.rect(24, 128, 46, 169, "#141018"); P.ell(24, 118, 46, 138, "#141018")      # the door, open, dark
    for ex in (31, 38):
        P.rect(ex, 140, ex + 1, 141, "#9fe0e8")                                 # the garrison's eyes in it
    P.glow(35, 140, 12, "#9fe0e8", 30)
    P.rect(32, 60, 36, 72, "#141018")                                           # a slit window
    P.rect(34, 0, 35, 20, "#5a4a3a")                                            # the banner of the march
    P.poly([(36, 2), (54, 2), (54, 26), (45, 22), (36, 26)], "#6e2e34")
    P.ell(41, 8, 49, 13, "#c8c0a8"); P.ell(43, 9, 47, 12, "#46586e")
    P.rect(6, 82, 14, 86, "#3a3438"); P.poly([(6, 82), (10, 74), (14, 82)], "#ff9a3c")   # a signal brazier on a bracket
    P.glow(10, 78, 14, "#ff9a3c", 40)
    return P.done("wall_tower")


def p_training_rack():
    """3-1: the Kingsguard's sword rack and a straw dummy hacked to pieces."""
    P = Prop(80, 70)
    P.rect(4, 30, 46, 34, "#6a4a32"); P.rect(4, 62, 46, 66, "#6a4a32")
    P.rect(4, 30, 7, 69, "#5a3e2a"); P.rect(43, 30, 46, 69, "#5a3e2a")
    for k in range(6):
        sx = 10 + k * 6
        P.rect(sx, 8, sx + 1, 62, "#c8c8d0")
        P.rect(sx - 2, 26, sx + 3, 28, "#d8b860")
        P.rect(sx, 28, sx + 1, 34, "#4a3a30")
    P.rect(62, 20, 64, 69, "#6a4a32")                                           # the dummy on its post
    P.rect(54, 30, 72, 33, "#6a4a32")
    P.ell(55, 12, 71, 26, "#b8a060")
    P.ell(54, 24, 72, 54, "#b8a060")
    for k in range(5):
        P.line([(57 + k * 3, 30 + k * 4), (60 + k * 3, 34 + k * 4)], "#7a6a3a")
    return P.done("training_rack")


def p_altar_screen():
    """3-2: the altar and the carved screen behind it, its round window of the Eye lit from behind."""
    P = Prop(100, 160)
    stone, trim = "#b8b0a0", "#d8b860"
    P.rect(10, 40, 90, 159, stone)
    P.poly([(10, 40), (50, 2), (90, 40)], stone)
    P.rect(8, 38, 92, 42, trim)
    cx, cy = 50, 66
    P.ell(cx - 28, cy - 28, cx + 28, cy + 28, "#6a6050")
    glass = ("#3a62a8", "#d8b860", "#a03a4a", "#4a8a6a")
    for k in range(12):
        a0, a1 = k * math.pi / 6, (k + 1) * math.pi / 6
        P.poly([(cx, cy), (cx + math.cos(a0) * 24, cy + math.sin(a0) * 24), (cx + math.cos(a1) * 24, cy + math.sin(a1) * 24)], glass[k % 4])
    for k in range(12):
        a = k * math.pi / 6
        P.line([(cx, cy), (cx + math.cos(a) * 24, cy + math.sin(a) * 24)], "#2a2420")
    P.ell(cx - 10, cy - 6, cx + 10, cy + 6, "#e8e0cc"); P.ell(cx - 5, cy - 5, cx + 5, cy + 5, "#2a4a88"); P.ell(cx - 2, cy - 2, cx + 2, cy + 2, "#101018")
    P.glow(cx, cy, 34, "#fff0c0", 30)
    for x in (16, 76):                                                         # saints in niches, eyes painted over
        P.rect(x, 100, x + 8, 128, "#8a8274"); P.ell(x + 1, 98, x + 7, 104, "#c8c0b0")
        P.rect(x + 2, 100, x + 6, 101, "#2a4a88")
    P.rect(24, 124, 76, 159, "#c8c0b0"); P.rect(20, 120, 80, 125, trim)          # the altar
    P.rect(30, 132, 70, 150, "#3a62a8"); P.ell(45, 136, 55, 144, "#d8b860")
    for x in (30, 70):
        P.rect(x - 1, 108, x + 1, 120, "#d8b860"); P.rect(x, 104, x, 107, "#ffe08a")
        P.glow(x, 106, 8, "#ffd070", 50)
    return P.done("altar_screen")


def p_cage_heap():
    """1-1: where the Gnawer feeds: cages fallen from the dark, crushed together, bones spilling out."""
    P = Prop(90, 60)
    r = random.Random(111)
    P.poly([(2, 59), (20, 34), (44, 26), (70, 32), (88, 59)], "#2a2432")
    for x, y, w, h in ((14, 30, 22, 26), (40, 18, 20, 28), (60, 30, 22, 24)):
        cage(P, x + w // 2, y, w, h, "#3c3644", r, burst=(x == 40))
    for k in range(10):
        bx, by = r.randint(6, 82), r.randint(46, 56)
        P.rect(bx, by, bx + r.randint(4, 8), by + 1, "#b8ad94")
    P.ell(30, 48, 37, 55, "#b8ad94"); P.rect(32, 50, 33, 51, "#1a1418"); P.rect(35, 50, 36, 51, "#1a1418")
    return P.done("cage_heap")


# ------------------------------------------------------------------ export

ARENAS = {
    # arena folder: (painter, floor source for a new folder, zone sky for the preview, boss, throne prop)
    "1-1_CageGraveyard": (a_cages, "1-1_PitOfExiles", "1-1_PitOfExiles", "grave_gnawer", "cage_heap"),
    "1-2_TearLake": (a_tears, "1-2_WeepingHollows", "1-2_WeepingHollows", "mother_of_murmurs", None),
    "1-3_EchoLedge": (a_organ, None, "1-3_ChasmOfEchoes", "echo_wyrm", None),
    "1-4_WardensHall": (a_winch, None, "1-4_JailersDescent", "the_jailer", "cell_winch"),
    "1-5_BossArena": (a_court, None, "1-5_HallOfEyes", "eyeless_sovereign", "bone_throne"),
    "2-1_BurningGrove": (a_oak, None, "2-1_AshenWilds", "ashen_stag", "sacred_oak"),
    "2-2_FortCourtyard": (a_rampart, None, "2-2_ShatteredMarch", "iron_marshal", "wall_tower"),
    "3-1_GuardYard": (a_yard, "3-1_GildedGate", "3-1_GildedGate", "ser_halvard", "training_rack"),
    "3-2_Apse": (a_nave, "3-2_CathedralOfTheEye", "3-2_CathedralOfTheEye", "high_seer", "altar_screen"),
    "3-3_ThroneRoom": (a_sunset, None, "3-3_RoyalHalls", "king_aurelian", "golden_throne"),
}
PROP_PAINTERS = [p_cell_winch, p_sacred_oak, p_wall_tower, p_training_rack, p_altar_screen, p_cage_heap]


def copy_floor(src, out):
    """A new arena folder gets its zone's floor set: everything but the zone's own backdrop layers and the platform
    work's mass_* art."""
    for f in os.listdir(os.path.join(BG, src)):
        if f.endswith(".png") and not f.startswith(("1_", "2_", "4_", "mass_")):
            shutil.copyfile(os.path.join(BG, src, f), os.path.join(out, f))


def preview(name, back, sky_zone, boss, throne):
    """Two copies of the arena as the game lays them (1.2x, 1.3x darker), the throne near the end, hero and boss."""
    sky = Image.open(os.path.join(BG, sky_zone, "0_sky.png")).convert("RGBA").resize((W, H))
    far = os.path.join(BG, sky_zone, "1_far.png")
    shot = Image.new("RGBA", (W * 2, H))
    for i in range(2):
        shot.alpha_composite(sky, (i * W, 0))
    if os.path.exists(far):
        f = Image.open(far).convert("RGBA")
        shot.alpha_composite(f.crop((0, 0, W * 2, H)))
    for i in range(2):
        shot.alpha_composite(back, (i * W, 0))
    if throne:
        t = Image.open(os.path.join(PROPS, throne + ".png")).convert("RGBA")
        shot.alpha_composite(t, (2 * W - 96 - t.width // 2, G + 2 - t.height))
    a = np.array(shot).astype(float)
    a[..., :3] /= 1.3
    shot = Image.fromarray(a.astype(np.uint8))
    tile = Image.open(os.path.join(BG, name, "ground_tile.png")).convert("RGBA")
    for x in range(0, W * 2, tile.width):
        shot.alpha_composite(tile, (x, G))
    hero = Image.open(os.path.join(ART, "Hero", "knight_angry_idle0.png")).convert("RGBA")
    hb = hero.getbbox()
    shot.alpha_composite(hero, (180 - (hb[0] + hb[2]) // 2, G + 3 - hb[3]))
    b = Image.open(os.path.join(ART, "Mobs", boss + ".png")).convert("RGBA").transpose(Image.FLIP_LEFT_RIGHT)
    bb = b.getbbox()
    shot.alpha_composite(b, (380 - (bb[0] + bb[2]) // 2, G + 3 - bb[3]))
    return shot


def main():
    only = sys.argv[1:]
    for fn in PROP_PAINTERS:
        fn()
    shots = []
    for name, (painter, floor_src, sky_zone, boss, throne) in ARENAS.items():
        if only and not any(name.startswith(o) for o in only):
            continue
        out = os.path.join(BG, name)
        os.makedirs(out, exist_ok=True)
        if floor_src:
            copy_floor(floor_src, out)
        back = painter()
        back.save(os.path.join(out, "1_back.png"))
        shots.append(preview(name, back, sky_zone, boss, throne))
        print(name)
    sheet = Image.new("RGB", (W * 2 * 2, (H + 6) * len(shots) * 2))
    for i, s in enumerate(shots):
        sheet.paste(s.resize((W * 4, H * 2), Image.NEAREST).convert("RGB"), (0, i * (H + 6) * 2))
    sheet.save(os.path.join(ROOT, "Art", "Previews", "arenas.png"))


if __name__ == "__main__":
    main()
