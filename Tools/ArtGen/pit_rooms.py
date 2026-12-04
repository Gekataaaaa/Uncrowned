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
from PIL import Image, ImageDraw
import lighting
import halls_rooms as hr
from halls_rooms import Layer, CLEAR, LW, crisp, dim_up
from pixel import hexc
from world import W, H, BLACK, bands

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
    for y, off in ((-40, 0), (54, 22)):
        f.r(0, y + 62, LW, y + 68, "#463e50")                                  # the walkway in front of the cells
        for i, x in enumerate(range(20 + off, LW - 40, 70)):
            f.arch(x + 20, 34, y, y + 62, "#120e16")
            for b in range(x + 8, x + 34, 6):
                f.l([(b, y + 10), (b, y + 62)], "#3e3e4a", 1)
            if (i + hr.VAR) % 5 == 2 and y > 0:
                f.e(x + 12, y + 40, x + 28, y + 60, "#5a3620")                 # a candle inside
    teeth(f, "#1c1824", 7, n=18, long=30)
    m = Layer()
    floor_band(m, "#1c1824")
    for x in hr.spots((60, 300, 560, 820), 30):                               # iron stanchions of the gallery
        m.r(x - 4, -60, x + 4, 150, "#34343e")
        m.r(x - 10, 140, x + 10, 150, "#3e3e48")
    m.r(0, -66, LW, -58, "#34343e")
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


def main():
    shots = []
    for n in range(1, 11):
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
        out = os.path.join(BASE, f"cave{n}")
        os.makedirs(out, exist_ok=True)
        sky.save(os.path.join(out, "0_sky.png"))
        far.save(os.path.join(out, "1_far.png"))
        mid.save(os.path.join(out, "2_mid.png"))
        for f in sorted(glob.glob(os.path.join(BASE, "*.png"))):
            name = os.path.basename(f)
            if not (name[0] in "01234" and name[1] == "_"):
                shutil.copyfile(f, os.path.join(out, name))
        shot = Image.new("RGBA", (LW, H))
        for i in range(3):
            shot.alpha_composite(sky, (i * W, 0))
        shot.paste(far, (0, -hr.EX), far)
        shot.paste(mid, (0, -hr.EX), mid)
        tile = Image.open(os.path.join(out, "ground_tile.png"))
        for x in range(0, LW, tile.width):
            shot.paste(tile, (x, 150))
        shots.append(shot)
    sheet = Image.new("RGB", (LW * 2 + 10, (H + 8) * 5))
    for i, s in enumerate(shots):
        sheet.paste(s.convert("RGB"), ((i % 2) * (LW + 10), i // 2 * (H + 8)))
    sheet.save(os.path.join(ROOT, "Art", "Previews", "pit_rooms.png"))


if __name__ == "__main__":
    main()
