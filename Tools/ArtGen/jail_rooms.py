"""
The Jailer's Descent (1-4), ten backdrops in the old 1-4 look (act1.prison_layers): the prison cut into the wall of the
Abyss, tier on tier of barred cells with walkways under each row, stairs between them, braziers, chains from the vault;
soot-red stone under an ember-lit dark. Built on the Pit's open kit (pit_rooms.Open, scatter, depth_shade): the wall
is a ridge of rock, high here and broken there, and the prison is cut into it in blocks, each location its own mix.
Nothing in the air: cages hang on chains from the vault, braziers stand on walkways, stairs climb from one walkway
to the next.

Reads  Assets/Resources/Art/Backgrounds/1-4_JailersDescent/*.png (floor, ledges)
Writes Assets/Resources/Art/Backgrounds/1-4_JailersDescent/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/jail_rooms.png.
Run:  python Tools/ArtGen/jail_rooms.py
"""
import glob
import os
import random
import shutil
import numpy as np
from PIL import Image, ImageDraw
import pit_rooms as pr
from pit_rooms import Open, every, scatter, mix, depth_shade, WW
from halls_rooms import LW
from pixel import hexc
from world import W, H, BLACK, bands

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "1-4_JailersDescent")
JC = dict(far="#271c25", far_rim="#3a2a30", mid="#140e12", mid_rim="#3a2a30")
CELL, BAR = "#0b080d", "#3a2a30"
WALK = "#40303a"
EMBER, FIRE = "#a04a2a", "#e07a3a"
IRON = "#2a2228"


def cell(L, x, y, w=12, h=16, lit=False):
    L.rect(x, y, x + w, y + h, CELL)
    if lit:
        L.rect(x + 2, y + h - 5, x + w - 2, y + h, "#3a1c14")
    for bx in range(x + 2, x + w, 3):
        L.line([(bx, y), (bx, y + h)], BAR)
    L.line([(x - 1, y - 1), (x + w + 1, y - 1)], BAR)


def walkway(L, x0, x1, y):
    """A walkway along a row of cells: a ledge, a rail, posts."""
    L.rect(x0, y, x1, y + 2, WALK)
    L.line([(x0, y - 6), (x1, y - 6)], BAR)
    for px in range(x0, x1 + 1, 10):
        L.line([(px, y - 6), (px, y)], BAR)


def brazier(L, x, y):
    L.line([(x - 2, y), (x, y - 5), (x + 2, y)], IRON)
    L.rect(x - 2, y - 7, x + 2, y - 5, EMBER)
    L.d.point((x, y - 8), fill=hexc(FIRE))


# far painters: (layer, x, wall top at x, rng); the prison is cut below the wall's top
def f_cells(L, x, y, r):
    """A block of cells, one to three rows, a walkway under each, now and then a lit one or a brazier on the walk."""
    rows = r.randint(1, 3)
    n = r.randint(3, 8)
    y0 = max(y + 14, 30)
    for k in range(rows):
        ry = y0 + k * 30
        if ry + 18 > 146:
            break
        for i in range(n):
            cell(L, x + i * 18 + k * 4, ry, lit=r.random() < 0.12)
        walkway(L, x - 4 + k * 4, x + n * 18 + k * 4, ry + 18)
        if r.random() < 0.5:
            brazier(L, x + r.randint(0, n) * 18 + k * 4 - 3, ry + 18)


def f_stair(L, x, y, r):
    """A stair cut in the wall face from one walkway down to the next, its rail on the open side."""
    y0 = max(y + 30, 50)
    y1 = min(y0 + r.randint(30, 60), 146)
    d = r.choice((-1, 1))
    L.rect(min(x, x + d * 50) - 6, y0, max(x, x + d * 50) + 6, y0 + 2, WALK)
    steps = (y1 - y0) // 4
    for k in range(steps):
        sx = x + d * (50 + k * 5)
        L.rect(min(sx, sx + d * 6), y0 + k * 4, max(sx, sx + d * 6), y0 + k * 4 + 2, WALK)
    L.line([(x + d * 50, y0 - 6), (x + d * (50 + steps * 5), y1 - 6)], BAR)
    L.rect(min(x + d * (50 + steps * 5), x + d * (90 + steps * 5)), y1, max(x + d * (50 + steps * 5), x + d * (90 + steps * 5)), y1 + 2, WALK)


def f_gate(L, x, y, r):
    """A great barred gate in an arch, the dark behind it, a brazier on each side."""
    w, h = r.randint(14, 22), r.randint(30, 46)
    top = 150 - h
    L.ell(x - w, top - w // 2, x + w, top + w // 2, CELL)
    L.rect(x - w, top, x + w, 150, CELL)
    for bx in range(x - w + 3, x + w, 4):
        L.line([(bx, top - w // 3), (bx, 150)], BAR)
    L.line([(x - w, top + 8), (x + w, top + 8)], BAR)
    brazier(L, x - w - 6, 150)
    brazier(L, x + w + 6, 150)


def f_cage(L, x, y, r):
    """A cage on a chain from the vault, above the drop between the walls."""
    top = r.randint(30, 80)
    pr.Open.chain(L, x, 0, top, BAR)
    w, h = r.randint(5, 8), r.randint(12, 18)
    L.rect(x - w, top, x + w, top + h, CELL)
    for bx in range(x - w, x + w + 1, 3):
        L.line([(bx, top), (bx, top + h)], BAR)
    L.line([(x - w - 1, top), (x + w + 1, top)], BAR)


def f_breach(L, x, y, r):
    """A breach in the wall: the cells broken open into the dark, the rubble down to the floor below."""
    w = r.randint(20, 40)
    by = max(y + 20, 50)
    L.poly([(x - w, by + 20), (x - w // 2, by), (x + w // 3, by + 4), (x + w, by + 24), (x + w // 2, by + 44), (x - w // 2, by + 40)], CELL)
    L.poly([(x - w - 10, 150), (x - w // 2, by + 40), (x + w // 2, by + 44), (x + w + 14, 150)], "#2a2024")
    L.line([(x - w // 2, by + 40), (x + w // 2, by + 44)], JC["far_rim"])


def f_slits(L, x, y, r):
    """A column of slit windows up the wall, a light in one or two."""
    for k in range(r.randint(2, 4)):
        wy = max(y + 12, 24) + k * 22
        if wy > 140:
            break
        L.rect(x, wy, x + 2, wy + 8, EMBER if r.random() < 0.3 else CELL)


def f_tower(L, x, y, r):
    """A round tower of cells standing out of the wall, a row of cells round it at each floor."""
    w = r.randint(22, 32)
    top = max(y - r.randint(10, 30), 10)
    L.rect(x - w, top, x + w, 150, "#241a22")
    L.line([(x - w, top), (x - w, 150)], JC["far_rim"])
    for k in range(x - w, x + w + 1, 6):
        L.rect(k, top - 4, k + 3, top, "#241a22")
    for fy in range(top + 12, 140, 26):
        for i in range(-1, 2):
            cell(L, x + i * 14 - 5, fy, 10, 14)
        L.line([(x - w, fy + 15), (x + w, fy + 15)], WALK)


def f_hall(L, x, y, r):
    """The long hall's arcade: round arches in a row, a lamp in each now and then."""
    n = r.randint(4, 8)
    ay = max(y + 30, 60)
    for i in range(n):
        ax = x + i * 22
        L.ell(ax, ay, ax + 16, ay + 14, CELL)
        L.rect(ax, ay + 7, ax + 16, 150, CELL)
        if r.random() < 0.3:
            L.rect(ax + 7, ay + 18, ax + 9, ay + 21, EMBER)
    L.rect(x - 4, ay - 3, x + n * 22, ay - 1, WALK)


def f_chains(L, x, y, r):
    """Chains hung from the vault down the wall face, hooks at their ends."""
    for i in range(r.randint(2, 4)):
        cx = x + i * r.randint(8, 16)
        ln = r.randint(40, 120)
        pr.Open.chain(L, cx, 0, ln, BAR)
        L.line([(cx, ln), (cx, ln + 3), (cx - 2, ln + 5)], BAR)


def f_pit(L, x, y, r):
    """A pit in the floor of the far hall, planks across it, a hoist frame over it."""
    w = r.randint(20, 36)
    L.ell(x - w, 140, x + w, 150, CELL)
    L.line([(x - w - 4, 142), (x + w + 4, 144)], "#3a2a22", 2)
    L.line([(x - w // 2, 150), (x - w // 2 + 2, 110), (x + w // 2, 110)], "#3a2a22", 2)
    L.line([(x + w // 2 - 2, 110), (x + w // 2 - 2, 128)], BAR)


# near painters: on the mid ridge
def m_buttress(L, x, y, r):
    """A buttress of the prison from the floor to the vault, a lit rim down one edge."""
    w = r.randint(6, 12)
    L.rect(x - w, 0, x + w, 150, JC["mid"])
    L.line([(x - w, 0), (x - w, 150)], JC["mid_rim"])
    L.rect(x - w - 3, 150 - r.randint(30, 60), x + w + 3, 150, JC["mid"])


def m_chain(L, x, y, r):
    pr.Open.chain(L, x, 0, r.randint(40, 110), JC["mid_rim"])


def m_gibbet(L, x, y, r):
    h = r.randint(50, 80)
    L.rect(x - 2, 150 - h, x + 1, 150, "#1a1214")
    L.line([(x, 150 - h + 2), (x + 18, 150 - h + 2)], "#1a1214", 2)
    pr.Open.chain(L, x + 16, 150 - h + 3, 150 - h + 14, JC["mid_rim"])
    L.rect(x + 12, 150 - h + 14, x + 20, 150 - h + 32, "#1a1214")
    for bx in (x + 13, x + 16, x + 19):
        L.line([(bx, 150 - h + 14), (bx, 150 - h + 32)], JC["mid_rim"])


def m_brazier(L, x, y, r):
    h = r.randint(16, 26)
    L.line([(x - 4, 150), (x, 150 - h), (x + 4, 150)], "#1a1214", 2)
    L.rect(x - 5, 150 - h - 4, x + 5, 150 - h, "#1a1214")
    L.rect(x - 3, 150 - h - 6, x + 3, 150 - h - 4, EMBER)
    L.d.point((x, 150 - h - 8), fill=hexc(FIRE))


def m_boulder(L, x, y, r):
    w, h = r.randint(10, 24), r.randint(8, 18)
    L.poly([(x - w, y + 4), (x - w + 4, y - h + 4), (x, y - h), (x + w, y - h // 2), (x + w + 2, y + 4)], JC["mid"])
    L.line([(x - w + 4, y - h + 4), (x, y - h)], JC["mid_rim"])


def m_bars(L, x, y, r):
    """A barred partition at the near side, a gate in it half open."""
    w = r.randint(24, 44)
    top = r.randint(80, 110)
    L.line([(x, top), (x + w, top)], JC["mid_rim"], 2)
    for bx in range(x, x + w + 1, 4):
        L.line([(bx, top), (bx + (3 if bx > x + w // 2 else 0), 150)], "#1a1214")


CAVES = {
    # n: (sky top, sky bottom), wall (base, amp), far sights, how many; near ridge, near sights, how many
    1: (("#0c0810", "#2a1416"), (40, 14), [f_cells, f_slits, f_gate, f_chains], 26, (128, 10), [m_buttress, m_brazier, m_boulder], 12),
    2: (("#0c0810", "#2a1416"), (30, 10), [f_cells, f_stair, f_cells, f_cage], 26, (130, 8), [m_buttress, m_chain, m_bars], 12),
    3: (("#0a070e", "#261218"), (24, 12), [f_stair, f_cells, f_slits, f_chains], 26, (128, 10), [m_buttress, m_brazier, m_chain], 12),
    4: (("#0c0810", "#2e1614"), (44, 16), [f_cells, f_gate, f_slits, f_chains], 24, (130, 10), [m_bars, m_boulder, m_buttress], 13),
    5: (("#0a070c", "#221216"), (70, 14), [f_pit, f_cells, f_cage, f_chains], 22, (132, 8), [m_gibbet, m_brazier, m_boulder], 12),
    6: (("#0c0810", "#2a1416"), (50, 14), [f_tower, f_cells, f_cage, f_slits], 21, (128, 10), [m_buttress, m_gibbet, m_chain], 12),
    7: (("#0c0810", "#2a1618"), (40, 8), [f_hall, f_slits, f_cells, f_chains], 22, (132, 8), [m_buttress, m_brazier, m_boulder], 13),
    8: (("#0a070e", "#241216"), (26, 8), [f_cells, f_cells, f_stair, f_slits], 26, (130, 8), [m_bars, m_buttress, m_chain], 12),
    9: (("#0c0810", "#2e1616"), (30, 16), [f_cells, f_tower, f_stair, f_gate, f_cage], 26, (128, 10), [m_buttress, m_gibbet, m_brazier], 13),
    10: (("#0a060a", "#321414"), (46, 12), [f_gate, f_chains, f_cells, f_slits], 22, (130, 10), [m_chain, m_brazier, m_buttress], 13),
}


def courses(L, wall, seed):
    """Courses of dressed stone over the whole wall: faint mortar lines, the joints staggered row by row."""
    a = np.array(L.img)
    c = hexc(wall)[:3]
    is_wall = (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]) & (a[..., 3] > 0)
    line = np.array(hexc(mix(wall, "#000000", 0.25)))
    ys = np.arange(a.shape[0])
    xs = np.arange(a.shape[1])
    row = ys // 9
    joint = ((xs[None, :] + (row[:, None] % 2) * 11) % 22 == 0)
    seam = (ys[:, None] % 9 == 0) | joint
    a[is_wall & seam] = line
    L.img.paste(Image.fromarray(a))


def open_jail(n):
    """The far wall of the Abyss behind in haze, the prison wall with its blocks of cells, the vault; then the near
    side: buttresses, braziers, gibbets, bars."""
    (top, bot), (wb, wa), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    haze = mix(JC["far"], bot, 0.5)
    f.ridge(n * 100 + 68, wb - 20, wa, haze, mix(JC["far_rim"], bot, 0.4), step=3, rough=3, harm=(4, 9, 23, 47), masses=5, lift=24)
    hs = f.ridge(n * 100 + 61, wb, wa, JC["far"], JC["far_rim"], step=8, rough=1, harm=(2, 6, 13, 31), masses=3, lift=20)
    vault = mix(JC["far"], "#000000", 0.4)
    f.ceiling(n * 100 + 70, vault, 8, 6)
    f.clusters(n * 100 + 63, vault, JC["far_rim"], y0=8)
    courses(f, JC["far"], n)
    scatter(f, n * 100 + 62, fn, fpool, hs, start=40)
    mh = m.ridge(n * 100 + 64, mb + 2, ma, JC["mid"], JC["mid_rim"], harm=(3, 8, 17, 37), masses=4, lift=30)
    m.ceiling(n * 100 + 66, JC["mid"], 5, 4)
    scatter(m, n * 100 + 67, mn, mpool, mh)
    f.fills, m.fills = [JC["far"], haze], [JC["mid"]]
    return (top, bot), f, m


def sky_of(top, bot, seed):
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(bot), 0, H, 7)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    for _ in range(24):
        d.point((r.randint(0, W - 1), r.randint(0, 140)), fill=hexc("#ff7a2a"))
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
        (top, bot), f_, m_ = open_jail(n)
        sky = sky_of(top, bot, n)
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
    sheet.save(os.path.join(ROOT, "Art", "Previews", "jail_rooms.png"))


if __name__ == "__main__":
    main()
