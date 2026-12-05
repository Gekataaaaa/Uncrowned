"""
The Ashen Wilds (2-1), ten backdrops in the old 2-1 look (act2.ashen_layers): night in a burnt forest at the top of
the Abyss, the open sky with a low red glow on the horizon, smoke lying across it, ash falling; hills of charred
ground with dead trunks standing on them, black trunks close by. Built on the Pit's open kit (pit_rooms.Open, scatter,
depth_shade), but under the sky: no vault, the ridges are hills, every sight stands on their tops.

Reads  Assets/Resources/Art/Backgrounds/2-1_AshenWilds/*.png (floor, ledges, tufts)
Writes Assets/Resources/Art/Backgrounds/2-1_AshenWilds/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/ashen_rooms.png.
Run:  python Tools/ArtGen/ashen_rooms.py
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
from pixel import hexc
from world import W, H, BLACK, bands, glow as world_glow

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "2-1_AshenWilds")
AC = dict(far="#2a2226", far_rim="#4a3a38", mid="#141014", mid_rim="#3a2a28")
TRUNK, TRUNK_LIT = "#1c1618", "#3a2e2e"
EMBER, FIRE = "#c0402a", "#ff8a3a"
ROCK = "#2e282c"


def limb(L, x, y, ang, ln, w, depth, r, col):
    """A branch and its forks, thinning as they go: a burnt crown is all limbs, the leaves gone."""
    x1, y1 = x + math.cos(ang) * ln, y + math.sin(ang) * ln
    L.line([(round(x), round(y)), (round(x1), round(y1))], col, max(1, w))
    if depth <= 0 or ln < 3:
        return
    for k in range(2 if r.random() < 0.75 else 3):
        if r.random() < 0.15:                                     # snapped off in the fire
            continue
        limb(L, x1, y1, ang + r.uniform(-0.65, 0.65) + (k - 0.5) * 0.35, ln * r.uniform(0.55, 0.8), w - 1, depth - 1, r, col)


def tree(L, x, base, h, w, r, col=TRUNK, rim=TRUNK_LIT, crown=True):
    """A burnt tree: a trunk flaring at its roots and tapering up, its crown a tangle of black limbs; now and then
    the top snapped off instead and only stubs left."""
    fork = base - int(h * r.uniform(0.45, 0.65))
    L.poly([(x - w - 2, base + 2), (x - w, base - 4), (x - max(1, w // 2), fork), (x + max(1, w // 2), fork), (x + w, base - 4), (x + w + 2, base + 2)], col)
    L.line([(x - w, base - 2), (x - max(1, w // 2), fork + 2)], rim)
    top = base - h
    if crown and r.random() < 0.85:
        for _ in range(r.randint(2, 4)):
            limb(L, x, fork, -math.pi / 2 + r.uniform(-0.9, 0.9), (fork - top) * r.uniform(0.45, 0.7), max(1, w // 2 + 1), 3, r, col)
    else:
        L.poly([(x - max(1, w // 2), fork), (x, fork - r.randint(6, 18)), (x + max(1, w // 2), fork)], col)
    for _ in range(r.randint(0, 2)):
        by = r.randint(fork, max(fork, base - 10))
        d = r.choice((-1, 1))
        L.line([(x + d * w // 2, by), (x + d * (w + r.randint(4, 9)), by - r.randint(3, 8))], col, 2)
    if r.random() < 0.3:
        L.d.point((x + r.randint(-w + 1, max(-w + 1, w - 1)), r.randint(fork, max(fork, base - 6))), fill=hexc(FIRE))


def trunk(L, x, base, h, w, r, col=TRUNK, rim=TRUNK_LIT):
    tree(L, x, base, h, w, r, col, rim)


# far painters: (layer, x, hill top at x, rng); they stand on the hill
def f_trunks(L, x, y, r):
    """A stand of dead trunks on the hill, some tall, some snapped low."""
    for i in range(r.randint(3, 6)):
        tree(L, x + i * r.randint(10, 20), y + 2, r.randint(40, 120), r.randint(2, 4), r)


def f_pine(L, x, y, r):
    """A burnt pine: a straight trunk, its branches gone to short black tiers."""
    h = r.randint(70, 130)
    L.rect(x - 2, y - h, x + 1, y + 2, TRUNK)
    for k, ty in enumerate(range(y - h + 8, y - 12, 9)):
        w = 3 + k * 2
        L.line([(x - w, ty + 3), (x, ty), (x + w, ty + 3)], TRUNK, 2)


def f_smoke(L, x, y, r):
    """A tree still smouldering: a thin thread of smoke rises from it, the wind bends it over and draws it out
    into a thin drift, dithered so the sky shows through."""
    h = r.randint(30, 60)
    tree(L, x, y + 2, h, 3, r, crown=False)
    smoke = hexc(mix(AC["far"], "#7a7070", 0.3))
    d = r.choice((-1, 1))
    sx, sy = float(x), float(y - h + 10)
    for k in range(r.randint(60, 110)):
        t = k / 40
        sx += d * min(1.6, 0.15 + t * 0.6)
        sy -= max(0.15, 1.1 - t * 0.5)
        w = 1 + int(t * 2.2)
        hgt = max(1, int(t * 1.2))
        for px in range(int(sx) - w, int(sx) + w + 1):
            for py in range(int(sy) - hgt, int(sy) + hgt + 1):
                keep = (px + py) % 2 == 0 if t < 1.5 else (px + py) % 4 == 0 and (px // 2 + py) % 3 != 0
                if keep and 0 <= py < L.img.height and 0 <= px < L.img.width:
                    L.img.putpixel((px, py), smoke)
    L.d.point([(x, y - h + 12), (x + 1, y - h + 13)], fill=hexc(FIRE))


def f_fireline(L, x, y, r):
    """Where the fire still walks along a far hill: a row of small flames and the black behind it."""
    for k in range(r.randint(6, 12)):
        fx = x + k * r.randint(5, 9)
        h = r.randint(3, 8)
        L.poly([(fx - 2, y + 2), (fx, y - h), (fx + 2, y + 2)], FIRE)
        L.d.point((fx, y - 1), fill=hexc("#ffd070"))


def f_tower(L, x, y, r):
    """A border wardens' watchtower on the hill, burnt to its frame."""
    h = r.randint(40, 60)
    L.line([(x - 8, y + 2), (x - 4, y - h)], TRUNK, 2)
    L.line([(x + 8, y + 2), (x + 4, y - h)], TRUNK, 2)
    L.line([(x - 7, y - h // 2), (x + 7, y - h // 2)], TRUNK)
    L.line([(x - 7, y - h // 2), (x + 6, y - 4)], TRUNK)
    L.rect(x - 9, y - h - 2, x + 9, y - h + 1, TRUNK)
    L.line([(x - 8, y - h - 2), (x - 8, y - h - 10)], TRUNK)
    L.line([(x + 6, y - h - 2), (x + 8, y - h - 8)], TRUNK)


def f_hut(L, x, y, r):
    """A woodcutter's hut burnt to its walls: the stone chimney still standing, two rafters still up."""
    w = r.randint(14, 22)
    L.rect(x - w, y - 10, x + w, y + 2, TRUNK)
    L.rect(x + w - 6, y - 26, x + w - 1, y + 2, ROCK)
    L.line([(x - w, y - 10), (x - 2, y - 22)], TRUNK, 2)
    L.line([(x - w + 8, y - 10), (x + 4, y - 18)], TRUNK, 2)
    L.rect(x - 4, y - 6, x + 1, y + 2, "#0a0808")


def f_stumps(L, x, y, r):
    """The firebreak: a row of cut stumps along the hill, every tree felled, all for nothing."""
    for k in range(r.randint(5, 9)):
        sx = x + k * r.randint(7, 11)
        h = r.randint(3, 7)
        L.rect(sx - 2, y - h, sx + 2, y + 2, TRUNK)
        L.line([(sx - 2, y - h), (sx + 2, y - h)], TRUNK_LIT)


def f_fallen(L, x, y, r):
    """Trunks fallen against each other on the hill, crossed like the frame of a tent."""
    h = r.randint(30, 60)
    L.line([(x - 16, y + 2), (x + 4, y - h)], TRUNK, 3)
    L.line([(x + 18, y + 2), (x - 2, y - h + 6)], TRUNK, 3)
    L.line([(x + 24, y + 2), (x + 40, y - h // 3)], TRUNK, 2)


def f_crag(L, x, y, r):
    """A crag of the old rock showing through the burnt ground, a dead tree clinging to its top."""
    w, h = r.randint(14, 26), r.randint(20, 44)
    L.poly([(x - w, y + 2), (x - w + 4, y - h // 2), (x - 2, y - h), (x + w // 2, y - h + 6), (x + w, y + 2)], ROCK)
    L.line([(x - w + 4, y - h // 2), (x - 2, y - h)], mix(ROCK, "#ffffff", 0.06))
    trunk(L, x, y - h + 2, r.randint(14, 30), 2, r)


def f_birches(L, x, y, r):
    """A copse of birches that burnt white: pale trunks among the black."""
    for i in range(r.randint(3, 5)):
        trunk(L, x + i * r.randint(6, 10), y + 2, r.randint(30, 70), 2, r, col="#463e3e", rim="#5e5452")


# near painters: on the near ground
def m_trunk(L, x, y, r):
    """A tall black trunk close by, going up out of sight."""
    w = r.randint(5, 9)
    L.poly([(x - w - 2, 152), (x - w, 0), (x + w, 0), (x + w + 2, 152)], AC["mid"])
    L.line([(x - w - 1, 150), (x - w, 0)], AC["mid_rim"])
    for _ in range(r.randint(2, 4)):                              # great limbs going up out of sight
        by = r.randint(10, 70)
        d = r.choice((-1, 1))
        limb(L, x + d * w // 2, by, -math.pi / 2 + d * r.uniform(0.4, 1.0), r.randint(30, 60), 4, 3, r, AC["mid"])
    for _ in range(r.randint(0, 2)):
        by = r.randint(80, 120)
        d = r.choice((-1, 1))
        L.line([(x + d * w, by), (x + d * (w + r.randint(8, 14)), by - r.randint(4, 10))], AC["mid"], 3)
    if r.random() < 0.4:
        L.d.point((x, r.randint(60, 140)), fill=hexc(EMBER))


def m_stump(L, x, y, r):
    w, h = r.randint(6, 10), r.randint(10, 24)
    L.poly([(x - w - 3, y + 4), (x - w, y - h), (x - 2, y - h - 4), (x + w, y - h + 2), (x + w + 3, y + 4)], AC["mid"])
    L.line([(x - w, y - h), (x - 2, y - h - 4)], AC["mid_rim"])


def m_log(L, x, y, r):
    L.line([(x - 30, y + 2), (x + 20, y - r.randint(14, 30))], AC["mid"], 5)
    L.line([(x + 6, y - 8), (x + 14, y + 2)], AC["mid"], 3)


def m_bush(L, x, y, r):
    """A burnt thornbush: a tangle of black twigs from one root."""
    for _ in range(r.randint(5, 8)):
        a = r.uniform(-2.6, -0.5)
        ln = r.randint(8, 18)
        L.line([(x, y + 2), (x + int(math.cos(a) * ln), y + int(math.sin(a) * ln))], AC["mid"], 1)


CAVES = {
    # n: (sky top, glow), hills (base, amp), far sights, how many; near ground, near sights, how many
    1: (("#0c0a10", "#4a1e14"), (112, 14), [f_trunks, f_smoke, f_crag, f_stumps], 30, (138, 8), [m_trunk, m_stump, m_bush], 12),
    2: (("#0c0a10", "#42201a"), (118, 10), [f_stumps, f_hut, f_trunks, f_fallen], 30, (140, 6), [m_trunk, m_log, m_stump], 12),
    3: (("#0a0a10", "#3a1c16"), (106, 16), [f_trunks, f_pine, f_birches, f_crag], 30, (138, 8), [m_trunk, m_bush, m_trunk], 13),
    4: (("#0c0a10", "#4e2016"), (122, 8), [f_stumps, f_fallen, f_stumps, f_smoke, f_trunks], 30, (140, 6), [m_log, m_stump, m_trunk], 12),
    5: (("#0a0a12", "#3e1c18"), (110, 14), [f_trunks, f_crag, f_pine, f_fallen], 30, (138, 8), [m_trunk, m_bush, m_log], 12),
    6: (("#0c0a10", "#4a2218"), (114, 12), [f_birches, f_trunks, f_hut, f_smoke], 30, (140, 6), [m_trunk, m_stump, m_bush], 12),
    7: (("#0a0a10", "#381a16"), (104, 18), [f_pine, f_crag, f_trunks, f_birches], 30, (136, 10), [m_trunk, m_trunk, m_bush], 14),
    8: (("#0c0a10", "#52221a"), (116, 12), [f_tower, f_trunks, f_stumps, f_smoke, f_fallen], 30, (140, 6), [m_trunk, m_log, m_stump], 12),
    9: (("#100a0c", "#6a2814"), (114, 14), [f_fireline, f_smoke, f_trunks, f_fallen, f_pine], 32, (138, 8), [m_trunk, m_stump, m_log], 13),
    10: (("#120a0c", "#7a2c14"), (110, 12), [f_fireline, f_trunks, f_smoke, f_crag, f_fireline], 32, (138, 8), [m_trunk, m_bush, m_trunk], 13),
}


def open_wilds(n):
    """Far hills in haze with a comb of trunks on them, the nearer hills with their sights; then the near ground:
    black trunks, stumps, fallen logs, thornbushes."""
    (top, glow), (hb, ha), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    r = random.Random(n * 31)
    haze = mix(AC["far"], glow, 0.55)
    hz = f.ridge(n * 100 + 88, hb - 26, ha, haze, mix(AC["far_rim"], glow, 0.5), step=3, rough=3, harm=(4, 9, 23, 47), masses=4, lift=20)
    x = 10
    while x < pr.WW - 10:                                         # the far wood: a wall of small burnt crowns on the haze hills
        tree(f, x, hz[x] + 2, r.randint(14, 40), r.randint(1, 2), r, col=haze, rim=haze)
        x += r.randint(4, 11) if r.random() < 0.9 else r.randint(20, 40)
    hs = f.ridge(n * 100 + 81, hb, ha, AC["far"], AC["far_rim"], step=6, rough=1, harm=(2, 5, 11, 29), masses=3, lift=14)
    scatter(f, n * 100 + 82, fn, fpool, hs, start=40)
    mh = m.ridge(n * 100 + 84, mb + 2, ma, AC["mid"], AC["mid_rim"], harm=(3, 8, 17, 37), masses=4, lift=12)
    scatter(m, n * 100 + 87, mn, mpool, mh)
    f.fills, m.fills = [AC["far"], haze], [AC["mid"]]
    return (top, glow), f, m


def sky_of(top, glow, seed):
    """Night over the burnt border: stars above, the red glow low down, smoke lying across in bands, falling ash."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(top), 0, 50, 2)
    bands(sky, hexc(top), hexc(glow), 50, H, 8)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    gx = r.randint(60, W - 60)
    world_glow(sky, gx, 120, 150, hexc("#ff6a2a"), 0.3, 5, sky=True, squash=2.5)   # the glow of the fire beyond the hills
    for _ in range(26):
        d.point((r.randint(0, W - 1), r.randint(0, 50)), fill=hexc("#8a8494"))
    for _ in range(3):                                            # smoke lying in long bands
        y = r.randint(40, 110)
        x0 = r.randint(-100, W - 60)
        d.ellipse([x0, y - 4, x0 + r.randint(120, 220), y + 4], fill=hexc(mix(glow, "#6a6066", 0.25)))
    for _ in range(36):
        d.point((r.randint(0, W - 1), r.randint(20, 150)), fill=hexc(r.choice(("#b9b0a8", "#ff8a3a", "#7e766e"))))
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
        (top, glow), f_, m_ = open_wilds(n)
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
    sheet.save(os.path.join(ROOT, "Art", "Previews", "ashen_rooms.png"))


if __name__ == "__main__":
    main()
