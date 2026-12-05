"""
The Pit of Exiles (1-1), ten caves: each location has its own far wall and its own near rocks, in its own light.
Same kit as Etheraion's rooms (halls_rooms.py): roomy coordinates (960 wide, floor at 150) laid down at a person's
size, several stretches wide so a long location never shows the same wall twice, then the crisp pass.

Reads  Assets/Resources/Art/Backgrounds/1-1_PitOfExiles/*.png (floor, ledges, rubble)
Writes Assets/Resources/Art/Backgrounds/1-1_PitOfExiles/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/pit_rooms.png.
Run:  python Tools/ArtGen/pit_rooms.py
"""
import glob
import math
import os
import random
import shutil
import numpy as np
from PIL import Image, ImageDraw
import lighting
import halls_rooms as hr
from halls_rooms import Layer, CLEAR, LW, crisp, dim_up
from pixel import hexc
from world import W, H, BLACK, bands, soft_shaft

ROOT = hr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "1-1_PitOfExiles")
SCALES = {1: 0.55, 2: 0.52, 3: 0.5, 4: 0.56, 5: 0.55, 6: 0.52, 7: 0.56, 8: 0.48, 9: 0.55, 10: 0.6}
TOP = -300        # roomy y of the layer's top edge (Y(TOP) is about 0 at the smallest scale)


def rnd(n):
    return random.Random(n * 97 + hr.VAR * 31)


def rock(L, c, dark, seed, n=70):
    """A rough rock face: the colour, and strata of a darker one."""
    L.r(0, TOP, LW, 160, c)
    r = random.Random(seed + hr.VAR * 7)
    for _ in range(max(3, n // 12)):                                   # strata: long faint seams across the face
        y = r.randrange(TOP + 20, 130)
        pts = [(x, y + r.randint(-6, 6)) for x in range(-20, LW + 40, 60)]
        L.l(pts, dark, 1)
    for _ in range(n // 3):                                            # cracks
        x, y = r.randrange(0, LW), r.randrange(TOP, 130)
        L.l([(x, y), (x + r.randint(-8, 8), y + r.randint(8, 16)), (x + r.randint(-10, 10), y + r.randint(18, 30))], dark, 1)


def teeth(L, c, seed, y=TOP, n=40, long=60):
    """Stalactites hanging from the top edge."""
    r = random.Random(seed + hr.VAR * 13)
    for _ in range(n):
        x, w, h = r.randrange(0, LW), r.randint(6, 16), r.randint(12, long)
        L.p([(x - w, y), (x + w, y), (x + 2, y + h), (x - 1, y + h)], c)


def spire(L, x, w, top, c, lean=0):
    """A stalagmite or rock pillar from the floor."""
    L.p([(x - w, 150), (x - w // 2 + lean, top + 30), (x + lean, top), (x + w // 3 + lean, top + 20), (x + w, 150)], c)


def mound(L, x, w, h, c):
    L.p([(x - w, 152), (x - w // 2, 150 - h * 2 // 3), (x, 150 - h), (x + w // 2, 150 - h * 3 // 4), (x + w, 152)], c)


def floor_band(L, c):
    L.r(0, 140, LW, 160, c)


# ---------------------------------------------------------------------------------------------------- the caves
def cave1():   # the fall: light from the hole they were dropped through, ropes, the wreck of the lowering stage
    f = Layer()
    rock(f, "#2a2238", "#231c30", 1)
    if hr.VAR == 0:
        f.p([(400, TOP), (520, TOP), (600, 150), (330, 150)], "#3a3050")      # the shaft of grey daylight
        f.p([(430, TOP), (490, TOP), (540, 150), (390, 150)], "#463a60")
    for x in hr.spots((120, 300, 640, 820)):
        f.l([(x, TOP), (x + 4, -40), (x - 2, 20)], "#4e4434", 2)              # ropes from the rim
    for x in hr.spots((180, 700)):                                             # the broken stage they were lowered on
        f.l([(x - 50, 10), (x + 60, 30)], "#4a3420", 5)
        f.l([(x - 40, 10), (x - 46, 60)], "#3a2818", 3)
        f.l([(x + 50, 28), (x + 40, 90)], "#3a2818", 3)
    teeth(f, "#1c1628", 1)
    m = Layer()
    floor_band(m, "#1e1828")
    for x, w, h in hr.spots(((80, 60, 30), (260, 90, 44), (540, 70, 26), (760, 110, 50), (930, 50, 22))):
        mound(m, x, w, h, "#2a2236")
    for x in hr.spots((360, 860)):
        m.l([(x - 40, 150), (x + 30, 96)], "#3a2818", 6)                       # beams fallen with them
    return ("#120e1c", "#2a2040"), f, m


def cave2():   # the broken stair: steps cut up the far wall, an arch at the top, half of it gone
    f = Layer()
    rock(f, "#2c2436", "#251e2e", 2)
    for x0 in hr.spots((60, 520)):
        for i in range(9):
            if hr.VAR == 0 and x0 == 520 and 4 <= i <= 5:
                continue                                                       # the gap where the stair fell
            x, y = x0 + i * 34, 132 - i * 20
            f.r(x, y, x + 36, y + 6, "#463c54")
            f.r(x, y + 6, x + 36, 150, "#342c40")
        f.arch(x0 + 320, 50, -70, 0, "#463c54")
        f.arch(x0 + 320, 36, -60, 0, "#120e1c")
    teeth(f, "#1c1626", 2, n=24)
    m = Layer()
    floor_band(m, "#1e1826")
    for x, top in hr.spots(((150, 40), (430, 60), (700, 20), (880, 70))):
        m.r(x - 14, top, x + 14, 150, "#3a3248")                               # carved pillars, snapped
        m.r(x - 18, 140, x + 18, 150, "#463c54")
        m.p([(x - 14, top), (x - 4, top - 10), (x + 6, top + 4), (x + 14, top - 6), (x + 14, top + 8), (x - 14, top + 8)], "#3a3248")
    return ("#140e1a", "#2c2034"), f, m


def cave3():   # cage bridges: a chasm behind, rope bridges over it, cages hung from the bridges
    f = Layer()
    f.r(0, TOP, LW, 160, "#1c1828")
    rock(f, "#262034", "#211b2e", 3, n=40)
    f.r(0, 60, LW, 150, "#100c18")                                             # the chasm
    for x0, x1, y in hr.spots(((40, 300, 40), (380, 640, 20), (700, 940, 50))):
        sag = 14
        f.l([(x0, y), ((x0 + x1) // 2, y + sag), (x1, y)], "#5a4a38", 2)
        f.l([(x0, y - 10), ((x0 + x1) // 2, y + sag - 10), (x1, y - 10)], "#4e4434", 1)
        for k in (0.3, 0.62):
            cx = int(x0 + (x1 - x0) * k)
            cy = y + int(sag * math.sin(math.pi * k))
            f.l([(cx, cy), (cx, cy + 20)], "#3a3a48", 1)
            f.r(cx - 6, cy + 20, cx + 6, cy + 38, "#3a3a48")
            f.r(cx - 4, cy + 22, cx + 4, cy + 36, "#100c18")
        f.p([(x0 - 20, 150), (x0 - 10, y), (x0 + 10, y), (x0 + 20, 150)], "#2c2638")
    teeth(f, "#16121f", 3)
    m = Layer()
    floor_band(m, "#1a1624")
    for x in hr.spots((120, 520, 860), 40):
        spire(m, x, 40, -10, "#2c2638")
        m.l([(x, 10), (x + 140, 30)], "#4a4a58", 2)                            # chains between the piers
    return ("#0e0c16", "#201a30"), f, m


def cave4():   # bone hollows: the wall is niches of skulls; pale bone-stone spires
    f = Layer()
    rock(f, "#2e2a30", "#26222a", 4)
    r = rnd(4)
    for row, y in enumerate((-10, 50)):
        for x in range(30 + row * 40, LW - 40, r.randint(70, 110)):
            if r.random() < 0.3:
                continue
            f.arch(x + 18, 36, y, y + 40, "#16121a")
            if r.random() < 0.7:                                       # one skull to a niche, looking out
                f.e(x + 10, y + 22, x + 26, y + 38, "#6a6258")
                f.r(x + 13, y + 28, x + 16, y + 31, "#16121a")
                f.r(x + 20, y + 28, x + 23, y + 31, "#16121a")
    teeth(f, "#1e1a22", 4, n=20)
    m = Layer()
    floor_band(m, "#1c1820")
    for x, top in hr.spots(((70, 40), (250, 70), (420, 20), (610, 60), (800, 30), (920, 80))):
        spire(m, x, 26, top, "#4a4440")
    if hr.VAR == 0:
        m.e(470, 96, 520, 150, "#4a4440")                                      # a skull as big as a cart, half sunk
        m.e(480, 112, 492, 124, "#1c1820")
        m.e(498, 112, 510, 124, "#1c1820")
    return ("#120e12", "#2a2228"), f, m


def cave5():   # twin roads: two tunnel mouths, a post between them, the glow of the exiles' fire in one
    f = Layer()
    rock(f, "#2a2436", "#231e2e", 5)
    for x, w, lit in hr.spots(((200, 120, True), (640, 140, False))):
        f.arch(x, w, 20, 150, "#120e18")
        if lit:
            f.p([(x - 30, 150), (x - 20, 136), (x + 20, 136), (x + 30, 150)], "#3a2420")   # firelight deep in the tunnel
            f.p([(x - 8, 150), (x - 3, 138), (x, 132), (x + 4, 140), (x + 8, 150)], "#8a4a22")
        f.l([(x - w // 2 - 6, 150), (x - w // 2 - 6, 30), (x + w // 2 + 6, 30), (x + w // 2 + 6, 150)], "#3a2a1c", 4)
    teeth(f, "#1a1624", 5, n=30)
    m = Layer()
    floor_band(m, "#1c1824")
    for x, w, h in hr.spots(((80, 50, 20), (420, 60, 30), (860, 70, 24))):
        mound(m, x, w, h, "#2a2434")
    for x in hr.spots((330, 760), 30):                                         # rag lean-tos
        m.p([(x - 40, 150), (x, 90), (x + 30, 150)], "#3a3226")
        m.l([(x, 90), (x - 6, 80)], "#4a3420", 2)
    return ("#120e18", "#2a1e2a"), f, m


def cave6():   # rolling scree: slopes of loose stone, a timbered adit, rails going up
    f = Layer()
    rock(f, "#2a2632", "#24202c", 6)
    for x in hr.spots((0, 480)):
        f.p([(x, 150), (x + 260, -60), (x + 320, -40), (x + 460, 150)], "#3a3442")   # scree slopes
        r = random.Random(x + hr.VAR)
        for _ in range(30):
            px, py = x + r.randint(60, 420), r.randint(-30, 140)
            f.e(px, py, px + 6, py + 4, "#46404e")
    for x in hr.spots((300, 780)):
        f.r(x - 30, 70, x + 30, 150, "#100c14")                                # an adit, timbered
        f.r(x - 36, 64, x + 36, 72, "#4a3420")
        f.r(x - 36, 64, x - 30, 150, "#4a3420")
        f.r(x + 30, 64, x + 36, 150, "#4a3420")
        f.l([(x - 10, 150), (x + 80, 60)], "#4a4a58", 1)
        f.l([(x + 4, 150), (x + 94, 60)], "#4a4a58", 1)
    m = Layer()
    floor_band(m, "#1c1822")
    for x in hr.spots((140, 520, 880), 40):                                    # mine frames
        m.r(x - 40, 40, x - 32, 150, "#3a2818")
        m.r(x + 32, 40, x + 40, 150, "#3a2818")
        m.r(x - 46, 34, x + 46, 42, "#4a3420")
    for x, w, h in hr.spots(((330, 80, 40), (700, 70, 30))):
        mound(m, x, w, h, "#2c2834")
    return ("#100e14", "#26202c"), f, m


def cave7():   # wall row: two floors of cells cut in the rock, a walkway, light in one cell
    f = Layer()
    rock(f, "#2c2834", "#25212c", 7, n=40)
    r = rnd(7)
    for y in (-40, 54):
        for g in range(r.randint(1, 2)):                                       # a few groups of cells, no endless row
            x = r.randint(20, LW - 300) if g == 0 else x + r.randint(300, 420)
            if x > LW - 120:
                break
            n = r.randint(2, 4)
            f.r(x - 10, y + 62, x + n * 64 + 10, y + 68, "#463e50")            # the ledge in front of them
            for i in range(n):
                cx, w = x + i * 64, r.choice((30, 34, 40))
                f.arch(cx + 20, w, y + r.randint(0, 8), y + 62, "#120e16")
                if r.random() < 0.75:
                    for b in range(cx + 20 - w // 2 + 4, cx + 20 + w // 2 - 2, 6):
                        f.l([(b, y + 12), (b, y + 62)], "#3e3e4a", 1)
                elif y > 0:
                    f.e(cx + 12, y + 40, cx + 28, y + 60, "#5a3620")           # door gone, a candle inside
    teeth(f, "#1c1824", 7, n=18, long=30)
    m = Layer()
    floor_band(m, "#1c1824")
    for x, w, h in hr.spots(((140, 60, 26), (610, 80, 34)), 60):
        mound(m, x, w, h, "#2a2632")
    return ("#100c14", "#24202c"), f, m


def cave8():   # the climb: a cliff going up out of sight, ledges, ladders and ropes between them
    f = Layer()
    rock(f, "#2a2434", "#221c2c", 8, n=90)
    r = rnd(8)
    ledges = []
    for i in range(14):
        x, y = r.randrange(0, LW - 120), r.randrange(-280, 110)
        w = r.randint(50, 120)
        f.r(x, y, x + w, y + 8, "#463c52")
        f.p([(x, y + 8), (x + w, y + 8), (x + w - 20, y + 22), (x + 16, y + 20)], "#2e2638")
        ledges.append((x, y, w))
    for (x, y, w) in ledges[:9]:
        lx = x + w // 2
        f.l([(lx - 6, y), (lx - 6, y + 70)], "#5a4a34", 1)
        f.l([(lx + 6, y), (lx + 6, y + 70)], "#5a4a34", 1)
        for k in range(y + 6, y + 70, 10):
            f.l([(lx - 6, k), (lx + 6, k)], "#5a4a34", 1)
    m = Layer()
    floor_band(m, "#1a1624")
    for x, top in hr.spots(((100, -80), (380, -20), (640, -120), (900, -40)), 40):
        spire(m, x, 50, top, "#2c2638", lean=8)
    return ("#0c0a14", "#1e1a2c"), f, m


def cave9():   # terraces: stepped fields of glowing mushrooms up the far wall; great caps in front
    f = Layer()
    rock(f, "#282436", "#221e2e", 9, n=40)
    r = rnd(9)
    for i, y in enumerate((110, 70, 30, -10, -50)):
        x0 = 40 + i * 20
        f.r(x0 - 40, y, LW, y + 6, "#3e3650")
        f.r(x0 - 40, y + 6, LW, y + 40, "#2c2640")
        for x in range(x0, LW - 20, r.randint(18, 30)):
            if r.random() < 0.5:
                f.e(x, y - 5, x + 8, y + 1, "#8a5ab8")
                f.r(x + 3, y - 1, x + 4, y, "#c4aebc")
    m = Layer()
    floor_band(m, "#1c1828")
    for x, h, w in hr.spots(((90, 70, 40), (330, 100, 56), (560, 60, 34), (820, 90, 50)), 40):
        m.r(x - 5, 150 - h, x + 5, 150, "#8a7086")
        m.e(x - w, 150 - h - w // 2, x + w, 150 - h + w // 3, "#5a3a80")
        m.e(x - w + 8, 150 - h - w // 2 + 4, x + w - 8, 150 - h, "#6a4a98")
    return ("#120c1c", "#2a1a3a"), f, m


def cave10():   # the lair approach: ribs of something huge in the wall, round gnaw-holes, a reddish cast
    f = Layer()
    rock(f, "#2e2230", "#271c28", 10)
    for x, r_ in hr.spots(((140, 40), (520, 30), (840, 46)), 30):              # gnaw holes, round and smooth
        f.e(x - r_, 80 - r_, x + r_, 80 + r_, "#3a2a36")
        f.e(x - r_ + 6, 80 - r_ + 6, x + r_ - 6, 80 + r_ - 6, "#0e080e")
    if hr.VAR == 0:
        for i in range(7):                                                     # the ribs, set in the rock
            x = 300 + i * 40
            f.l([(x, 140), (x - 18, 40), (x + 10, -40)], "#6a5e52", 6)
        f.l([(290, -50), (560, -60)], "#6a5e52", 8)
    teeth(f, "#1e141e", 10, long=80)
    m = Layer()
    floor_band(m, "#1e161e")
    for x, top in hr.spots(((60, 50), (300, 80), (480, 30), (720, 60), (930, 40))):
        spire(m, x, 30, top, "#3a2a34")
        m.l([(x + 4, top + 10), (x + 6, top + 50)], "#6a5a50", 1)              # slime run down it
    return ("#140a10", "#301a22"), f, m


# ---------------------------------------------------------------------------------------------------- open caves
# The old Pit backdrop's look (world.cave_layers): flat ridges with a lit rim, stalactites, chains, a shaft of light
# in the sky; true pixels, 180 high. Each location has its own skyline. Only 4 and 7 are rooms (the ossuary, the cells).
WW = W * 11                       # 3520 px: the near layer passes 0.45 of the hero's way, so no location sees it twice
ROOMS = (7,)
PIT = dict(far="#231b33", far_rim="#33294a", mid="#17121f", mid_rim="#3a2f55")


class Open:
    def __init__(s, w=WW):
        s.img = Image.new("RGBA", (w, H), CLEAR)
        s.d = ImageDraw.Draw(s.img)

    def ridge(s, seed, base, amp, color, rim=None, step=4, rough=2, harm=(3, 7, 13, 29), masses=0, lift=0):
        """A skyline that wraps at the layer's width; everything under it filled. `masses` big rises of `lift` px
        break it into open stretches and heavy ones."""
        r = random.Random(seed)
        ph = [r.random() * 6 for _ in harm]
        mph = r.random() * 6
        ws = [0.4, 0.3, 0.2, 0.1]
        hs = []
        for x in range(0, WW, step):
            u = 2 * math.pi * x / WW
            v = base + amp * sum(w * math.sin(k * u + p) for w, k, p in zip(ws, harm, ph))
            if masses:
                e = math.sin(masses * u + mph) * 0.6 + math.sin((masses * 2 + 1) * u + mph * 2) * 0.4
                v -= lift * max(0.0, e) ** 1.6
            hs.extend([int(v + r.randint(-rough, rough))] * step)
        hs = hs[:WW]
        for x, h in enumerate(hs):
            s.d.line([(x, h), (x, H)], fill=hexc(color))
            if rim and hs[x - 1] >= h:
                s.d.point((x, h), fill=hexc(rim))
        return hs

    def teeth(s, seed, color, n, length, width=6, rim=None, y0=0):
        r = random.Random(seed)
        for _ in range(n):
            x, ln, w = r.randint(0, WW), r.randint(length // 2, length), r.randint(width // 2 + 1, width)
            for xx in (x - WW, x, x + WW):
                s.d.polygon([(xx - w, 0), (xx + w, 0), (xx + w, y0), (xx, y0 + ln), (xx - w, y0)], fill=hexc(color))   # rooted at the top: the vault's edge dips below y0
                if rim:
                    s.d.line([(xx - w, y0), (xx, y0 + ln)], fill=hexc(rim))

    def clusters(s, seed, color, rim, y0=0):
        """Stalactites in hanging groups, long in the middle of a group, with bare vault between groups."""
        r = random.Random(seed)
        x = r.randint(0, 200)
        while x < WW:
            n, big = r.randint(2, 7), r.randint(26, 70)
            for i in range(n):
                k = 1 - abs(i - (n - 1) / 2) / max(1, n / 2)
                ln, w = int(big * (0.35 + 0.65 * k) * r.uniform(0.8, 1.1)), r.randint(3, 4 + int(5 * k))
                xx = x + i * r.randint(7, 14)
                for dx in (-WW, 0, WW):
                    s.d.polygon([(xx + dx - w, 0), (xx + dx + w, 0), (xx + dx + w, y0), (xx + dx + 1, y0 + ln), (xx + dx, y0 + ln), (xx + dx - w, y0)], fill=hexc(color))   # rooted at the top: the vault's edge dips below y0
                    if rim:
                        s.d.line([(xx + dx + w, y0), (xx + dx + 1, y0 + ln)], fill=hexc(rim))
            x += n * 11 + r.randint(80, 320)

    def ceiling(s, seed, color, base=8, amp=6):
        r = random.Random(seed)
        for x in range(WW):
            h = base + int(amp * math.sin(2 * math.pi * x * 17 / WW + seed)) + r.randint(0, 1)
            s.d.line([(x, 0), (x, h)], fill=hexc(color))

    def chain(s, x, y0, y1, color):
        for y in range(y0, y1, 4):
            if (y // 4) % 2:
                s.d.rectangle([x - 1, y, x + 1, y + 2], outline=hexc(color))
            else:
                s.d.line([(x, y), (x, y + 3)], fill=hexc(color))

    def poly(s, pts, c):
        s.d.polygon(pts, fill=hexc(c))

    def line(s, pts, c, w=1):
        s.d.line(pts, fill=hexc(c), width=w)

    def rect(s, x0, y0, x1, y1, c):
        s.d.rectangle([x0, y0, x1, y1], fill=hexc(c))

    def ell(s, x0, y0, x1, y1, c):
        s.d.ellipse([x0, y0, x1, y1], fill=hexc(c))


def every(seed, n=2, start=80):
    """A few places across the whole layer for a feature, far apart and unevenly: a sight seen once or twice per location."""
    r = random.Random(seed)
    span = (WW - 120 - start) / n
    xs = [int(start + span * (i + 0.15 + r.random() * 0.7)) for i in range(n)]   # one in each stretch, anywhere in it
    for x in xs:
        yield x, r


def sky_of(top, bot, shaft, seed, mote):
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(bot), 0, H, 7)
    if shaft:
        soft_shaft(sky, shaft, hexc("#cfc4ff"), 22)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    for _ in range(40):
        d.point((r.randint(0, W - 1), r.randint(0, 140)), fill=hexc(mote))
    return sky


def scatter(layer, seed, n, pool, hs=None, start=60):
    """n sights across the layer, each drawn by one of the pool's painters, never the same one twice running,
    each with its own size and lean: as many things as before, no two alike side by side."""
    r = random.Random(seed)
    order = []
    while len(order) < n:
        bag = list(range(len(pool)))
        r.shuffle(bag)
        if order and bag[0] == order[-1] and len(bag) > 1:
            bag[0], bag[1] = bag[1], bag[0]
        order += bag
    pad = 400                                     # a sight near either end of the layer runs over it: drawn on a wider
    wide = Open(WW + 2 * pad)                     # sheet, its overhang folded round to the other end, so the layer
    for (x, _), k in zip(every(seed + 1, n, start), order):   # still tiles without a cut through a bridge or a tower
        y = hs[min(max(x, 0), WW - 1)] if hs else 150
        pool[k](wide, x + pad, y, r)
    img = wide.img
    body = img.crop((pad, 0, pad + WW, H))
    body.alpha_composite(img.crop((0, 0, pad, H)), (WW - pad, 0))
    body.alpha_composite(img.crop((pad + WW, 0, WW + 2 * pad, H)), (0, 0))
    layer.img.alpha_composite(body)


# far painters: (layer, x, ground y at x, rng)
def f_rope(L, x, y, r):
    L.line([(x, 0), (x + r.randint(-8, 8), r.randint(30, 100))], "#4e4434")
    if r.random() < 0.5:
        L.line([(x + 6, 0), (x + 4 + r.randint(-4, 4), r.randint(20, 60))], "#4e4434")


def f_wreck(L, x, y, r):
    a = r.randint(30, 60)
    L.line([(x - a, y - 2), (x + a // 2, y - r.randint(8, 20))], "#3a2818", 3)
    L.line([(x - a + 6, y - 2), (x - a + r.randint(0, 8), y + 12)], "#3a2818", 2)
    if r.random() < 0.6:
        L.line([(x + 10, y - 4), (x + 30, y - 2)], "#3a2818", 2)


def f_cage(L, x, y, r):
    top = r.randint(10, 40)
    L.line([(x, 0), (x, top)], "#3a3a48")
    w, h = r.randint(4, 7), r.randint(10, 16)
    L.rect(x - w, top, x + w, top + h, "#2e2e3a")
    L.rect(x - w + 2, top + 2, x + w - 2, top + h - 2, "#120e1a")


def ladder(L, x0, y0, x1, y1):
    """A ladder from its foot (x0, y0) to where it rests (x1, y1)."""
    h = max(1, y0 - y1)
    L.line([(x0, y0), (x1, y1)], "#5a4a34")
    L.line([(x0 + 6, y0), (x1 + 6, y1)], "#5a4a34")
    for k in range(4, h, 5):
        L.line([(x0 + (x1 - x0) * k // h, y0 - k), (x0 + 6 + (x1 - x0) * k // h, y0 - k)], "#5a4a34")


def f_ladder(L, x, y, r):
    """A ladder left against an outcrop: the rock first, then the ladder on its edge."""
    h, d = r.randint(22, 44), r.choice((-1, 1))
    w = r.randint(16, 30)
    rx = x + d * 10
    # its foot runs down to the bottom: on a slope a flat foot at the ladder's height hung in the air
    L.poly([(rx, H), (rx, y + 2), (rx + d * 2, y - h), (rx + d * w // 2, y - h - 4), (rx + d * w, y - h // 2), (rx + d * (w + 4), y + 2), (rx + d * (w + 4), H)], PIT["far"])
    L.line([(rx + d * 2, y - h), (rx + d * w // 2, y - h - 4)], PIT["far_rim"])
    ladder(L, x - d * 6 - (6 if d < 0 else 0), y + 1, rx - (6 if d > 0 else 0), y - h + 2)


def f_heap(L, x, y, r):
    w = r.randint(20, 46)
    L.poly([(x - w, y + 2), (x - w // 3, y - r.randint(8, 16)), (x + w // 4, y - r.randint(4, 12)), (x + w, y + 2)], "#2a2236")
    L.line([(x - w // 2, y - 6), (x + 4, y - 14)], "#3a2818", 2)


def f_stairs(L, x, y, r):
    n, d = r.randint(4, 9), r.choice((-1, 1))
    gap = r.randint(1, n - 2) if r.random() < 0.5 else -1
    for i in range(n):
        if i == gap:
            continue
        sx = x + d * i * 10
        L.rect(min(sx, sx + d * 11), y - 8 - i * 7, max(sx, sx + d * 11), y + 2, PIT["far"])
        L.line([(sx, y - 8 - i * 7), (sx + d * 10, y - 8 - i * 7)], PIT["far_rim"])


def f_arch(L, x, y, r):
    w, h = r.randint(18, 32), r.randint(26, 46)
    L.rect(x, y - h, x + 4, y + 2, PIT["far"])
    if r.random() < 0.6:
        L.rect(x + w, y - h + r.randint(4, 20), x + w + 4, y + 2, PIT["far"])
    L.d.arc([x, y - h - w // 2, x + w + 4, y - h + w // 2], 180, r.choice((270, 300, 360)), fill=hexc(PIT["far_rim"]), width=3)


def f_stumps(L, x, y, r):
    for i in range(r.randint(2, 4)):
        h = r.randint(8, 30)
        sx = x + i * r.randint(10, 18)
        L.rect(sx, y - h, sx + 5, y + 2, PIT["far"])
        L.line([(sx, y - h), (sx + 5, y - h - r.randint(-2, 3))], PIT["far_rim"])


def f_ruinwall(L, x, y, r):
    w, h = r.randint(30, 60), r.randint(18, 34)
    L.poly([(x, y + 2), (x, y - h), (x + w // 3, y - h - 4), (x + w // 2, y - h + 8), (x + w, y - h // 2), (x + w, y + 2)], PIT["far"])
    L.rect(x + w // 4, y - h + 8, x + w // 4 + 5, y - h + 16, "#0e0a14")
    L.line([(x, y - h), (x + w // 3, y - h - 4)], PIT["far_rim"])


def f_tunnel(L, x, y, r, lit=False):
    w = r.randint(16, 26)
    L.ell(x - w, y + 4, x + w, y + 4 + w * 2, "#0e0a14")
    L.rect(x - w, y + 4 + w, x + w, H, "#0e0a14")
    if lit:
        L.poly([(x - 6, H - 22), (x, H - 32), (x + 6, H - 22)], "#8a4a22")
    elif r.random() < 0.5:
        L.line([(x - w - 3, H), (x - w - 3, y + 6), (x + w + 3, y + 6), (x + w + 3, H)], "#3a2818", 2)


def f_tunnel_lit(L, x, y, r):
    f_tunnel(L, x, y, r, True)


def f_post(L, x, y, r):
    h = r.randint(20, 36)
    L.line([(x, y + 2), (x, y - h)], "#3a2818", 2)
    L.line([(x, y - h + 4), (x + r.choice((-1, 1)) * r.randint(8, 14), y - h + 2)], "#3a2818", 2)


def f_wagon(L, x, y, r):
    w = r.randint(18, 26)
    L.poly([(x - w, y - 4), (x + w, y - 8), (x + w - 2, y + 2), (x - w + 2, y + 4)], "#2a1c12")
    L.ell(x + w - 12, y - 6, x + w + 2, y + 8, "#2a1c12")


def f_scree(L, x, y, r):
    w, top = r.randint(120, 260), r.randint(30, 70)
    L.poly([(x - w // 2, H), (x + r.randint(-20, 20), top), (x + 14, top + 4), (x + w // 2, H)], "#2a2236")
    L.line([(x, top), (x + w // 2, H)], PIT["far_rim"])
    for _ in range(10):
        L.d.point((x - w // 3 + r.randint(0, w * 2 // 3), r.randint(top + 20, 150)), fill=hexc("#3e3450"))


def f_trestle(L, x, y, r):
    w, h = r.randint(40, 80), r.randint(20, 40)
    L.line([(x, y - h), (x + w, y - h)], "#3a2818", 2)
    for k in range(0, w + 1, 14):
        L.line([(x + k, y - h), (x + k + r.randint(-3, 3), y + 2)], "#2a1c12")
    L.line([(x, y - h), (x + 14, y)], "#2a1c12")


def f_adit(L, x, y, r):
    w = r.randint(10, 16)
    L.rect(x - w, y - 10, x + w, H, "#0e0a14")
    L.rect(x - w - 3, y - 14, x + w + 3, y - 10, "#3a2818")
    L.rect(x - w - 3, y - 14, x - w, H, "#3a2818")
    L.rect(x + w, y - 14, x + w + 3, H, "#3a2818")


def f_crane(L, x, y, r):
    h = r.randint(30, 50)
    L.line([(x - 10, y + 2), (x, y - h), (x + 10, y + 2)], "#2a1c12", 2)
    L.line([(x, y - h), (x + r.randint(20, 34), y - h + 4)], "#2a1c12", 2)
    L.line([(x + 26, y - h + 4), (x + 26, y - h + r.randint(14, 30))], "#4e4434")


def f_ledges(L, x, y, r):
    for _ in range(r.randint(2, 4)):
        lx, ly, w = x + r.randint(-60, 60), r.randint(50, 140), r.randint(18, 40)
        L.rect(lx, ly, lx + w, ly + 2, PIT["far_rim"])
        if r.random() < 0.6 and ly < 120:                                 # down to a ledge below, not into the air
            ly2, lx2 = ly + r.randint(18, 30), lx + r.randint(-10, 10)
            L.rect(lx2 - 6, ly2, lx2 + w // 2 + 6, ly2 + 2, PIT["far_rim"])
            ladder(L, lx2 + w // 4 - 3, ly2, lx + w // 3 - 3, ly)


def f_ropebridge(L, x, y, r):
    """A plank bridge slung between two outcrops: posts at both ends, a sagging deck of boards, a rope handrail."""
    w, h = r.randint(50, 90), r.randint(70, 110)
    h2 = h + r.randint(-8, 8)
    for ox, oy, d in ((x, h, -1), (x + w, h2, 1)):                          # the outcrops it hangs between
        L.poly([(ox, oy), (ox + d * 22, oy - 2), (ox + d * 26, oy + 10), (ox + d * 24, H), (ox, H)], PIT["far"])   # a rock column from the floor, not a crag in mid-air
        L.line([(ox, oy), (ox + d * 22, oy - 2)], PIT["far_rim"])
        L.line([(ox, oy), (ox, oy - 10)], "#3a2818", 2)
    sag = r.randint(6, 12)
    deck = [(x + k, int(h + (h2 - h) * k / w + sag * math.sin(math.pi * k / w))) for k in range(0, w + 1, 2)]
    for px, py in deck[::2]:
        L.line([(px, py), (px, py + 2)], "#5a4630")                         # the boards, end on
    L.line(deck, "#6a5438")
    L.line([(px, py - 8) for px, py in deck], "#4e4434")                     # the handrail
    for px, py in deck[3::6]:
        L.line([(px, py - 8), (px, py)], "#4e4434")


def f_basket(L, x, y, r):
    top = r.randint(20, 70)
    L.line([(x, 0), (x, top)], "#4e4434")
    L.poly([(x - 5, top), (x + 5, top), (x + 4, top + 8), (x - 4, top + 8)], "#3a2818")


def f_terrace(L, x, y, r):
    w = r.randint(200, 420)
    for k, ty in enumerate(sorted(r.sample((84, 96, 108, 120, 132), r.randint(2, 3)))):
        x0, x1 = x + k * r.randint(10, 40), x + w - k * r.randint(10, 50)
        L.rect(x0, ty, x1, H, PIT["far"])
        L.line([(x0, ty), (x1, ty)], PIT["far_rim"])
        for px in range(x0 + r.randint(0, 20), x1, r.randint(8, 22)):
            if r.random() < 0.5:
                L.rect(px, ty - 3, px + 2 + r.randint(0, 2), ty - 1, "#8a5ab8")


def f_grove(L, x, y, r):
    for i in range(r.randint(2, 5)):
        h, w = r.randint(10, 30), r.randint(5, 12)
        sx = x + i * r.randint(10, 22)
        L.rect(sx - 1, y - h, sx + 1, y + 2, "#3e3048")
        L.ell(sx - w, y - h - w // 2, sx + w, y - h + w // 3, "#3a2a52")


def f_stilthut(L, x, y, r):
    w = r.randint(14, 22)
    for k in (-w + 2, w - 2):
        L.line([(x + k, y + 2), (x + k, y - 14)], "#2a1c12")
    L.rect(x - w, y - 26, x + w, y - 14, "#2a2236")
    L.poly([(x - w - 3, y - 26), (x, y - 36), (x + w + 3, y - 26)], "#2a1c12")
    if r.random() < 0.5:
        L.rect(x - 3, y - 22, x + 1, y - 18, "#8a5ab8")


def f_ribs(L, x, y, r):
    n, d = r.randint(4, 8), r.choice((-1, 1))
    for i in range(n):
        rx = x + d * i * r.randint(11, 16)
        L.line([(rx, y + 4), (rx - 8, y - 24 - i % 3 * 4), (rx + 4, y - r.randint(44, 64))], "#5a4a44", 3)
    if r.random() < 0.6:
        L.line([(x - 6, y - 60), (x + d * n * 13, y - 64)], "#5a4a44", 4)


def f_bigskull(L, x, y, r):
    w = r.randint(16, 26)
    L.ell(x - w, y - w, x + w, y + w // 2, "#4a3e3a")
    L.ell(x - w // 2 - 4, y - w // 3, x - 2, y + 2, "#0a0608")
    L.ell(x + 2, y - w // 3, x + w // 2 + 4, y + 2, "#0a0608")


def f_hole(L, x, y, r):
    rr = r.randint(6, 18)
    L.ell(x - rr, y + 12 - rr, x + rr, y + 12 + rr, "#0a0608")


def f_tusks(L, x, y, r):
    for i in range(r.randint(1, 3)):
        sx = x + i * 16
        L.line([(sx, y + 2), (sx + r.randint(-4, 8), y - r.randint(14, 36))], "#6a5e52", 3)


def f_niches(L, x, y, r):
    for _ in range(r.randint(2, 6)):
        nx, ny = x + r.randint(0, 120), r.randint(max(78, y + 8), 128)
        L.ell(nx, ny, nx + 12, ny + 14, "#0e0a12")
        L.rect(nx, ny + 7, nx + 12, ny + 14, "#0e0a12")
        if r.random() < 0.7:
            L.ell(nx + 3, ny + 6, nx + 9, ny + 12, "#6a6258")


def f_tomb(L, x, y, r):
    w = r.randint(14, 24)
    L.ell(x - w, y + 6, x + w, y + 6 + w * 2, "#0e0a12")
    L.rect(x - w, y + 6 + w, x + w, H, "#0e0a12")
    L.rect(x - w + 4, H - 30, x + w - 4, H - 18, "#3a3430")


def f_bonepile(L, x, y, r):
    w = r.randint(14, 30)
    L.poly([(x - w, y + 2), (x, y - r.randint(6, 14)), (x + w, y + 2)], "#4a4440")
    for _ in range(4):
        bx = x + r.randint(-w + 4, w - 4)
        L.line([(bx, y), (bx + r.randint(-6, 6), y - r.randint(4, 10))], "#7a7068")


# near painters: on the mid ridge
def m_spire(L, x, y, r, c=None, rim=None):
    top = r.randint(40, 110)
    w = r.randint(8, 22)
    lean = r.randint(-6, 6)
    L.poly([(x - w, 150), (x - w // 3 + lean, top + 14), (x + lean, top), (x + w // 3 + lean, top + 18), (x + w, 150)], c or PIT["mid"])
    L.line([(x + lean, top), (x + w // 3 + lean, top + 18)], rim or PIT["mid_rim"])


def m_boulder(L, x, y, r):
    w, h = r.randint(10, 26), r.randint(8, 20)
    L.poly([(x - w, y + 4), (x - w + 4, y - h + 4), (x + r.randint(-4, 4), y - h), (x + w, y - h // 2), (x + w + 2, y + 4)], PIT["mid"])
    L.line([(x - w + 4, y - h + 4), (x, y - h)], PIT["mid_rim"])


def m_pillar(L, x, y, r):
    top = r.randint(70, 120)
    w = r.randint(4, 7)
    L.rect(x - w, top, x + w, 150, PIT["mid"])
    L.poly([(x - w, top), (x - w + 3, top - r.randint(3, 9)), (x + w, top + r.randint(-2, 4))], PIT["mid"])
    L.line([(x - w, top), (x - w, 150)], PIT["mid_rim"])


def m_chain(L, x, y, r):
    L.chain(x, 10, r.randint(40, 120), PIT["mid_rim"])


def m_leanto(L, x, y, r):
    w = r.randint(14, 26)
    L.poly([(x - w, 140), (x + r.randint(-4, 4), 140 - r.randint(22, 36)), (x + w // 2, 140)], "#2a2232")
    L.line([(x, 110), (x - 3, 100)], "#3a2818", 2)


def m_frame(L, x, y, r):
    w, top = r.randint(10, 20), r.randint(70, 96)
    drop = 0 if r.random() < 0.65 else r.randint(8, 18)                 # one post snapped: the cap slid down onto it
    L.rect(x - w, top, x - w + 4, 150, "#2a1c12")
    L.rect(x + w - 4, top + drop, x + w, 150, "#2a1c12")
    L.poly([(x - w - 4, top - 4), (x + w + 4, top - 4 + drop), (x + w + 4, top + drop), (x - w - 4, top)], "#3a2818")


def m_cap(L, x, y, r):
    h, w = r.randint(24, 64), r.randint(10, 28)
    L.rect(x - 2, 150 - h, x + 2, 150, "#3e3048")
    L.ell(x - w, 150 - h - w // 2, x + w, 150 - h + w // 3, "#2e2240")
    L.line([(x - w + 2, 150 - h - 2), (x + w - 2, 150 - h - 2)], "#5a3a80")


def lair_spire(L, x, y, r):
    m_spire(L, x, y, r, "#1a1018", "#4a2a38")
    L.line([(x, 20), (x, 20 + r.randint(10, 40))], "#6a5a50")


def bone_spire(L, x, y, r):
    m_spire(L, x, y, r, "#3a3430", "#6a6258")


CAVES = {
    # n: (sky top, sky bottom, shaft), far ridge (base, amp, colour, rim), far sights, how many; near ridge, near sights, how many
    1: (("#0d0a14", "#2a1f3d", [(150, 0), (196, 0), (240, H), (130, H)]), (100, 20, PIT["far"], PIT["far_rim"]),
        [f_rope, f_wreck, f_cage, f_ladder, f_heap], 16, (126, 14), [m_boulder, m_spire, m_chain], 14),
    2: (("#0e0a14", "#2c1f38", None), (104, 16, PIT["far"], PIT["far_rim"]),
        [f_stairs, f_arch, f_stumps, f_ruinwall], 11, (128, 12), [m_pillar, m_boulder, m_spire], 12),
    3: (("#0a0812", "#201830", None), (126, 10, PIT["far"], PIT["far_rim"]),
        [f_ropebridge, f_cage, f_rope, f_basket], 14, (132, 10), [m_spire, m_chain, m_boulder], 12),
    4: (("#0e0a10", "#262026", None), (70, 18, "#262230", "#363044"),
        [f_niches, f_tomb, f_bonepile], 12, (130, 10), [bone_spire, m_boulder], 12),
    5: (("#0d0a14", "#2e1f34", [(60, 0), (90, 0), (120, H), (40, H)]), (92, 14, PIT["far"], PIT["far_rim"]),
        [f_tunnel, f_tunnel_lit, f_post, f_wagon, f_heap], 10, (130, 10), [m_leanto, m_boulder, m_spire], 12),
    6: (("#0c0a12", "#262036", None), (110, 10, PIT["far"], PIT["far_rim"]),
        [f_scree, f_trestle, f_adit, f_crane], 10, (132, 8), [m_frame, m_boulder, m_spire], 12),
    8: (("#08060e", "#1c1628", None), (40, 18, PIT["far"], PIT["far_rim"]),
        [f_ledges, f_ropebridge, f_basket, f_rope], 18, (136, 8), [m_spire, m_boulder], 14),
    9: (("#0e0a16", "#2a1a3a", None), (76, 16, PIT["far"], PIT["far_rim"]),
        [f_terrace, f_grove, f_stilthut], 9, (134, 8), [m_cap, m_boulder, m_cap], 14),
    10: (("#120810", "#321a24", None), (104, 14, "#2a1a26", "#3e2634"),
         [f_ribs, f_bigskull, f_hole, f_tusks], 10, (130, 10), [lair_spire, m_boulder], 14),
}


def mix(a, b, t):
    a, b = hexc(a), hexc(b)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def column(L, x, top_y, bottom_y, w, c, rim):
    """A stalactite grown down onto a stalagmite: a pillar from the vault to the ground, pinched in the middle."""
    mid = (top_y + bottom_y) // 2
    L.poly([(x - w, top_y), (x + w, top_y), (x + w // 3, mid), (x + w, bottom_y), (x - w, bottom_y), (x - w // 3, mid)], c)
    L.line([(x + w, top_y), (x + w // 3, mid), (x + w, bottom_y)], rim)


def open_cave(n):
    """Composition, back to front: far peaks in the haze (open stretches show them), the vault and its hanging
    groups of teeth, the main ridge with heavy masses here and open low stretches there, the sights on it, two
    columns from vault to floor; then the near ridge rising into near masses, and its own groups of teeth."""
    (top, bot, shaft), (fb, fa, fc, frim), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    haze, haze_rim = mix(fc, bot, 0.5), mix(frim, bot, 0.45)
    f.ridge(n * 100 + 8, fb - 14, fa * 0.8, haze, haze_rim, step=3, rough=3, harm=(4, 9, 23, 47), masses=5, lift=46)
    hs = f.ridge(n * 100 + 1, fb + 6, fa, fc, frim, harm=(2, 6, 13, 31), masses=3, lift=50)
    scatter(f, n * 100 + 2, fn, fpool, hs)
    vault = mix(fc, "#000000", 0.4)
    f.ceiling(n * 100 + 10, vault, 10, 8)
    f.clusters(n * 100 + 3, vault, frim, y0=10)
    for x, rr in every(n * 100 + 11, 2, 300):
        if n not in (3, 8, 9):                                                # the chasm, the cliff and the fields stay open
            column(f, x, 12, hs[min(x, WW - 1)] + 8, rr.randint(8, 14), vault, frim)
    mc, mrim = ("#1a1018", "#4a2a38") if n == 10 else ("#1a1620", "#3a3444") if n == 4 else (PIT["mid"], PIT["mid_rim"])
    mh = m.ridge(n * 100 + 4, mb + 2, ma, mc, mrim, harm=(3, 8, 17, 37), masses=4, lift=44)
    m.ceiling(n * 100 + 6, mc, 5, 4)
    m.clusters(n * 100 + 5, mc, mrim, y0=4)
    scatter(m, n * 100 + 7, mn, mpool, mh)
    f.fills, m.fills = [fc, haze], [mc]
    return (top, bot, shaft), f, m


DEPTH_STEPS = ((12, .9), (26, .8), (42, .7), (60, .62))


def depth_shade(img, fills, win=60):
    """Volume, then depth in the big fills: the rock darkens downwards in broad dithered sweeps that follow the
    ridge's smoothed top, and its slopes facing the light (left) are lighter for 30 px, the far sides darker."""
    a = np.array(img)
    h, w = a.shape[:2]
    mask = np.zeros((h, w), bool)
    for c in fills:
        c = hexc(c)[:3]
        mask |= (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]) & (a[..., 3] > 0)
    top = np.where(mask.any(0), np.argmax(mask, 0), h).astype(float)
    sm = np.convolve(np.concatenate([top[-win:], top, top[:win]]), np.ones(win) / win, 'same')[win:-win]
    yy, xx = np.indices((h, w))
    d = yy - sm[None, :]
    body = (a[..., 3] > 0) & (d > -2)
    out = np.array(lighting.shade_flat(img, wrap=True)).astype(float)
    k = np.ones((h, w))
    for dd, f in DEPTH_STEPS:
        k = np.where((d >= dd) | (d >= dd - 3) & ((xx + yy) % 2 == 0), f, k)
    slope = np.roll(sm, -12) - np.roll(sm, 12)
    # Ramped, not switched at a threshold: a hard 1.14/1.0/0.86 switch cut the ridges into lighter and darker
    # columns with vertical edges, and a hard stop at 30 px drew a seam along the ridge.
    lit = np.clip(slope / 8, -1, 1) * 0.14
    fade = np.clip((30 - d) / 14, 0, 1) * (d >= 0)
    k = k * (1 + lit[None, :] * fade)
    out[..., :3] *= np.where(body, k, 1.0)[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def copy_floor(out):
    for f in sorted(glob.glob(os.path.join(BASE, "*.png"))):
        name = os.path.basename(f)
        if not (name[0] in "01234" and name[1] == "_") and not name.startswith(("mass_", "road_top")):   # the platform art is per cave (mass_styles.py)
            shutil.copyfile(f, os.path.join(out, name))


def floor_shot(shot, out):
    tile = Image.open(os.path.join(out, "ground_tile.png"))
    for x in range(0, LW, tile.width):
        shot.paste(tile, (x, 150))
    return shot


def main():
    shots = []
    for n in range(1, 11):
        out = os.path.join(BASE, f"cave{n}")
        os.makedirs(out, exist_ok=True)
        if n not in ROOMS:
            (top, bot, shaft), f_, m_ = open_cave(n)
            sky = sky_of(top, bot, shaft, n, "#8f6fd0")
            far = depth_shade(f_.img, f_.fills)
            mid = depth_shade(m_.img, m_.fills)
            sky.save(os.path.join(out, "0_sky.png"))
            far.save(os.path.join(out, "1_far.png"))
            mid.save(os.path.join(out, "2_mid.png"))
            copy_floor(out)
            shot = Image.new("RGBA", (LW, H))
            for i in range(3):
                shot.alpha_composite(sky, (i * W, 0))
            shot.alpha_composite(far.crop((0, 0, LW, H)))
            shot.alpha_composite(mid.crop((0, 0, LW, H)))
            shots.append(floor_shot(shot, out))
            continue
        hr.K = SCALES[n]
        n_of = -(-3400 // hr.X(LW))
        fars, mids = [], []
        for hr.VAR in range(n_of):
            sky_c, far, mid = globals()[f"cave{n}"]()
            fars.append(far)
            mids.append(mid)
        hr.VAR = 0

        def join(parts):
            img = Image.new("RGBA", (parts[0].img.width * len(parts), H + hr.EX))
            for i, part in enumerate(parts):
                img.paste(part.img, (i * parts[0].img.width, 0))
            return img

        far = dim_up(crisp(lighting.shade_flat(join(fars), wrap=True)), hr.Y(0) - 5)
        mid = crisp(lighting.shade_flat(join(mids), wrap=True))
        sky = Image.new("RGBA", (W, H), BLACK)
        bands(sky, hexc(sky_c[0]), hexc(sky_c[1]), 0, H, 7)
        sky.save(os.path.join(out, "0_sky.png"))
        far.save(os.path.join(out, "1_far.png"))
        mid.save(os.path.join(out, "2_mid.png"))
        copy_floor(out)
        shot = Image.new("RGBA", (LW, H))
        for i in range(3):
            shot.alpha_composite(sky, (i * W, 0))
        shot.paste(far, (0, -hr.EX), far)
        shot.paste(mid, (0, -hr.EX), mid)
        shots.append(floor_shot(shot, out))
    sheet = Image.new("RGB", (LW * 2 + 10, (H + 8) * 5))
    for i, s in enumerate(shots):
        sheet.paste(s.convert("RGB"), ((i % 2) * (LW + 10), i // 2 * (H + 8)))
    sheet.save(os.path.join(ROOT, "Art", "Previews", "pit_rooms.png"))


if __name__ == "__main__":
    main()
