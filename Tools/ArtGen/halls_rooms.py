"""
Etheraion (3-3), the ten rooms: each location of the zone has its own walls, light and floor.
Layers are 960 px wide (three screens) and nothing stands at an even step, so no pattern shows.

Reads  Assets/Resources/Art/Backgrounds/3-3_RoyalHalls/*.png (the zone's floor, ledges, rubble; kingdom.py)
Writes Assets/Resources/Art/Backgrounds/3-3_RoyalHalls/room<1..10>/  0_sky 1_far 2_mid + recoloured floor art,
and Art/Previews/halls_rooms.png.
Run:  python Tools/ArtGen/halls_rooms.py
"""
import colorsys
import glob
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw
import lighting
from pixel import hexc
from world import W, H, BLACK, bands, BAYER4

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "3-3_RoyalHalls")
LW = W * 3
CLEAR = (0, 0, 0, 0)


# Rooms are drawn in roomy coordinates (960 wide, floor at 150) and laid down at a person's size from the floor up:
# a door is twice the hero, a portrait smaller than him. Above the cornice the hall goes up into the dark.
SCALES = {1: 0.55, 2: 0.5, 3: 0.46, 4: 0.62, 5: 0.5, 6: 0.56, 7: 0.58, 8: 0.55, 9: 0.68, 10: 0.68}
K = 1.0
FLOOR = 150
EX = 110      # drawn above the 180 px screen, for when the hero climbs and the camera with him
VAR = 0       # which stretch of the room is being drawn: the layers are 3400 px or more, several stretches long


def spots(items, jit=16):
    """The places of a room's features: in later stretches moved, some left out. Near the seams all stretches agree."""
    if VAR == 0:
        return list(items)
    out = []
    for i, it in enumerate(items):
        x = it[0] if isinstance(it, tuple) else it
        r = random.Random(VAR * 1000 + x)
        if 100 < x < 860:
            if r.random() < 0.25:
                continue
            x += r.randint(-jit, jit)
        out.append((x,) + it[1:] if isinstance(it, tuple) else x)
    return out


def X(x):
    return round(x * K)


def Y(y):
    return EX + (FLOOR - round((FLOOR - y) * K) if y < FLOOR else y)


class Layer:
    """A wide layer; whatever crosses the seam is drawn on the other side too."""
    def __init__(s):
        s.img = Image.new("RGBA", (X(LW), H + EX), CLEAR)
        s.d = ImageDraw.Draw(s.img)

    def _wrap(s, fn, pts):
        for dx in (-X(LW), 0, X(LW)):
            fn([(X(x) + dx, Y(y)) for x, y in pts])

    def r(s, x0, y0, x1, y1, c):
        s._wrap(lambda p: s.d.rectangle([p[0], p[1]], fill=hexc(c) if isinstance(c, str) else c), [(x0, y0), (x1, y1)])

    def e(s, x0, y0, x1, y1, c):
        s._wrap(lambda p: s.d.ellipse([p[0], p[1]], fill=hexc(c) if isinstance(c, str) else c), [(x0, y0), (x1, y1)])

    def p(s, pts, c):
        s._wrap(lambda q: s.d.polygon(q, fill=hexc(c) if isinstance(c, str) else c), pts)

    def l(s, pts, c, w=1):
        s._wrap(lambda q: s.d.line(q, fill=hexc(c) if isinstance(c, str) else c, width=max(1, round(w * K))), pts)

    def arch(s, x, w, top, bottom, c):
        """An arched shape centred on x."""
        h = w // 2
        s.e(x - h, top, x + h, top + w, c)
        s.r(x - h, top + h, x + h, bottom, c)


def column(L, x, w, c, cap, base="#b38f2e", top=0, broken=None):
    hi, sh = {"#d8d1c2": ("#fbf7ee", "#9c9484")}.get(c, (c, c))
    y = top if broken is None else broken
    if broken is not None:
        L.p([(x - w, y + 8), (x - w // 2, y), (x, y + 10), (x + w // 2, y + 3), (x + w, y + 12), (x + w, 150), (x - w, 150)], c)
    else:
        L.r(x - w, y, x + w, 150, c)
        L.r(x - w - 3, 20, x + w + 3, 25, cap)
    L.r(x - w - 3, 140, x + w + 3, 150, base)


def drape(L, x, w, c, side, bottom=150):
    """A curtain gathered to one side (-1 left, 1 right) of x."""
    L.p([(x, 0), (x + side * w, 0), (x + side * w * 0.7, 60), (x + side * w * 0.35, 92), (x + side * w * 0.5, bottom), (x, bottom)], c)


def picture(L, x, y, w, h, frame, fill, face=None):
    L.r(x, y, x + w, y + h, frame)
    L.r(x + 3, y + 3, x + w - 3, y + h - 3, fill)
    if face:
        cx, top, k = x + w // 2, y + h // 4, (x * 7 + y) % 4     # hair, beard, hat: no two sitters alike
        fw, fh = max(4, w // 7), w // 3
        L.p([(x + 5, y + h - 4), (cx - w // 4, y + h // 2 + 4), (cx + w // 4, y + h // 2 + 4), (x + w - 5, y + h - 4)], face)
        hair = ["#3a2a1c", "#8a8488", "#6a3a1c", "#1c1418"][k]
        L.e(cx - fw - 2, top - 3, cx + fw + 2, top + fh // 2 + (6 if k in (0, 2) else 0), hair)
        L.e(cx - fw, top, cx + fw, top + fh, "#b98a74")
        L.r(cx - fw, top - 2, cx + fw, top + fh // 5, hair)
        if k in (1, 3):
            L.p([(cx - fw, top + fh * 2 // 3), (cx + fw, top + fh * 2 // 3), (cx, top + fh + 6)], hair)
        if k == 2:
            L.p([(cx - fw - 1, top - 1), (cx - fw, top - 7), (cx, top - 3), (cx + fw, top - 7), (cx + fw + 1, top - 1)], "#b38f2e")
        ey = top + fh // 2
        L.r(cx - fw // 2 - 1, ey, cx - fw // 2, ey, "#1c1418")
        L.r(cx + fw // 2, ey, cx + fw // 2 + 1, ey, "#1c1418")
        L.r(cx - 5, y + h * 3 // 4, cx - 1, y + h * 3 // 4 + 2, "#b38f2e")


def skirting(L, c, trim):
    L.r(0, 144, LW, H, c)
    L.r(0, 144, LW, 144, trim)
    top = Y(0)                                        # the cornice the columns carry
    L.d.rectangle([0, top - 5, L.img.width, top + 1], fill=hexc(c))
    L.d.line([(0, top + 1), (L.img.width, top + 1)], fill=hexc(trim))
    L.d.line([(0, top - 5), (L.img.width, top - 5)], fill=hexc(trim))


def wall(c, low=None, trim=None, at=126):
    L = Layer()
    L.r(0, 0, LW, H, c)
    L.base = hexc(c)
    if low:
        L.r(0, at, LW, H, low)
        L.r(0, at, LW, at + 1, trim)
    return L


def tint(c, k):
    return tuple(min(255, int(v * k)) for v in c[:3]) + (255,)


def upper(n, L):
    """What is over the cornice, true pixels: each room has its own. Dimmed upwards afterwards (dim_up)."""
    w, full, base = L.img.width, Y(0) - 5, L.base
    top = min(full, 84)                # one storey; what is above it is the roof's dark
    tier = Image.new("RGBA", (w, top + 1), CLEAR)
    d = ImageDraw.Draw(tier)
    rnd = random.Random(n * 77)
    dark, mid, lit = tint(base, 0.45), tint(base, 0.75), tint(base, 1.25)

    if n != 8:        # the wall walk of the barracks is under the sky
        d.rectangle([0, 0, w, top], fill=tint(base, 0.85))
        L.d.rectangle([0, 0, w, full], fill=tint(base, 0.7))
        x = rnd.randint(0, 40)
        while x < w:                   # ribs of the roof, at no even step
            r = rnd.randint(40, 110)
            L.d.line([(x, full - top), (x + r // 3, (full - top) // 2), (x + r, 0)], fill=tint(base, 0.95), width=4)
            x += rnd.randint(70, 190)
        L.d.rectangle([0, full - top - 6, w, full - top], fill=tint(base, 1.1))

    def steps(lo, hi, start=8):
        x = start + rnd.randint(0, 20)
        while x < w - 30:
            yield x
            x += rnd.randint(lo, hi)

    def rail(x0, x1, y, c):
        d.rectangle([x0, y - 12, x1, y - 10], fill=c)
        for x in range(x0 + 2, x1 - 1, 5):
            d.rectangle([x, y - 9, x + 1, y], fill=c)

    if n == 1:        # a landing with a rail, doors behind it, here and there a window
        for x in steps(50, 120):
            if rnd.random() < 0.6:
                d.rectangle([x, top - 34, x + 18, top], fill=hexc("#3a2620"))
                d.rectangle([x + 2, top - 32, x + 16, top], fill=hexc("#4a2f22"))
            else:
                d.ellipse([x, top - 42, x + 14, top - 28], fill=CLEAR)
                d.rectangle([x, top - 35, x + 14, top - 16], fill=CLEAR)
        rail(0, w * 2 // 5, top, hexc("#8f8878"))
        rail(w * 2 // 5 + 34, w, top, hexc("#8f8878"))
    elif n == 2:      # rafters, hams and nets in the smoke
        for x in steps(34, 80):
            y = rnd.randint(12, max(14, top - 30))
            d.line([(x, 0), (x, y)], fill=dark)
            k = rnd.randrange(3)
            if k == 0:
                d.ellipse([x - 5, y, x + 5, y + 14], fill=hexc("#7a4438"))
            elif k == 1:
                for i in range(3):
                    d.ellipse([x - 3, y + i * 5, x + 3, y + i * 5 + 6], fill=hexc("#8c7a5a"))
            else:
                d.polygon([(x, y), (x - 6, y + 12), (x + 6, y + 12)], fill=hexc("#4a5a3a"))
        for x in steps(110, 170, 0):
            d.polygon([(x, top), (x + 7, top), (x + 50, 0), (x + 42, 0)], fill=hexc("#4e3626"))
        d.rectangle([0, top // 2, w, top // 2 + 5], fill=hexc("#54392a"))
    elif n == 3:      # a clerestory, panes of uneven width, some boarded
        d.rectangle([0, top - 8, w, top], fill=mid)
        for x in steps(54, 110):
            ww = rnd.choice((22, 34, 46))
            d.rectangle([x, top - 46, x + ww, top - 12], fill=CLEAR)
            for k in range(x + 11, x + ww, 11):
                d.line([(k, top - 46), (k, top - 12)], fill=base)
            d.line([(x, top - 29), (x + ww, top - 29)], fill=base)
            if rnd.random() < 0.35:
                d.polygon([(x - 2, top - 40), (x + ww + 2, top - 34), (x + ww + 2, top - 29), (x - 2, top - 35)], fill=hexc("#5a4030"))
                d.polygon([(x - 2, top - 22), (x + ww + 2, top - 26), (x + ww + 2, top - 21), (x - 2, top - 17)], fill=hexc("#5a4030"))
    elif n == 4:      # opera boxes, curtains drawn back on some
        for x in steps(58, 100):
            ww = rnd.choice((34, 44))
            d.rectangle([x, top - 36, x + ww, top], fill=hexc("#1a0a14"))
            d.polygon([(x, top - 36), (x + ww // 2, top - 36), (x, top - 8)], fill=hexc("#7a1a30"))
            if rnd.random() < 0.6:
                d.polygon([(x + ww, top - 36), (x + ww // 2, top - 36), (x + ww, top - 10)], fill=hexc("#7a1a30"))
            d.ellipse([x - 4, top - 14, x + ww + 4, top + 4], fill=hexc("#8a6a3a"))
            d.rectangle([x - 4, top - 4, x + ww + 4, top + 4], fill=base)
            d.line([(x, top - 10), (x + ww, top - 10)], fill=hexc("#eed878"))
    elif n == 5:      # the roof itself: slopes, a skylight, painted stars
        for x in steps(60, 110):
            d.polygon([(x, top), (x + 5, top), (x + 20, 0), (x + 15, 0)], fill=hexc("#6a5242"))
        for x in steps(22, 60):
            y = rnd.randint(6, max(8, top - 12))
            d.line([(x - 2, y), (x + 2, y)], fill=hexc("#c8b48a"))
            d.line([(x, y - 2), (x, y + 2)], fill=hexc("#c8b48a"))
        for x in (w // 6, w * 5 // 8):
            d.polygon([(x, top - 14), (x + 44, top - 14), (x + 54, top - 44), (x + 10, top - 44)], fill=CLEAR)
            d.line([(x + 22, top - 14), (x + 32, top - 44)], fill=hexc("#6a5242"), width=2)
    elif n == 6:      # timber trusses and house flags
        for x in steps(84, 150, 0):
            d.polygon([(x - 44, top), (x - 36, top), (x, 10), (x + 36, top), (x + 44, top), (x + 4, 2), (x - 4, 2)], fill=hexc("#6a4830"))
            d.rectangle([x - 3, 4, x + 3, top], fill=hexc("#6a4830"))
        for x in steps(70, 130):
            c = rnd.choice(["#27457e", "#6e1d33", "#3a5a44", "#b38f2e"])
            d.polygon([(x, 0), (x + 14, 0), (x + 14, 34), (x + 7, 27), (x, 34)], fill=hexc(c))
    elif n == 7:      # living rock and roots; nothing built
        for x in steps(16, 44, 0):
            y, r = rnd.randint(0, top), rnd.randint(10, 26)
            d.polygon([(x, y), (x + r, y - r // 2), (x + r * 2, y + r // 4), (x + r, y + r // 2)], fill=rnd.choice([dark, mid, mid]))
        for x in steps(60, 130):
            d.line([(x, 0), (x + 5, 14), (x - 3, 26), (x + 4, 40)], fill=hexc("#4a4034"), width=2)
    elif n == 8:      # the wall walk: merlons, crates, a lone bow slit
        x = 0
        for x in steps(22, 40, 0):
            d.rectangle([x, top - 16, x + rnd.randint(10, 18), top], fill=tint(base, 1.15))
        d.rectangle([0, top - 6, w, top], fill=tint(base, 1.15))
        for x in steps(120, 220):
            d.rectangle([x, top - 30, x + 14, top - 6], fill=hexc("#5a4030"))
            d.rectangle([x + 10, top - 22, x + 26, top - 6], fill=hexc("#6a4a30"))
        for x in steps(140, 230):
            d.rectangle([x, 6, x + 3, 34], fill=CLEAR)
    elif n == 9:      # ribs of a vault running up from where the columns stand
        for cx in steps(110, 190, 40):
            for dx in (-60, -28, 0, 28, 60):
                d.line([(cx, top), (cx + dx // 3, top - 22), (cx + dx, 0)], fill=hexc("#4a3c68"), width=3)
        for x in steps(90, 160):
            d.ellipse([x, 6, x + 16, 22], fill=hexc("#b38f2e"))
            d.ellipse([x + 4, 10, x + 12, 18], fill=base)
    else:             # cloth of mourning, let down from the dark
        for x in steps(34, 110, 0):
            ww, hh = rnd.randint(10, 26), rnd.randint(24, max(26, top))
            d.polygon([(x, 0), (x + ww, 0), (x + ww - 2, hh), (x + ww // 2, hh - 9), (x + 2, hh + 5)], fill=tint(hexc("#4a3c50"), rnd.choice((0.8, 1, 1.2))))
        for x in steps(90, 180):
            d.ellipse([x, top - 40, x + 14, top - 26], fill=CLEAR)
            d.rectangle([x, top - 33, x + 14, top - 8], fill=CLEAR)
    if n == 8:
        L.img.paste(CLEAR, (0, 0, w, full))
    L.img.paste(tier.crop((0, 0, w, top)), (0, full - top))


def crisp(img, k=1.35, thr=0.035, line=0.28, hi=1.3):
    """
    The game darkens backdrop layers a lot; without this their shapes melted into one murk behind the outlined props.
    Contrast around the layer's mean colour goes up by k, the darker side of every border gets a dark 1 px line and
    the top edge of a lighter shape a light one. Wraps sideways, as the layer tiles.
    """
    a = np.array(img.convert("RGBA")).astype(float)
    op = a[..., 3] > 0
    m = a[a[..., 3] >= 128][:, :3].mean(0)
    a[..., :3] = np.clip(m + (a[..., :3] - m) * k, 0, 255)
    L = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) / 255
    dark = np.zeros(L.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        n, no = np.roll(L, (-dy, -dx), (0, 1)), np.roll(op, (-dy, -dx), (0, 1))
        e = op & no & (n - L > thr)
        if dy:
            e[0 if dy < 0 else -1] = False   # not across the top and bottom
        dark |= e
    up, upo = np.roll(L, 1, 0), np.roll(op, 1, 0)
    light = op & upo & (L - up > thr) & ~dark
    light[0] = False
    a[dark, :3] *= line
    a[light, :3] = np.minimum(255, a[light, :3] * hi)
    return Image.fromarray(a.astype(np.uint8))


def dim_up(img, top):
    """The hall goes up into the dark, in five flat bands, ordered-dithered into each other and into the lit wall
    below (hard band edges read as steps of light)."""
    img = img.copy()
    px = img.load()
    for y in range(max(0, top)):
        v = 5 * y / max(1, top)
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a:
                k = 0.6 + 0.08 * min(5, math.floor(v + (BAYER4[y % 4][x % 4] + 0.5) / 16))
                px[x, y] = (int(r * k), int(g * k), int(b * k), a)
    return img


# every room: () -> (sky top, sky bottom), far, mid

def room1():   # vestibule: tall doors, coats of arms, one great window
    f = wall("#1c2244", "#28345e", "#b38f2e")
    for x, w, t in spots(((210, 64, 6), (650, 30, 40), (705, 30, 40))):
        f.arch(x, w, t, 122, CLEAR)
        f.r(x - w // 2 - 2, 122, x + w // 2 + 2, 126, "#b38f2e")
        f.l([(x, t), (x, 122)], "#1c2244", 3)
        f.l([(x - w // 2, 74), (x + w // 2, 74)], "#1c2244", 3)
    for x, w in spots(((60, 46), (430, 58), (880, 50))):    # double doors
        f.r(x - w // 2 - 4, 46, x + w // 2 + 4, 150, "#b38f2e")
        f.r(x - w // 2, 50, x + w // 2, 150, "#4a2f22")
        f.l([(x, 50), (x, 150)], "#2a1a14", 2)
        for dx in (-w // 4, w // 4):
            f.r(x + dx - 7, 60, x + dx + 7, 88, "#5f3f2c")
            f.r(x + dx - 7, 96, x + dx + 7, 138, "#5f3f2c")
        f.p([(x - w // 2, 46), (x, 30), (x + w // 2, 46)], "#3a3a62")
    for x, c in spots(((325, "#6e1d33"), (545, "#27457e"), (790, "#6e1d33"))):
        f.p([(x - 13, 34), (x + 13, 34), (x + 13, 58), (x, 76), (x - 13, 58)], "#b38f2e")
        f.p([(x - 10, 37), (x + 10, 37), (x + 10, 56), (x, 71), (x - 10, 56)], c)
    m = Layer()
    skirting(m, "#3c3858", "#8f8878")
    for x in spots((130, 300, 735), 50):
        column(m, x, 9, "#d8d1c2", "#eed878")
    if VAR % 2 == 0:
        column(m, 560, 9, "#d8d1c2", "#eed878", broken=96)
        m.p([(586, 150), (592, 138), (640, 142), (646, 150)], "#d8d1c2")
    return ("#3a1424", "#ff9a5a"), f, m


def room2():   # kitchens and back stairs: brick, beams, shelves
    f = wall("#3a2a28", "#2c2020", "#5a4032", 132)
    rnd = random.Random(2 + VAR * 50)
    for _ in range(80):
        x, y = rnd.randrange(0, LW, 10), rnd.randrange(8, 130, 6)
        f.r(x, y, x + 8, y + 4, rnd.choice(["#443230", "#33241f", "#4c3832"]))
    for x, r in spots(((150, 11), (520, 14), (830, 10))):
        f.e(x - r - 3, 40 - r - 3, x + r + 3, 40 + r + 3, "#5a4c48")
        f.e(x - r, 40 - r, x + r, 40 + r, CLEAR)
        f.l([(x - r, 40), (x + r, 40)], "#5a4c48", 2)
    for x, w, y in spots(((50, 66, 70), (235, 84, 58), (610, 70, 66), (690, 40, 92), (890, 56, 74))):   # shelves
        f.r(x, y, x + w, y + 3, "#7a5432")
        px = x + 4
        while px < x + w - 9:
            k, h = rnd.randrange(4), rnd.randint(6, 15)
            c = rnd.choice(["#8a5a38", "#5c6a4a", "#8c8070", "#6a3030", "#4a5a70"])
            (f.r if k else f.e)(px, y - h, px + rnd.randint(5, 8), y - 1, c)
            px += rnd.randint(9, 17)
    if VAR == 0:
        f.p([(350, 150), (350, 132), (366, 132), (366, 114), (382, 114), (382, 96), (398, 96), (398, 78), (414, 78), (414, 60), (430, 60), (430, 150)], "#50423e")
        f.r(430, 20, 470, 150, "#1c1414")
    m = Layer()
    skirting(m, "#4a382e", "#6a4e3a")
    for x in spots((100, 452, 760), 50):
        m.r(x - 6, 0, x + 6, 150, "#6a4a30")
        m.p([(x + 6, 12), (x + 44, 0), (x + 56, 0), (x + 6, 26)], "#6a4a30")
    for x0, x1, y in spots(((210, 380, 26), (560, 720, 20)), 50):      # strings of onions and herbs
        m.l([(x0, 0), (x0, y - 8), ((x0 + x1) // 2, y), (x1, y - 8), (x1, 0)], "#8c7a5a")
        for k in range(x0 + 14, x1 - 6, 23):
            m.e(k, y - 6, k + 7, y + 4, rnd.choice(["#a87848", "#6a7a44", "#8a4a3a"]))
    return ("#16202e", "#5a6a78"), f, m


def room3():   # the long gallery: green damask, pictures of every size
    f = wall("#1f3a34", "#2a2028", "#b38f2e", 130)
    rnd = random.Random(3 + VAR * 50)
    for y in range(8, 128, 14):
        for x in range((y // 14 % 2) * 9, LW, 18):
            f.p([(x, y), (x + 3, y + 4), (x, y + 8), (x - 3, y + 4)], "#234239")
    P = [(14, 40, 40, 54), (66, 22, 26, 30), (64, 62, 34, 42), (116, 50, 70, 40), (300, 18, 88, 62), (310, 90, 30, 32), (350, 94, 24, 26),
         (470, 46, 36, 48), (520, 30, 30, 36), (522, 74, 46, 34), (720, 24, 54, 74), (792, 38, 36, 28), (790, 74, 26, 44), (838, 56, 60, 42), (914, 34, 30, 40)]
    for i, (x, y, w, h) in enumerate(P):
        picture(f, x, y, w, h, rnd.choice(["#b38f2e", "#8a6a3a", "#6a4428"]), rnd.choice(["#2a2030", "#3a2420", "#24304a", "#302a1c"]),
                None if w > h + 14 else rnd.choice(["#6e1d33", "#27457e", "#4a4a58", "#5a4a2a"]))
        if w > h + 14:
            f.p([(x + 4, y + h - 4), (x + w // 3, y + h // 2), (x + w // 2, y + h * 2 // 3), (x + w * 2 // 3, y + h // 3), (x + w - 4, y + h - 4)], "#4a5a5a")
    for x in spots((430, 660)):     # empty places with pale marks where pictures hung
        f.r(x - 18, 46, x + 14, 92, "#2c4c43")
    f.arch(230, 52, 10, 116, CLEAR)
    f.l([(230, 10), (230, 116)], "#1f3a34", 2)
    f.arch(610, 40, 24, 110, CLEAR)
    m = Layer()
    skirting(m, "#4a3428", "#b38f2e")
    if VAR != 1:
        column(m, 210, 8, "#8a7458", "#b38f2e", "#5a4632")
    if VAR != 2:
        column(m, 585, 8, "#8a7458", "#b38f2e", "#5a4632")
    if VAR != 1:
        drape(m, 872, 46, "#5a1a28", -1)
        drape(m, 880, 30, "#5a1a28", 1)
    return ("#22384a", "#c8b48a"), f, m


def room4():   # the ballroom: mirrors, night windows, crimson, a musicians' balcony
    f = wall("#3a1426", "#4a2030", "#eed878", 124)
    for x, w in spots(((90, 60), (186, 44), (470, 96), (850, 60))):
        f.arch(x, w, 8, 122, CLEAR)
        for k in range(1, 4):
            f.l([(x - w // 2 + w * k // 4, 14), (x - w // 2 + w * k // 4, 122)], "#b38f2e")
        f.l([(x - w // 2, 60), (x + w // 2, 60)], "#b38f2e")
    for x, w in spots(((320, 48), (620, 40), (668, 40), (770, 52))):      # mirrors, one of them smashed
        f.arch(x, w + 8, 22, 116, "#b38f2e")
        f.arch(x, w, 26, 112, "#4a5a7a")
        f.p([(x - 10, 100), (x + 8, 40), (x + 14, 40), (x - 4, 100)], "#6a7a98")
    if VAR == 0:
        f.l([(620, 52), (608, 70), (626, 78), (610, 104)], "#1c1420", 2)
        f.l([(608, 70), (600, 60)], "#1c1420")
        f.l([(626, 78), (638, 66)], "#1c1420", 2)
    m = Layer()
    skirting(m, "#5a2434", "#eed878")
    if VAR == 0:
        m.r(250, 34, 390, 40, "#b38f2e")                               # balcony
        m.r(250, 14, 390, 17, "#b38f2e")
        for x in range(254, 390, 7):
            m.r(x, 17, x + 2, 34, "#8a6a3a")
        m.p([(250, 40), (262, 40), (250, 56)], "#8a6a3a")
        m.p([(390, 40), (378, 40), (390, 56)], "#8a6a3a")
    drape(m, 60, 34, "#7a1a30", 1)
    if VAR != 1:
        drape(m, 520, 60, "#7a1a30", 1)
        drape(m, 420, 44, "#7a1a30", -1)
    drape(m, 900, 50, "#7a1a30", -1)
    column(m, 735, 8, "#d8d1c2", "#eed878")
    for x, y in ((170, 30), (610, 24)):
        m.l([(x, 0), (x, y)], "#b38f2e", 2)
        m.p([(x - 26, y), (x + 26, y), (x + 14, y + 10), (x - 14, y + 10)], "#eed878")
        for k in (-24, -12, 0, 12, 24):
            m.r(x + k - 1, y - 6, x + k + 1, y - 1, "#fff6e0")
    return ("#0c1230", "#3a4a86"), f, m


def room5():   # the solar and nursery: pale blue paper with stars, round windows, bookshelves
    f = wall("#2c3c62", "#54486a", "#c8b48a", 128)
    rnd = random.Random(5 + VAR * 50)
    for _ in range(150):
        x, y = rnd.randint(0, LW), rnd.randint(4, 122)
        f.l([(x - 1, y), (x + 1, y)], "#6a7aa0")
        f.l([(x, y - 1), (x, y + 1)], "#6a7aa0")
    for x, r in spots(((130, 40), (600, 26), (860, 34))):
        f.e(x - r - 4, 54 - r - 4, x + r + 4, 54 + r + 4, "#c8b48a")
        f.e(x - r, 54 - r, x + r, 54 + r, CLEAR)
        f.l([(x - r, 54), (x + r, 54)], "#c8b48a", 2)
        f.l([(x, 54 - r), (x, 54 + r)], "#c8b48a", 2)
    for x, w, top in spots(((250, 70, 30), (330, 40, 60), (720, 84, 22))):
        f.r(x, top, x + w, 150, "#5a4030")
        for y in range(top + 5, 140, 23):
            f.r(x + 4, y, x + w - 4, y + 18, "#2a2028")
            px = x + 5
            while px < x + w - 8:
                w2, h2 = rnd.randint(3, 5), rnd.randint(10, 16)
                if rnd.random() < 0.86:
                    f.r(px, y + 18 - h2, px + w2, y + 18, rnd.choice(["#7a3038", "#3a6a5a", "#8a7a4a", "#4a4a7a", "#8a5a7a"]))
                px += w2 + 1
    if VAR == 0:
        f.r(470, 60, 540, 108, "#c8b48a")                              # a child's drawing of a palace
        f.r(473, 63, 537, 105, "#e0d6c0")
        f.p([(480, 100), (480, 82), (488, 74), (496, 82), (496, 88), (512, 88), (512, 78), (520, 70), (528, 78), (528, 100)], "#86a0c8")
        f.e(498, 66, 508, 76, "#e8b84a")
    m = Layer()
    skirting(m, "#6a5a80", "#c8b48a")
    drape(m, 90, 30, "#7a8ac0", -1)
    drape(m, 178, 26, "#7a8ac0", 1)
    m.r(414, 0, 424, 150, "#8a6a48")
    m.r(660, 0, 668, 150, "#8a6a48")
    if VAR == 0:
        for k, y in enumerate((120, 108, 97, 84)):
            m.l([(414, y), (424, y)], "#3a2a20")                       # marks of a growing child
    m.l([(424, 10), (540, 34), (660, 10)], "#c8b48a")
    for k, (x, y) in enumerate(((450, 17), (486, 24), (522, 31), (558, 31), (594, 25), (630, 18))):
        m.p([(x, y), (x + 14, y), (x + 7, y + 14)], ["#b04a5a", "#e8b84a", "#5a8ac0"][k % 3])
    return ("#10163a", "#6a7ac0"), f, m


def room6():   # the royal court: timber vault, tapestries, high red windows
    f = wall("#3a2420", "#4a2e24", "#b38f2e", 120)
    for x, w, c in spots(((70, 74, "#27457e"), (260, 54, "#6e1d33"), (560, 110, "#3a5a44"), (800, 66, "#5a3a6a"))):
        f.r(x, 24, x + w, 27, "#b38f2e")
        f.p([(x + 2, 27), (x + w - 2, 27), (x + w - 2, 110), (x + w * 3 // 4, 104), (x + w // 2, 112), (x + w // 4, 104), (x + 2, 110)], c)
        f.r(x + 7, 33, x + w - 7, 36, "#b38f2e")
        f.r(x + 7, 94, x + w - 7, 96, "#b38f2e")
        cx = x + w // 2
        f.e(cx - 16, 50, cx + 16, 78, "#b38f2e")
        f.e(cx - 10, 57, cx + 10, 71, "#e3d6b8")
        f.e(cx - 4, 60, cx + 4, 68, c)
    for x, w in spots(((190, 30), (380, 40), (430, 40), (730, 34), (915, 36))):
        f.arch(x, w, 18, 84, CLEAR)
        f.l([(x, 18), (x, 84)], "#3a2420", 2)
    m = Layer()
    skirting(m, "#5a3826", "#8a6a3a")
    for x in spots((40, 345, 520, 700), 50):
        m.r(x - 7, 0, x + 7, 150, "#7a5432")
        m.p([(x + 7, 34), (x + 50, 0), (x + 66, 0), (x + 7, 50)], "#7a5432")
        m.p([(x - 7, 34), (x - 50, 0), (x - 66, 0), (x - 7, 50)], "#7a5432")
    for x, c in spots(((446, "#6e1d33"), (860, "#27457e")), 50):
        m.l([(x, 0), (x, 8)], "#b38f2e")
        m.p([(x - 14, 8), (x + 14, 8), (x + 14, 58), (x, 48), (x - 14, 58)], c)
    return ("#2a1018", "#d8683a"), f, m


def room7():   # the undercroft: low vaults, niches, roots
    f = wall("#1c2226", "#161a1e", "#2c3438", 134)
    rnd = random.Random(7 + VAR * 50)
    for _ in range(70):
        x, y = rnd.randrange(0, LW, 16), rnd.randrange(0, 132, 10)
        f.r(x, y, x + 14, y + 8, rnd.choice(["#222a2e", "#262e32", "#1a2024"]))
    for x, w, top in spots(((100, 90, 40), (330, 120, 30), (640, 70, 56), (790, 110, 36))):
        f.arch(x, w + 12, top - 6, 150, "#323c40")
        f.arch(x, w, top, 150, "#0c1012")
    for x in spots((215, 238, 500, 523, 546, 900)):                        # burial niches
        for y in (62, 92):
            f.r(x, y, x + 18, y + 14, "#0c1012")
            f.e(x + 5, y + 4, x + 12, y + 11, "#a89878")
            f.l([(x + 7, y + 8), (x + 10, y + 8)], "#0c1012")
    if VAR == 0:
        f.e(312, 46, 350, 84, "#2a5a5a")                                # light from a grate, far in
    m = Layer()
    skirting(m, "#2c3438", "#3c484c")
    for x, w in spots(((30, 22), (470, 26), (710, 18)), 50):
        m.r(x - w, 0, x + w, 150, "#3a4448")
        m.p([(x + w, 40), (x + w + 60, 0), (x + w, 0)], "#3a4448")
        m.p([(x - w, 40), (x - w - 60, 0), (x - w, 0)], "#3a4448")
    for x in spots((180, 260, 600, 850), 50):
        m.l([(x, 0), (x + 4, 16), (x - 3, 30), (x + 5, 46 + x % 17)], "#4a4034", 2)
        m.l([(x + 4, 16), (x + 14, 26)], "#4a4034")
    return ("#0a0e10", "#1c3a3a"), f, m


def room8():   # the kingsguard's barracks: grey stone, slits, shields, battle flags
    f = wall("#2a2c36", "#22242e", "#4c4f5e", 126)
    rnd = random.Random(8 + VAR * 50)
    for y in range(4, 124, 12):
        for x in range((y // 12 % 2) * 12, LW, 28):
            if rnd.random() < 0.22:
                f.r(x, y, x + 25, y + 9, rnd.choice(["#30323e", "#2e2c38", "#343644"]))
    for x in spots((60, 300, 330, 690, 930)):
        f.r(x - 3, 30, x + 3, 84, CLEAR)
        f.r(x - 8, 50, x + 8, 56, CLEAR)
    for x, y, c in spots(((120, 50, "#27457e"), (150, 70, "#6e1d33"), (176, 46, "#4a4a58"), (500, 56, "#27457e"), (800, 52, "#6e1d33"), (832, 72, "#27457e"))):
        f.e(x - 13, y - 13, x + 13, y + 13, "#7a7e8c")
        f.e(x - 10, y - 10, x + 10, y + 10, c)
        f.e(x - 3, y - 3, x + 3, y + 3, "#b38f2e")
    if VAR == 0:
        for x in spots((400, 420, 440)):
            f.l([(x, 34), (x + 8, 118)], "#6a4a30", 2)
            f.p([(x - 3, 34), (x, 24), (x + 4, 34)], "#8c90a0")
    if VAR != 1:
        f.r(560, 60, 640, 150, "#14141a")                               # the portcullis
        for x in range(564, 640, 10):
            f.r(x, 60, x + 2, 150, "#565a68")
        for y in (80, 104, 128):
            f.r(560, y, 640, y + 2, "#565a68")
    m = Layer()
    skirting(m, "#3a3c48", "#5a5c6a")
    for x, w in spots(((230, 16), (660, 20)), 50):
        m.r(x - w, 0, x + w, 150, "#4c4e5c")
        m.r(x - w - 4, 134, x + w + 4, 150, "#3c3e4a")
    for x, c in spots(((370, "#27457e"), (480, "#7a1a30"), (880, "#27457e")), 50):
        m.l([(x - 22, 0), (x - 22, 14)], "#6a4a30")
        m.r(x - 24, 12, x + 24, 14, "#6a4a30")
        m.p([(x - 20, 14), (x + 20, 14), (x + 20, 60), (x + 12, 50), (x + 6, 70), (x - 2, 54), (x - 10, 76), (x - 20, 58)], c)
    return ("#2a3040", "#8a8a98"), f, m


def room9():   # the way to the throne: five stained windows, each its own
    f = wall("#17142c", "#2a2040", "#eed878", 132)
    stories = [(80, 62, ["#b0405a", "#e8b84a"], "crown"), (250, 46, ["#3a6ab0", "#c8e4f4"], "eye"), (480, 84, ["#e8b84a", "#b0405a"], "sun"),
               (690, 46, ["#4a8a5a", "#e8b84a"], "sword"), (860, 62, ["#6a4ab0", "#c8e4f4"], "fall")]
    for (x, w, _, _), (_, _, (a, b), kind) in zip(stories, stories[VAR * 2:] + stories[:VAR * 2]):
        h = w // 2
        f.arch(x, w + 8, 4, 132, "#b38f2e")
        f.arch(x, w, 8, 128, CLEAR)
        glass = Image.new("RGBA", (w + 1, 121), CLEAR)
        g = ImageDraw.Draw(glass)
        g.ellipse([0, 0, w, w], fill=hexc(a, 200))
        g.rectangle([0, h, w, 120], fill=hexc(a, 200))
        for y in range(0, 121, 17):
            g.line([(0, y + (y // 17 % 2) * 8), (w, y + 8 - (y // 17 % 2) * 8)], fill=hexc("#17142c"))
        for k in (h // 2, h + h // 2):
            g.line([(k, 0), (k, 120)], fill=hexc("#17142c"))
        c, bb = h, hexc(b, 230)
        if kind == "crown":
            g.polygon([(c - 18, 66), (c - 18, 40), (c - 9, 52), (c, 34), (c + 9, 52), (c + 18, 40), (c + 18, 66)], fill=bb)
        elif kind == "eye":
            g.ellipse([c - 18, 44, c + 18, 68], fill=bb)
            g.ellipse([c - 7, 49, c + 7, 63], fill=hexc("#17142c"))
        elif kind == "sun":
            g.ellipse([c - 16, 40, c + 16, 72], fill=bb)
            for i in range(12):
                t = i * math.pi / 6
                g.line([(c + 19 * math.cos(t), 56 + 19 * math.sin(t)), (c + 32 * math.cos(t), 56 + 32 * math.sin(t))], fill=bb, width=3)
        elif kind == "sword":
            g.polygon([(c - 4, 40), (c, 26), (c + 4, 40), (c + 4, 88), (c - 4, 88)], fill=bb)
            g.rectangle([c - 14, 88, c + 14, 92], fill=bb)
        else:
            g.polygon([(c - 10, 40), (c + 4, 34), (c + 12, 60), (c - 2, 72)], fill=bb)
            g.polygon([(c - 22, 80), (c - 12, 76), (c - 14, 90)], fill=bb)
        glass = glass.resize((X(x + h) - X(x - h) + 1, Y(128) - Y(8) + 1), Image.NEAREST)
        f.img.paste(glass, (X(x - h), Y(8)), glass.split()[3].point(lambda v: 255 if v else 0))
    m = Layer()
    skirting(m, "#3a2c50", "#eed878")
    for x in spots((165, 360, 590, 770), 50):
        column(m, x, 11, "#d8d1c2", "#eed878", broken=70 if x == 590 else None)
    if VAR == 0:
        m.p([(610, 150), (616, 134), (668, 138), (674, 150)], "#d8d1c2")
    for x in spots((390, 570), 50):
        m.p([(x - 12, 0), (x + 12, 0), (x + 12, 70), (x, 60), (x - 12, 70)], "#36408a")
    return ("#ff9a5a", "#ffe0a0"), f, m


def room10():   # before the last stair: black marble, cloth of mourning, the crowned window
    f = wall("#2a2036", "#34283e", "#b38f2e", 136)
    if VAR == 0:
        f.e(380, 0, 520, 140, "#b38f2e")
        f.e(386, 6, 514, 134, CLEAR)
        for a in range(16):
            t = a * math.pi / 8
            f.l([(450, 70), (450 + 64 * math.cos(t), 70 + 64 * math.sin(t))], "#b38f2e", 2)
        f.e(424, 44, 476, 96, "#b38f2e")
        f.p([(434, 84), (434, 60), (442, 70), (450, 54), (458, 70), (466, 60), (466, 84)], "#0f0c16")
    for x, w in spots(((90, 24), (180, 24), (700, 24), (820, 40))):
        f.arch(x, w, 30, 120, CLEAR)
    rnd = random.Random(10 + VAR * 50)
    for _ in range(26):                                             # veins of gold in the black
        x, y = rnd.randint(0, LW), rnd.randint(0, 130)
        f.l([(x, y), (x + rnd.randint(4, 12), y + rnd.randint(4, 14)), (x + rnd.randint(8, 24), y + rnd.randint(8, 24))], "#7a5e2c")
    m = Layer()
    skirting(m, "#2a2230", "#b38f2e")
    for x in spots((40, 260, 620, 900), 50):
        column(m, x, 13, "#5a4e68", "#b38f2e", "#8a6a2a")
    for x, side in spots(((260, 1), (620, -1)), 50):
        m.p([(x - 16, 26), (x + 16, 26), (x + 14, 90), (x + 4, 78), (x - 6, 96), (x - 16, 84)], "#1c1420")
    if VAR == 0:
        m.p([(330, 0), (350, 0), (346, 110), (338, 96), (330, 116)], "#1c1420")
        m.p([(552, 0), (572, 0), (570, 100), (562, 118), (554, 98)], "#1c1420")
    return ("#4a0c14", "#ff6a3a"), f, m


# stone of the floor and ledges, cloth band, trim
FLOORS = {1: ("#8a8498", "#8a1e34", "#eed878"), 2: ("#8a6a54", "#4a3020", "#a87c4c"), 3: ("#7a8478", "#23543f", "#c8a850"),
          4: ("#8c7480", "#5a1440", "#f0d080"), 5: ("#7a84a8", "#4a5aa0", "#d8c8a0"), 6: ("#8c6c58", "#8a3a1e", "#e0b45a"),
          7: ("#5a6a6c", "#2c4444", "#6c8080"), 8: ("#70748a", "#2a3c66", "#9aa0b0"), 9: ("#8478a0", "#3a2c78", "#ffe08a"),
          10: ("#4a4252", "#1c141e", "#c89a3a")}

PLATFORMS = {2: "plank", 5: "shelf", 6: "plank", 7: "stone", 8: "iron", 3: "shelf", 10: "stone"}


def recolour(img, stone, cloth, trim, road=False):
    out = img.convert("RGBA")
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            hue, sat, val = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if sat > 0.55 and (hue > 0.9 or hue < 0.03):
                c, ref = cloth, 0.54
            elif 0.08 < hue < 0.2 and sat > 0.14:
                c, ref = (stone, 0.75) if road and y < out.height - 1 else (trim, 0.93)
            else:
                c, ref = stone, 0.6
            c = hexc(c)
            k = min(1.25, val / ref)
            px[x, y] = tuple(min(255, int(v * k)) for v in c[:3]) + (a,)
    return out


def platform(kind, stone, cloth, trim):
    img = Image.new("RGBA", (36, 10), CLEAR)
    d = ImageDraw.Draw(img)
    if kind == "plank":
        d.rectangle([0, 0, 35, 4], fill=hexc("#8f6238"))
        d.line([(0, 0), (35, 0)], fill=hexc("#c49a62"))
        d.line([(0, 5), (35, 5)], fill=hexc("#432818"))
        for x in (11, 26):
            d.line([(x, 1), (x, 4)], fill=hexc("#5a3a22"))
        d.rectangle([3, 5, 6, 9], fill=hexc("#5a3a22"))
    elif kind == "shelf":
        d.rectangle([0, 0, 35, 3], fill=hexc("#7a5432"))
        d.line([(0, 0), (35, 0)], fill=hexc(trim))
        d.rectangle([0, 4, 35, 6], fill=hexc("#4a3020"))
        d.line([(0, 5), (35, 5)], fill=hexc("#8a6a3a"))
        d.polygon([(14, 7), (21, 7), (18, 9)], fill=hexc("#4a3020"))
    elif kind == "iron":
        d.rectangle([0, 0, 35, 2], fill=hexc("#8c90a0"))
        d.line([(0, 0), (35, 0)], fill=hexc("#c8ccd8"))
        for x in range(0, 36, 4):
            d.rectangle([x, 3, x + 1, 6], fill=hexc("#4c4f5e"))
        d.rectangle([0, 7, 35, 8], fill=hexc("#565a68"))
    else:
        d.rectangle([0, 0, 35, 6], fill=hexc(stone))
        d.line([(0, 0), (35, 0)], fill=hexc(trim))
        d.line([(0, 6), (35, 6)], fill=hexc("#1c1c24"))
        for x, y in ((4, 7), (5, 7), (6, 8), (19, 7), (20, 7), (30, 7)):
            d.point((x, y), fill=hexc(stone))
        for x in (13, 29):
            d.line([(x, 1), (x, 5)], fill=hexc("#2a2a34"))
    return img


def main():
    shots = []
    for n in range(1, 11):
        global K
        K = SCALES[n]
        global VAR
        n_of = -(-3400 // X(LW))   # the near layer passes 0.45 of the hero's way: a 440-unit room is ~3000 px of it
        fars, mids = [], []
        for VAR in range(n_of):
            sky_c, far, mid = globals()[f"room{n}"]()
            fars.append(far)
            mids.append(mid)
        VAR = 0

        def join(parts):
            wide = parts[0]
            img = Image.new("RGBA", (wide.img.width * len(parts), H + EX))
            for i, part in enumerate(parts):
                img.paste(part.img, (i * wide.img.width, 0))
            wide.img, wide.d = img, ImageDraw.Draw(img)
            return wide

        far, mid = join(fars), join(mids)
        sky = Image.new("RGBA", (W, H), BLACK)
        bands(sky, hexc(sky_c[0]), hexc(sky_c[1]), 0, H, 7)
        upper(n, far)
        far = dim_up(crisp(lighting.shade_flat(far.img, wrap=True)), Y(0) - 5)
        mid = crisp(lighting.shade_flat(mid.img, wrap=True))
        out = os.path.join(BASE, f"room{n}")
        os.makedirs(out, exist_ok=True)
        sky.save(os.path.join(out, "0_sky.png"))
        far.save(os.path.join(out, "1_far.png"))
        mid.save(os.path.join(out, "2_mid.png"))
        colours = FLOORS[n]
        for f in sorted(glob.glob(os.path.join(BASE, "*.png"))):
            name = os.path.basename(f)
            if name[0] in "01234" and name[1] == "_":
                continue
            img = recolour(Image.open(f), *colours, road=name.startswith(("road_top", "edge_")))
            if name == "platform.png" and n in PLATFORMS:
                img = platform(PLATFORMS[n], *colours)
            img.save(os.path.join(out, name))
        shot = Image.new("RGBA", (LW, H))
        for i in range(3):
            shot.alpha_composite(sky, (i * W, 0))
        for x in range(0, LW, far.width):
            shot.paste(far, (x, -EX), far)
        for x in range(0, LW, mid.width):
            shot.paste(mid, (x, -EX), mid)
        tile = Image.open(os.path.join(out, "ground_tile.png"))
        for x in range(0, LW, tile.width):
            shot.paste(tile, (x, 150))
        shots.append(shot)
    sheet = Image.new("RGB", (LW * 2 + 10, (H + 8) * 5))
    for i, s in enumerate(shots):
        sheet.paste(s.convert("RGB"), ((i % 2) * (LW + 10), i // 2 * (H + 8)))
    sheet.save(os.path.join(ROOT, "Art", "Previews", "halls_rooms.png"))


if __name__ == "__main__":
    main()
