"""
The Shattered March (2-2), ten backdrops in the old 2-2 look (act2.march_layers): dusk on the old border, the sky
going from violet to a low rose glow, long clouds; forts fallen twenty years ago on every hill, towers broken at the
top, curtain walls with their breaches, palisades gone to stakes, dead trees with crows on them; close by, stakes
and fallen wall. Built on the open kit (pit_rooms.Open, scatter, depth_shade) under the sky, as ashen_rooms: no
vault, every sight stands on the hill tops.

Reads  Assets/Resources/Art/Backgrounds/2-2_ShatteredMarch/*.png (floor, ledges, tufts)
Writes Assets/Resources/Art/Backgrounds/2-2_ShatteredMarch/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/march_rooms.png.
Run:  python Tools/ArtGen/march_rooms.py
"""
import glob
import math
import os
import random
import shutil
from PIL import Image, ImageDraw
import pit_rooms as pr
from pit_rooms import Open, scatter, mix, depth_shade
from halls_rooms import LW
from ashen_rooms import tree
from pixel import hexc
from world import W, H, BLACK, bands, glow as world_glow

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "2-2_ShatteredMarch")
MC = dict(far="#3a3046", far_rim="#4e4058", mid="#221c28", mid_rim="#3a3040")
FORT, FORT_LIT = "#2e2838", "#4e4058"
SLIT = "#141018"
STAKE = "#2e2228"
AZURE, CRIMSON = "#4a5470", "#4e2630"
GHOST = "#9fe0e8"


def crenels(L, x0, x1, y, col, gap=None):
    """Battlements along a wall top, some merlons knocked off."""
    r = random.Random(x0 * 7 + y)
    for x in range(x0, x1 - 3, 7):
        if gap and gap[0] <= x <= gap[1] or r.random() < 0.2:
            continue
        L.rect(x, y - 4, x + 3, y, col)


def broken_top(L, x0, x1, y, col, r):
    """A tower's top broken off ragged."""
    pts = [(x0, y + 6)]
    for x in range(x0, x1 + 1, 3):
        pts.append((x, y + r.randint(-4, 6)))
    pts.append((x1, y + 6))
    L.poly(pts, col)


# far painters: (layer, x, hill top at x, rng)
def f_fort(L, x, y, r):
    """A fort on the hill: a keep with its top broken, a curtain wall to a corner tower, a breach in it."""
    kw, kh = r.randint(10, 16), r.randint(40, 70)
    L.rect(x - kw, y - kh, x + kw, y + 2, FORT)
    broken_top(L, x - kw, x + kw, y - kh, FORT, r)
    L.line([(x - kw, y - kh + 4), (x - kw, y)], FORT_LIT)
    for sy in range(y - kh + 10, y - 8, 14):
        L.rect(x - 1, sy, x, sy + 4, SLIT)
    ww = r.randint(30, 60)
    wh = r.randint(16, 26)
    bx = x + kw + r.randint(8, ww - 12)
    L.rect(x + kw, y - wh, x + kw + ww, y + 2, FORT)
    crenels(L, x + kw, x + kw + ww, y - wh, FORT, gap=(bx - 4, bx + 6))
    L.poly([(bx - 4, y - wh), (bx, y - wh // 3), (bx + 6, y - wh // 2), (bx + 8, y - wh)], mix(MC["far"], "#000000", 0.3))
    tw = r.randint(6, 9)
    th = wh + r.randint(8, 18)
    L.rect(x + kw + ww - tw, y - th, x + kw + ww + tw, y + 2, FORT)
    crenels(L, x + kw + ww - tw, x + kw + ww + tw + 3, y - th, FORT)


def f_tower(L, x, y, r):
    """A lone watchtower, its top fallen in, one window still showing the sky through it."""
    w, h = r.randint(6, 10), r.randint(36, 64)
    L.rect(x - w, y - h, x + w, y + 2, FORT)
    broken_top(L, x - w, x + w, y - h, FORT, r)
    L.line([(x - w, y - h + 5), (x - w, y)], FORT_LIT)
    L.rect(x - 1, y - h + 12, x + 1, y - h + 17, SLIT)


def f_wall(L, x, y, r):
    """A stretch of the border wall along the hill, battlements on it, a breach torn in it."""
    ln, h = r.randint(50, 110), r.randint(14, 22)
    bx = x + r.randint(10, ln - 20)
    L.rect(x, y - h, x + ln, y + 2, FORT)
    crenels(L, x, x + ln, y - h, FORT, gap=(bx - 6, bx + 14))
    L.poly([(bx - 6, y - h), (bx - 2, y - 2), (bx + 10, y - 3), (bx + 14, y - h)], mix(MC["far"], "#000000", 0.3))


def f_palisade(L, x, y, r):
    """A palisade along the hill gone to stakes: some still standing, many broken short, gaps where it burnt."""
    for k in range(r.randint(12, 26)):
        sx = x + k * 4
        if r.random() < 0.15:
            continue
        h = r.randint(4, 14) if r.random() < 0.7 else r.randint(1, 4)
        L.poly([(sx, y + 2), (sx, y - h + 1), (sx + 1, y - h - 1), (sx + 2, y - h + 1), (sx + 2, y + 2)], STAKE)


def f_trees(L, x, y, r):
    """A few dead trees on the hill, crows sitting in one of them."""
    for i in range(r.randint(1, 3)):
        tree(L, x + i * r.randint(14, 24), y + 2, r.randint(30, 70), r.randint(2, 3), r, col=FORT, rim=FORT_LIT)
    for k in range(r.randint(2, 4)):
        cx, cy = x + r.randint(-8, 8), y - r.randint(26, 40)
        L.d.point([(cx, cy), (cx + 1, cy), (cx + 1, cy - 1)], fill=hexc("#141018"))


def f_banner(L, x, y, r):
    """A banner pole still standing on the hill, the azure gone grey and torn to strips."""
    h = r.randint(36, 56)
    L.rect(x, y - h, x + 1, y + 2, FORT)
    ln = r.randint(14, 22)
    pts = [(x + 2, y - h + 1), (x + 12, y - h + 1)]
    for k in range(4):
        pts.append((x + 12 - k * 3, y - h + ln - (k % 2) * 6))
    pts.append((x + 2, y - h + ln))
    L.poly(pts, AZURE)


def f_camp(L, x, y, r):
    """The dead garrison's camp on the slope: tents in a row, a cold blue fire among them."""
    for i in range(r.randint(2, 4)):
        tx = x + i * 18
        L.poly([(tx - 7, y + 2), (tx, y - 10), (tx + 7, y + 2)], AZURE if i % 2 else FORT)
    L.d.point([(x + 9, y - 1), (x + 9, y - 2), (x + 10, y - 1)], fill=hexc(GHOST))


def f_graves(L, x, y, r):
    """The wardens' graves on the hill, a sword in each."""
    for k in range(r.randint(5, 10)):
        gx = x + k * r.randint(5, 8)
        L.rect(gx, y - 7, gx + 1, y + 2, FORT_LIT)
        L.rect(gx - 2, y - 5, gx + 3, y - 4, FORT_LIT)


def f_siege(L, x, y, r):
    """The frame of a besiegers' engine left on the hill below the fort it failed to take."""
    L.line([(x - 12, y + 2), (x, y - 22)], FORT, 2)
    L.line([(x + 12, y + 2), (x, y - 22)], FORT, 2)
    L.line([(x - 4, y - 16), (x + 24, y - 34)], FORT, 2)
    L.line([(x - 4, y - 16), (x - 12, y - 6)], FORT, 2)


# near painters: on the near ground
def m_stakes(L, x, y, r):
    """The near palisade: tall broken stakes, sharpened tops, a rail across some."""
    for k in range(r.randint(4, 9)):
        sx = x + k * r.randint(6, 9)
        h = r.randint(14, 44)
        L.poly([(sx, H), (sx, y - h + 3), (sx + 2, y - h), (sx + 4, y - h + 3), (sx + 4, H)], STAKE)   # driven in down to the bottom: the ground is only measured at x, and it slopes
        L.line([(sx, y + 2), (sx, y - h + 3)], MC["mid_rim"])


def m_ruin(L, x, y, r):
    """A near piece of fallen wall, its battlements still on it."""
    w, h = r.randint(16, 30), r.randint(30, 60)
    L.rect(x, y - h, x + w, y + 4, MC["mid"])
    crenels(L, x, x + w + 3, y - h, MC["mid"])
    L.line([(x, y - h), (x, y)], MC["mid_rim"])


def m_tree(L, x, y, r):
    tree(L, x, y + 4, r.randint(60, 120), r.randint(4, 6), r, col=MC["mid"], rim=MC["mid_rim"])


def m_rock(L, x, y, r):
    w, h = r.randint(10, 22), r.randint(8, 16)
    L.poly([(x - w, y + 4), (x - w + 4, y - h + 4), (x, y - h), (x + w, y - h // 2), (x + w + 2, y + 4)], MC["mid"])
    L.line([(x - w + 4, y - h + 4), (x, y - h)], MC["mid_rim"])


CAVES = {
    # n: (sky top, glow), hills (base, amp), far sights, how many; near ground, near sights, how many
    1: (("#1a1628", "#9a5a52"), (108, 14), [f_fort, f_palisade, f_trees, f_banner, f_tower], 30, (140, 6), [m_stakes, m_rock, m_tree], 20),
    2: (("#1a1628", "#8e5450"), (114, 10), [f_wall, f_palisade, f_fort, f_trees], 30, (140, 6), [m_stakes, m_ruin, m_rock], 20),
    3: (("#181428", "#9a5a52"), (110, 12), [f_palisade, f_tower, f_palisade, f_trees, f_fort], 30, (138, 8), [m_stakes, m_stakes, m_tree], 21),
    4: (("#1a1628", "#a06050"), (116, 12), [f_siege, f_fort, f_wall, f_palisade], 30, (140, 6), [m_rock, m_stakes, m_ruin], 20),
    5: (("#16142a", "#8a5056"), (112, 10), [f_camp, f_fort, f_banner, f_trees, f_palisade], 30, (140, 6), [m_tree, m_stakes, m_rock], 20),
    6: (("#181628", "#8a5a5a"), (110, 14), [f_graves, f_tower, f_trees, f_graves, f_banner], 30, (138, 8), [m_tree, m_rock, m_stakes], 20),
    7: (("#1a1628", "#9a6052"), (106, 16), [f_trees, f_fort, f_palisade, f_trees], 30, (138, 8), [m_tree, m_tree, m_rock], 21),
    8: (("#1a1628", "#a0604e"), (104, 12), [f_fort, f_wall, f_tower, f_banner], 30, (140, 6), [m_ruin, m_stakes, m_rock], 20),
    9: (("#1c1628", "#a8644e"), (100, 10), [f_wall, f_fort, f_wall, f_tower, f_siege], 30, (140, 6), [m_ruin, m_ruin, m_stakes], 21),
    10: (("#1e1628", "#b0684c"), (104, 12), [f_fort, f_banner, f_camp, f_wall, f_palisade], 30, (140, 6), [m_stakes, m_ruin, m_tree], 21),
}


def open_march(n):
    """Far hills in haze with their own little forts and stakes, the nearer hills with the March's sights; then the
    near ground: stakes, fallen wall, dead trees, rocks."""
    (top, glow), (hb, ha), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    r = random.Random(n * 37)
    haze = mix(MC["far"], glow, 0.45)
    hz = f.ridge(n * 100 + 98, hb - 22, ha, haze, mix(MC["far_rim"], glow, 0.45), step=3, rough=3, harm=(4, 9, 23, 47), masses=4, lift=18)
    x = 30
    while x < pr.WW - 40:                                         # far forts and stakes on the haze hills, small with distance
        if r.random() < 0.25:
            w, h = r.randint(4, 8), r.randint(10, 22)
            f.rect(x, hz[x] - h, x + w, hz[x] + 2, haze)
            crenels(f, x - 4, x + w + 10, hz[x] - h // 2, haze)
            f.rect(x - 4, hz[x] - h // 2, x + w + 8, hz[x] + 2, haze)
        else:
            for k in range(r.randint(3, 8)):
                f.rect(x + k * 3, hz[x] - r.randint(2, 6), x + k * 3 + 1, hz[x] + 2, haze)
        x += r.randint(30, 90)
    hs = f.ridge(n * 100 + 91, hb, ha, MC["far"], MC["far_rim"], step=6, rough=1, harm=(2, 5, 11, 29), masses=3, lift=14)
    scatter(f, n * 100 + 92, fn, fpool, hs, start=40)
    mh = m.ridge(n * 100 + 94, mb + 2, ma, MC["mid"], MC["mid_rim"], harm=(3, 8, 17, 37), masses=4, lift=12)
    scatter(m, n * 100 + 97, mn, mpool, mh)
    f.fills, m.fills = [MC["far"], haze], [MC["mid"]]
    return (top, glow), f, m


def sky_of(top, glow, seed):
    """Dusk over the March: violet above, a low rose glow where the sun went, long clouds, crows far off."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(glow), 0, H, 8)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    gx = r.randint(60, W - 60)
    world_glow(sky, gx, 128, 88, hexc("#ffb080"), 0.32, 4, sky=True, squash=88 / 56)   # where the sun went
    for _ in range(r.randint(2, 4)):
        cx, cy, w = r.randint(-40, W), r.randint(18, 70), r.randint(40, 90)
        d.rectangle([cx, cy, cx + w, cy + 3], fill=hexc(mix(top, "#5a4a64", 0.6)))
        d.rectangle([cx + w // 5, cy - 2, cx + w * 3 // 4, cy], fill=hexc(mix(top, "#6a5874", 0.6)))
    for _ in range(r.randint(2, 5)):
        x, y = r.randint(10, W - 10), r.randint(30, 80)
        d.point([(x - 1, y - 1), (x, y), (x + 1, y - 1)], fill=hexc("#14101c"))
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
        (top, glow), f_, m_ = open_march(n)
        sky = sky_of(top, glow, n)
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
    sheet.save(os.path.join(ROOT, "Art", "Previews", "march_rooms.png"))


if __name__ == "__main__":
    main()
