"""
The Weeping Hollows (1-2), ten open caverns in the old 1-2 backdrop's look (world.cave_layers with HOLLOWS): teal
ridges with a lit rim, wet vaults, faces in the rock that weep. Built on the Pit's open kit (pit_rooms.Open, scatter,
depth_shade): every location its own skyline and its own pool of sights, never the same sight twice running, nothing
in the air - falls start in the vault, ropes and silk hang from it, the rest stands on the ridge.

Reads  Assets/Resources/Art/Backgrounds/1-2_WeepingHollows/*.png (floor, ledges, tufts)
Writes Assets/Resources/Art/Backgrounds/1-2_WeepingHollows/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/hollows_rooms.png.
Run:  python Tools/ArtGen/hollows_rooms.py
"""
import glob
import math
import os
import random
import shutil
from PIL import Image, ImageDraw
import pit_rooms as pr
from pit_rooms import Open, every, scatter, mix, column, depth_shade, WW
from halls_rooms import LW
from pixel import hexc
from world import W, H, BLACK, bands, soft_shaft

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "1-2_WeepingHollows")
HC = dict(far="#10222e", far_rim="#1e3c4c", mid="#0a141c", mid_rim="#2b5568")
WATER, SHEEN, FOAM = "#123444", "#3f8aa0", "#7fd0e0"
WOOD, WOOD_D = "#2e2a20", "#1e1a14"
STONE, STONE_RIM = "#1c3440", "#2e5060"
TEAR = "#4fa6b8"
WARM = "#c08a3a"


# far painters: (layer, x, ground y at x, rng)
def f_face(L, x, y, r):
    """A face worn into the rock, weeping: a boss of stone on the ridge, two dark eyes, two wet streaks to the ground."""
    w = r.randint(9, 15)
    top = y - r.randint(14, 30)
    L.poly([(x - w - 6, y + 2), (x - w, top + w), (x - w // 2, top), (x + w // 2, top), (x + w, top + w), (x + w + 6, y + 2)], HC["far"])
    L.ell(x - w, top - 2, x + w, top + w * 2, HC["far_rim"])
    L.ell(x - w + 2, top, x + w - 1, top + w * 2 - 1, HC["far"])
    ey = top + w * 2 // 3
    for ex in (x - w // 2, x + w // 2 - 2):
        L.rect(ex - 1, ey, ex + 2, ey + 2, "#07101a")
        L.line([(ex, ey + 3), (ex, y + 2)], TEAR)
    L.line([(x - w // 3, ey + w // 2 + 3), (x + w // 3, ey + w // 2 + 3)], "#07101a")


def f_fall(L, x, y, r):
    """A thin fall out of the vault down to the ridge, foam where it lands."""
    w = r.randint(1, 3)
    L.rect(x - w, 10, x + w, y, mix(WATER, SHEEN, 0.5))
    L.line([(x - w, 10), (x - w, y)], SHEEN)
    if w > 1:
        L.line([(x + w // 2, 14), (x + w // 2, y - 4)], FOAM)
    L.ell(x - w - 5, y - 3, x + w + 5, y + 3, FOAM)
    L.ell(x - w - 3, y - 2, x + w + 3, y + 2, SHEEN)


def f_pool(L, x, y, r):
    """Still water in a dip of the ridge: a flat sheet, a lighter line where it meets the dark."""
    w = r.randint(24, 60)
    L.ell(x - w, y - 2, x + w, y + 10, WATER)
    L.line([(x - w + 6, y + 1), (x + w - 6, y + 1)], SHEEN)
    for _ in range(2):
        px = x + r.randint(-w // 2, w // 2)
        L.line([(px - 3, y + 4), (px + 3, y + 4)], mix(WATER, SHEEN, 0.5))


def f_statue(L, x, y, r):
    """A hooded mourner, far off: a grey shape bent over, on a block."""
    h = r.randint(16, 26)
    L.rect(x - 6, y - 4, x + 6, y + 2, STONE)
    L.poly([(x - 5, y - 4), (x - 4, y - h + 6), (x, y - h), (x + 4, y - h + 5), (x + 6, y - 4)], STONE)
    L.line([(x, y - h), (x + 4, y - h + 5)], STONE_RIM)
    L.line([(x + 2, y - h + 7), (x + 2, y - 4)], TEAR)




def f_boardwalk(L, x, y, r):
    """Planks on stakes over the wet, a broken board or two."""
    w, h = r.randint(40, 90), r.randint(6, 12)
    gap = r.randint(1, w // 10 - 1) if r.random() < 0.5 else -1
    for i, px in enumerate(range(x, x + w, 10)):
        L.line([(px, y - h), (px + r.randint(-1, 1), y + 3)], WOOD_D, 2)
        if i != gap:
            L.line([(px, y - h), (px + 10, y - h)], WOOD, 2)




def f_candles(L, x, y, r):
    """Mourners' candles in a hollow of the rock: a dark niche, a few warm points."""
    w = r.randint(8, 14)
    ny = y - r.randint(8, 18)
    L.ell(x - w, ny - w, x + w, ny + w, "#07101a")
    L.rect(x - w, ny, x + w, y + 2, "#07101a")
    for k in range(r.randint(2, 4)):
        cx = x - w + 3 + k * r.randint(3, 6)
        if cx < x + w - 2:
            L.rect(cx, y - 3, cx, y, "#8a8070")
            L.d.point((cx, y - 4), fill=hexc(WARM))












def f_lamp(L, x, y, r):
    """A fisher's lamp on a pole, a warm point in the blue."""
    h = r.randint(20, 34)
    L.line([(x, y + 2), (x, y - h)], WOOD, 2)
    L.line([(x, y - h + 2), (x + 6, y - h + 2)], WOOD)
    L.rect(x + 5, y - h + 3, x + 7, y - h + 6, WARM)




def f_roots(L, x, y, r):
    """An overhang of the bank, roots hanging out of its underside."""
    w, oy = r.randint(20, 40), y - r.randint(16, 30)
    L.poly([(x - w, y + 2), (x - w, oy), (x + w, oy - 2), (x + w + 4, oy + 4), (x + w // 3, oy + 8), (x, y + 2)], HC["far"])
    L.line([(x - w, oy), (x + w, oy - 2)], HC["far_rim"])
    for k in range(x - w // 3, x + w, 5):
        if r.random() < 0.7:
            L.line([(k, oy + 4), (k + r.randint(-3, 3), oy + 4 + r.randint(5, 14))], "#2a3a30")


def f_marker(L, x, y, r):
    """A standing stone, the waterline marked on it in old cuts."""
    h = r.randint(14, 28)
    L.poly([(x - 4, y + 2), (x - 3, y - h), (x + 2, y - h - 2), (x + 4, y + 2)], STONE)
    for k in range(y - h + 4, y, 5):
        L.line([(x - 2, k), (x + 1, k)], HC["far"])


def f_weir(L, x, y, r):
    """A stepped weir: stone ledges, water sheeting over each one."""
    n, d = r.randint(2, 4), r.choice((-1, 1))
    for i in range(n):
        sx = x + d * i * 14
        top = y - 6 - i * 6
        L.rect(min(sx, sx + d * 14), top, max(sx, sx + d * 14), y + 2, STONE)
        L.line([(sx, top), (sx + d * 14, top)], FOAM)
        L.line([(sx, top + 1), (sx, y)], SHEEN)










def f_web(L, x, y, r):
    """A great web strung from the vault to the ridge: anchor threads, then the spiral between them."""
    cx, cy = x, r.randint(40, max(42, y - 30))
    anchors = [(x - r.randint(30, 60), 6), (x + r.randint(30, 60), 6), (x - r.randint(20, 50), y), (x + r.randint(20, 50), y)]
    silk = "#5e7a86"
    for a in anchors:
        L.line([a, (cx, cy)], silk)
    for k in range(6):
        a = k * math.pi / 3 + 0.3
        L.line([(cx, cy), (cx + int(26 * math.cos(a)), cy + int(26 * math.sin(a)))], silk)
    for rr in (6, 12, 18, 24):
        L.d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=hexc(mix(silk, HC["far"], 0.3)))


def f_cocoon(L, x, y, r):
    """Something wrapped and hung from the vault on a thread."""
    top = r.randint(20, 60)
    L.line([(x, 0), (x, top)], "#5e7a86")
    w, h = r.randint(3, 6), r.randint(12, 20)
    L.ell(x - w, top, x + w, top + h, "#4a5a62")
    L.line([(x - w + 1, top + h // 3), (x + w - 1, top + h // 3 + 2)], "#5e7a86")


def f_eggs(L, x, y, r):
    """A clutch of pale eggs in silk on the ridge."""
    w = r.randint(10, 18)
    L.ell(x - w, y - 6, x + w, y + 4, "#5e7a86")
    for _ in range(r.randint(3, 6)):
        ex = x + r.randint(-w + 4, w - 4)
        L.ell(ex - 3, y - 8, ex + 3, y - 2, "#5a6a70")


def f_crystals(L, x, y, r):
    """A clutch of turquoise crystal grown out of the ridge."""
    for i in range(r.randint(3, 6)):
        cx, h, w = x + i * r.randint(4, 8), r.randint(6, 22), r.randint(2, 4)
        lean = r.randint(-4, 4)
        L.poly([(cx - w, y + 2), (cx + lean, y - h), (cx + w, y + 2)], "#2a8a92")
        L.line([(cx + lean, y - h), (cx + w, y + 2)], "#6fd8dc")


def f_vein(L, x, y, r):
    """A seam of crystal in the face of the ridge, a faint line of light."""
    pts, px, py = [], x, y + r.randint(8, 20)
    for _ in range(r.randint(5, 9)):
        pts.append((px, py))
        px, py = px + r.randint(8, 16), py + r.randint(-5, 5)
    L.line(pts, "#2a8a92", 2)
    L.line(pts, "#6fd8dc")


def f_petrified(L, x, y, r):
    """Far off, people turned to stone where they sat: hunched shapes, one or three."""
    for i in range(r.choice((1, 2, 3))):
        px = x + i * r.randint(10, 16)
        h = r.randint(8, 12)
        L.ell(px - 5, y - h, px + 5, y + 2, STONE)
        L.ell(px - 3, y - h - 5, px + 3, y - h + 1, STONE)
        if r.random() < 0.5:
            L.line([(px + 3, y - h), (px + 5, y - h - 6)], "#6fd8dc")


def f_cairns(L, x, y, r):
    """Piles of stones, one stone on another, left by those who mourned."""
    for i in range(r.randint(2, 4)):
        px, sy = x + i * r.randint(10, 18), y + 2
        for k in range(r.randint(2, 5)):
            w = 5 - k
            L.ell(px - w, sy - 4, px + w, sy, STONE)
            sy -= 3


def f_sink(L, x, y, r):
    """A hole in the floor, black, a rope down into it from the vault."""
    w = r.randint(14, 24)
    L.ell(x - w, y - 2, x + w, y + 6, "#04080c")
    L.line([(x - w, y), (x + w, y)], STONE_RIM)
    L.line([(x + r.randint(-4, 4), 0), (x, y + 2)], "#4e4434")


def f_islet(L, x, y, r):
    """A flooded floor: a sheet of water, humps of rock out of it, crystal on one."""
    w = r.randint(60, 120)
    L.rect(x - 8, y - 1, x + w, y + 8, WATER)
    L.line([(x - 8, y - 1), (x + w, y - 1)], SHEEN)
    for i in range(r.randint(2, 4)):
        ix, iw = x + r.randint(0, w - 10), r.randint(6, 14)
        L.ell(ix - iw, y - 6, ix + iw, y + 3, HC["far"])
        L.line([(ix - iw + 2, y - 5), (ix, y - 6)], HC["far_rim"])
        if r.random() < 0.4:
            f_crystals(L, ix - 4, y - 4, r)


# near painters: on the mid ridge
def m_spire(L, x, y, r):
    pr.m_spire(L, x, y, r, HC["mid"], HC["mid_rim"])


def m_drip(L, x, y, r):
    """A stalagmite with water running down its lit side."""
    pr.m_spire(L, x, y, r, HC["mid"], HC["mid_rim"])
    L.line([(x + 2, 100), (x + 3, 150)], mix(TEAR, HC["mid"], 0.4))


def m_boulder(L, x, y, r):
    w, h = r.randint(10, 26), r.randint(8, 20)
    L.poly([(x - w, y + 4), (x - w + 4, y - h + 4), (x + r.randint(-4, 4), y - h), (x + w, y - h // 2), (x + w + 2, y + 4)], HC["mid"])
    L.line([(x - w + 4, y - h + 4), (x, y - h)], HC["mid_rim"])
    L.line([(x - w - 2, y + 3), (x + w + 4, y + 3)], mix(SHEEN, HC["mid"], 0.5))




def m_crystal(L, x, y, r):
    """A great crystal near by, dark in the shadow, one edge catching the light."""
    h, w, lean = r.randint(30, 80), r.randint(5, 10), r.randint(-10, 10)
    L.poly([(x - w, 150), (x - w + lean, 150 - h + w), (x + lean, 150 - h), (x + w + lean, 150 - h + w), (x + w, 150)], "#0e2a30")
    L.line([(x + lean, 150 - h), (x + w + lean, 150 - h + w), (x + w, 150)], "#3a9aa0")
    if r.random() < 0.5:
        w2 = w // 2 + 1
        L.poly([(x + w, 150), (x + w + 6, 150 - h // 2), (x + w + w2 + 4, 150)], "#0e2a30")


def m_caps(L, x, y, r):
    """Tall pale caps, the tear mushrooms, dark against the far wall."""
    for i in range(r.randint(2, 4)):
        h, w = r.randint(14, 40), r.randint(6, 14)
        cx = x + i * r.randint(10, 18)
        L.rect(cx - 1, 150 - h, cx + 1, 150, "#1a3034")
        L.ell(cx - w, 150 - h - w // 2, cx + w, 150 - h + w // 3, "#1e3a40")
        L.line([(cx - w + 2, 150 - h - w // 2 + 1), (cx + w - 2, 150 - h - w // 2 + 1)], "#4a8a90")


def m_silk(L, x, y, r):
    """Silk hanging in sheets from the vault to the ridge, torn."""
    for k in range(r.randint(2, 4)):
        sx = x + k * r.randint(4, 8)
        L.line([(sx, 6), (sx + r.randint(-6, 6), 150)], "#2a3a42")


def lair_spire(L, x, y, r):
    pr.m_spire(L, x, y, r, "#0c1218", "#3a4e58")
    L.line([(x - 6, 0), (x, 30 + r.randint(30, 70))], "#3a4e58")   # the strand hangs from the vault, not from the air


CAVES = {
    # n: (sky top, sky bottom, shaft), far ridge (base, amp, colour, rim), far sights, how many; near ridge, near sights, how many
    1: (("#070d14", "#163240", [(150, 0), (196, 0), (240, H), (130, H)]), (100, 18, HC["far"], HC["far_rim"]),
        [f_face, f_pool, f_fall, f_crystals], 14, (126, 12), [m_drip, m_boulder, m_crystal], 13),
    2: (("#060c12", "#14303a", None), (108, 12, HC["far"], HC["far_rim"]),
        [f_boardwalk, f_fall, f_pool, f_vein], 13, (130, 10), [m_spire, m_boulder, m_drip], 12),
    3: (("#080c14", "#1a2e3e", [(210, 0), (240, 0), (270, H), (180, H)]), (86, 20, "#12222e", "#22404e"),
        [f_cairns, f_candles, f_face, f_petrified], 12, (130, 10), [m_spire, m_caps, m_boulder], 12),
    4: (("#05090e", "#102630", None), (96, 14, HC["far"], HC["far_rim"]),
        [f_sink, f_fall, f_face, f_vein], 11, (128, 10), [m_drip, m_boulder, m_crystal], 12),
    5: (("#070d14", "#182e3a", None), (110, 10, HC["far"], HC["far_rim"]),
        [f_lamp, f_boardwalk, f_cairns, f_pool, f_crystals], 13, (132, 8), [m_caps, m_boulder, m_spire], 13),
    6: (("#060b12", "#14303e", None), (90, 22, HC["far"], HC["far_rim"]),
        [f_roots, f_marker, f_fall, f_crystals], 12, (130, 12), [m_spire, m_caps, m_boulder], 12),
    7: (("#070c12", "#16303a", [(80, 0), (110, 0), (140, H), (60, H)]), (100, 14, HC["far"], HC["far_rim"]),
        [f_weir, f_vein, f_statue, f_fall], 11, (130, 10), [m_drip, m_crystal, m_boulder], 12),
    8: (("#05090e", "#12283a", None), (118, 8, "#0e1e2a", "#1c3848"),
        [f_islet, f_marker, f_crystals, f_fall], 11, (134, 8), [m_crystal, m_boulder, m_caps], 14),
    9: (("#070b12", "#18283a", None), (104, 14, HC["far"], HC["far_rim"]),
        [f_petrified, f_cocoon, f_statue, f_pool, f_face], 12, (132, 10), [m_caps, m_spire, m_silk], 13),
    10: (("#05080c", "#121e28", None), (98, 16, "#0c1820", "#1c3440"),
         [f_web, f_cocoon, f_eggs, f_face], 11, (130, 10), [lair_spire, m_silk, m_boulder], 13),
}


def open_hollow(n):
    """Same composition as the Pit's open caves: haze peaks, the vault and its teeth, the main ridge with its masses
    and sights, columns where the place is closed in, then the near ridge and its own teeth and sights."""
    (top, bot, shaft), (fb, fa, fc, frim), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    haze, haze_rim = mix(fc, bot, 0.5), mix(frim, bot, 0.45)
    f.ridge(n * 100 + 28, fb - 14, fa * 0.8, haze, haze_rim, step=3, rough=3, harm=(4, 9, 23, 47), masses=5, lift=46)
    hs = f.ridge(n * 100 + 21, fb + 6, fa, fc, frim, harm=(2, 6, 13, 31), masses=3, lift=50)
    vault = mix(fc, "#000000", 0.4)
    f.ceiling(n * 100 + 30, vault, 10, 8)
    f.clusters(n * 100 + 23, vault, frim, y0=10)
    scatter(f, n * 100 + 22, fn, fpool, hs)                                  # after the vault: falls start out of it
    for x, rr in every(n * 100 + 31, 2, 300):
        if n in (1, 4, 7, 10):                                                # the closed-in ones; the floods stay open
            column(f, x, 12, hs[min(x, WW - 1)] + 8, rr.randint(8, 14), vault, frim)
    mc, mrim = ("#0c1218", "#3a4e58") if n == 10 else (HC["mid"], HC["mid_rim"])
    mh = m.ridge(n * 100 + 24, mb + 2, ma, mc, mrim, harm=(3, 8, 17, 37), masses=4, lift=44)
    m.ceiling(n * 100 + 26, mc, 5, 4)
    m.clusters(n * 100 + 25, mc, mrim, y0=4)
    scatter(m, n * 100 + 27, mn, mpool, mh)
    f.fills, m.fills = [fc, haze], [mc]
    return (top, bot, shaft), f, m


def sky_of(top, bot, shaft, seed):
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(bot), 0, H, 7)
    if shaft:
        soft_shaft(sky, shaft, hexc("#bfefff"), 18)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    for _ in range(40):
        d.point((r.randint(0, W - 1), r.randint(0, 140)), fill=hexc("#6fc2d6"))
    return sky


def copy_floor(out):
    for f in sorted(glob.glob(os.path.join(BASE, "*.png"))):
        name = os.path.basename(f)
        if not (name[0] in "01234" and name[1] == "_") and not name.startswith(("mass_", "road_top")):   # the platform art is per cave (mass_styles.py)
            shutil.copyfile(f, os.path.join(out, name))


def main():
    shots = []
    for n in range(1, 11):
        out = os.path.join(BASE, f"cave{n}")
        os.makedirs(out, exist_ok=True)
        (top, bot, shaft), f_, m_ = open_hollow(n)
        sky = sky_of(top, bot, shaft, n)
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
        tile = Image.open(os.path.join(out, "ground_tile.png"))
        for x in range(0, LW, tile.width):
            shot.paste(tile, (x, 150))
        shots.append(shot)
    sheet = Image.new("RGB", (LW * 2 + 10, (H + 8) * 5))
    for i, s in enumerate(shots):
        sheet.paste(s.convert("RGB"), ((i % 2) * (LW + 10), i // 2 * (H + 8)))
    sheet.save(os.path.join(ROOT, "Art", "Previews", "hollows_rooms.png"))


if __name__ == "__main__":
    main()
