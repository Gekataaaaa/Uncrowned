"""
Throne of the Eyeless (1-5), ten backdrops in the old 1-5 look (act1.eyes_layers): the last climb of the Abyss, a hall
grown out of the rock; walls of bruised flesh set with thousands of stolen eyes, columns of stacked vertebrae, eye
chandeliers on chains from the vault, candles on skulls. Built on the Pit's open kit (pit_rooms.Open, scatter,
depth_shade): the far wall is a ridge of flesh-grown rock, high here and broken there, each location its own mix of
sights. Nothing in the air: chandeliers and banners hang on chains from the vault, columns stand from floor to vault,
ribs stand on the floor.

Reads  Assets/Resources/Art/Backgrounds/1-5_HallOfEyes/*.png (floor, ledges)
Writes Assets/Resources/Art/Backgrounds/1-5_HallOfEyes/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/eyes_rooms.png.
Run:  python Tools/ArtGen/eyes_rooms.py
"""
import glob
import os
import random
import shutil
import numpy as np
from PIL import Image, ImageDraw
import pit_rooms as pr
from pit_rooms import Open, scatter, mix, depth_shade
from halls_rooms import LW
from pixel import hexc
from world import W, H, BLACK, bands

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "1-5_HallOfEyes")
EC = dict(far="#1e1222", far_rim="#3a2438", mid="#140c18", mid_rim="#3a2c40")
HOLE = "#0c060c"
SPINE, SPINE_LIT = "#2a2030", "#3a2c40"
FLESH, FLESH_LIT = "#3a1428", "#5a1e36"
BONE = "#5e5250"
WHITE, LID = "#6e5a64", "#4a3442"
RED, PUPIL = "#ff2b4e", "#2a1420"
CANDLE = "#ffc44a"


def eye(L, x, y, r, red=False):
    """An eye in the wall: the white, the pupil (red in the ones that are looking at you)."""
    L.ell(x - r, y - max(1, r // 2), x + r, y + max(1, r // 2), WHITE)
    L.d.point((x, y), fill=hexc(RED if red else PUPIL))
    if r > 2:
        L.d.point((x + 1, y), fill=hexc(RED if red else PUPIL))


def skull(L, x, y):
    L.ell(x - 3, y - 3, x + 3, y + 2, BONE)
    L.rect(x - 2, y + 2, x + 2, y + 4, BONE)
    L.d.point([(x - 1, y), (x + 1, y)], fill=hexc(HOLE))


# far painters: (layer, x, wall top at x, rng); the hall's sights stand on its floor or hang from its vault
def f_eyes(L, x, y, r):
    """A cluster of eyes opened in the wall face, a few of them red."""
    cy = r.randint(max(y + 16, 30), 130)
    L.ell(x - 34, cy - 18, x + 34, cy + 18, FLESH)
    L.ell(x - 26, cy - 12, x + 26, cy + 12, mix(FLESH, FLESH_LIT, 0.5))
    for _ in range(r.randint(10, 18)):
        eye(L, x + r.randint(-26, 26), cy + r.randint(-11, 11), r.choice((2, 2, 3, 4)), r.random() < 0.3)


def f_flesh(L, x, y, r):
    """Flesh grown up the wall from the floor in a swelling, eyes set in it."""
    w = r.randint(28, 56)
    h = r.randint(50, 100)
    pts = [(x - w, 150)]
    for k in range(1, 10):
        t = k / 10
        bump = (1 - (2 * t - 1) ** 2) ** 0.6                      # a rounded swelling, not a peak
        pts.append((x - w + int(2 * w * t), 150 - int(h * bump) + r.randint(-3, 3)))
    pts.append((x + w, 150))
    L.poly(pts, FLESH)
    L.line(pts[1:-1], FLESH_LIT)
    for _ in range(r.randint(6, 12)):
        eye(L, x + r.randint(-w // 2, w // 2), 150 - r.randint(6, h * 2 // 3), r.choice((2, 3, 4)), r.random() < 0.35)


def f_spine(L, x, y, r):
    """A column of stacked vertebrae from the floor to the vault, a capital at its top."""
    w = r.randint(6, 9)
    L.rect(x - w + 2, 0, x + w - 2, 150, SPINE)
    for vy in range(r.randint(14, 22), 150, 10):
        L.ell(x - w, vy, x + w, vy + 7, SPINE_LIT)
    L.rect(x - w - 3, r.randint(8, 14), x + w + 3, r.randint(15, 18), SPINE_LIT)


def f_niches(L, x, y, r):
    """A row of round-topped niches in the wall, a skull in each, a candle burning on some."""
    ny = max(y + 16, 40) + r.randint(0, 40)
    if ny > 128:
        ny = 128
    for i in range(r.randint(5, 10)):
        nx = x + i * 14
        L.ell(nx, ny, nx + 10, ny + 8, HOLE)
        L.rect(nx, ny + 4, nx + 10, ny + 16, HOLE)
        skull(L, nx + 5, ny + 11)
        if r.random() < 0.5:
            L.d.point((nx + 5, ny + 6), fill=hexc(CANDLE))
    L.rect(x - 3, ny + 16, x + (i + 1) * 14, ny + 18, SPINE_LIT)


def f_chand(L, x, y, r):
    """An eye chandelier on its chain from the vault, the eyes hung round its ring."""
    top = r.randint(30, 70)
    pr.Open.chain(L, x, 0, top, SPINE_LIT)
    w = r.randint(8, 12)
    L.ell(x - w, top, x + w, top + 4, BONE)
    for k in range(-w + 2, w - 1, 4):
        L.rect(k + x, top + 4, k + x, top + 7, BONE)
        L.d.point((x + k, top + 8), fill=hexc(RED))


def f_great_eye(L, x, y, r):
    """One great eye in the wall, its lid half down, a ring of lesser ones round it."""
    w = r.randint(12, 20)
    cy = max(y + w, 60) + r.randint(0, 30)
    cy = min(cy, 120)
    L.ell(x - w - 4, cy - w // 2 - 4, x + w + 4, cy + w // 2 + 4, FLESH)
    L.ell(x - w, cy - w // 2, x + w, cy + w // 2, WHITE)
    L.ell(x - w // 3, cy - w // 3, x + w // 3, cy + w // 3, "#8a1a30")
    L.ell(x - w // 6, cy - w // 6, x + w // 6, cy + w // 6, HOLE)
    L.poly([(x - w - 1, cy), (x - w // 2, cy - w // 2 - 1), (x + w // 2, cy - w // 2 - 1), (x + w + 1, cy), (x, cy - w // 6)], LID)
    for k in range(7):
        a = k / 7 * 6.28
        eye(L, x + int((w + 10) * np.cos(a)), cy + int((w // 2 + 8) * np.sin(a)), 2, k % 3 == 0)


def f_veins(L, x, y, r):
    """Veins come down the wall from the vault, branching, swollen where they join the flesh below."""
    for _ in range(r.randint(2, 3)):
        vx, vy = x + r.randint(-10, 10), 0
        pts = [(vx, vy)]
        while vy < 150:
            vy += r.randint(10, 22)
            vx += r.randint(-6, 6)
            pts.append((vx, min(vy, 150)))
        L.line(pts, FLESH, 2)
        b = r.randint(1, len(pts) - 2)
        L.line([pts[b], (pts[b][0] + r.choice((-1, 1)) * r.randint(8, 16), pts[b][1] + r.randint(14, 28))], FLESH, 2)


def f_ribs(L, x, y, r):
    """The ribs of something huge standing out of the floor, curved like the arches of a nave."""
    h = r.randint(50, 90)
    rib = mix(BONE, EC["far"], 0.3)
    n = r.randint(4, 6)
    for i in range(n):
        rx = x + i * 16
        L.line([(rx + 8, 150), (rx, 150 - h // 3), (rx - 1, 150 - h * 2 // 3), (rx + 4, 150 - h)], rib, 3)
    for vx in range(x - 4, x + (n - 1) * 16 + 10, 7):
        L.ell(vx, 150 - h - 5, vx + 7, 150 - h + 1, rib)


def f_stair(L, x, y, r):
    """Steps up to a dais by the wall, a skull with its candle on the top."""
    n = r.randint(4, 7)
    for k in range(n):
        L.rect(x + k * 4, 150 - (k + 1) * 4, x + n * 8 - k * 4, 150, SPINE if k % 2 else SPINE_LIT)
    skull(L, x + n * 4, 150 - n * 4 - 5)
    L.d.point((x + n * 4, 150 - n * 4 - 10), fill=hexc(CANDLE))


def f_drape(L, x, y, r):
    """Folds of flesh hung from the vault like curtains, their hems ragged."""
    for i in range(r.randint(2, 4)):
        dx = x + i * r.randint(8, 12)
        ln = r.randint(40, 100)
        L.poly([(dx - 4, 0), (dx + 4, 0), (dx + 3, ln), (dx, ln + 5), (dx - 3, ln)], FLESH)
        eye(L, dx, r.randint(10, ln - 4), 2, r.random() < 0.3)


def f_banner(L, x, y, r):
    """The Sovereign's banner on a chain from the vault: crimson, one eye on it."""
    top = r.randint(10, 30)
    pr.Open.chain(L, x, 0, top, SPINE_LIT)
    L.rect(x - 8, top, x + 8, top + 2, SPINE_LIT)
    ln = r.randint(36, 60)
    L.poly([(x - 7, top + 2), (x + 7, top + 2), (x + 7, top + ln), (x, top + ln - 6), (x - 7, top + ln)], "#4a1222")
    eye(L, x, top + ln // 3 + 2, 3, True)


def f_vat(L, x, y, r):
    """A row of stone vats on the far floor, eyes floating at their brims."""
    for i in range(r.randint(2, 4)):
        vx = x + i * 22
        L.rect(vx, 128, vx + 16, 150, SPINE_LIT)
        L.rect(vx - 1, 126, vx + 17, 129, SPINE_LIT)
        L.rect(vx + 1, 127, vx + 15, 128, "#3a1a2c")
        L.d.point([(vx + 4, 127), (vx + 11, 127)], fill=hexc(WHITE))


def f_skulls(L, x, y, r):
    """A heap of skulls against the wall, the candles on it burned down."""
    w = r.randint(12, 22)
    L.poly([(x - w, 150), (x - w // 2, 150 - w), (x + w // 2, 150 - w - 2), (x + w, 150)], "#3a3036")
    for k in range(r.randint(4, 7)):
        skull(L, x + r.randint(-w + 4, w - 4), 150 - r.randint(3, w - 2))
    L.d.point((x, 150 - w - 4), fill=hexc(CANDLE))


# near painters: on the mid ridge
def m_spine(L, x, y, r):
    """A near column of vertebrae from the floor to the vault, like the old hall's."""
    w = r.randint(8, 11)
    L.rect(x - w + 2, 0, x + w - 2, 150, EC["mid"])
    for vy in range(r.randint(14, 24), 150, 12):
        L.ell(x - w, vy, x + w, vy + 8, "#221828")
    L.line([(x - w, 0), (x - w, 150)], EC["mid_rim"])


def m_flesh(L, x, y, r):
    w, h = r.randint(14, 28), r.randint(12, 24)
    L.ell(x - w, y - h, x + w, y + h, "#24101c")
    L.ell(x - w + 6, y - h - 6, x + 4, y + 4, "#24101c")
    L.d.point([(x - 4, y - h // 2), (x - 3, y - h // 2)], fill=hexc(RED))


def m_candles(L, x, y, r):
    """A skull heap with its candles, on the near floor."""
    w = r.randint(8, 14)
    L.poly([(x - w, y + 4), (x, y - w), (x + w, y + 4)], EC["mid"])
    for k in range(r.randint(2, 4)):
        cx = x + r.randint(-w // 2, w // 2)
        L.rect(cx, y - w - 4 + abs(cx - x), cx + 1, y - w + abs(cx - x), "#8e806a")
        L.d.point((cx, y - w - 6 + abs(cx - x)), fill=hexc(CANDLE))


def m_rib(L, x, y, r):
    h = r.randint(60, 110)
    L.line([(x, 150), (x - 3, 150 - h * 2 // 3), (x + 6, 150 - h), (x + 18, 150 - h - 6)], EC["mid"], 4)
    L.line([(x - 2, 150), (x - 5, 150 - h * 2 // 3)], EC["mid_rim"])


def m_chand(L, x, y, r):
    top = r.randint(40, 80)
    pr.Open.chain(L, x, 0, top, EC["mid_rim"])
    L.ell(x - 10, top, x + 10, top + 5, EC["mid"])
    for k in (-7, -2, 3, 8):
        L.d.point((x + k, top + 8), fill=hexc(RED))


CAVES = {
    # n: (sky top, sky bottom), wall (base, amp), far sights, how many; near ridge, near sights, how many
    1: (("#0a0710", "#2b0f1e"), (50, 16), [f_flesh, f_eyes, f_veins, f_spine, f_skulls], 36, (130, 10), [m_flesh, m_spine, m_candles], 12),
    2: (("#0a0710", "#2b0f1e"), (30, 10), [f_niches, f_eyes, f_great_eye, f_spine], 36, (130, 8), [m_spine, m_chand, m_candles], 12),
    3: (("#0a0610", "#261020"), (24, 10), [f_spine, f_eyes, f_spine, f_chand, f_niches], 38, (128, 10), [m_spine, m_spine, m_flesh], 14),
    4: (("#0a0710", "#2e1020"), (40, 14), [f_chand, f_eyes, f_drape, f_spine], 38, (130, 10), [m_chand, m_spine, m_candles], 13),
    5: (("#0a0710", "#2b0f1e"), (34, 12), [f_niches, f_drape, f_stair, f_eyes, f_banner], 36, (132, 8), [m_spine, m_candles, m_flesh], 12),
    6: (("#08060c", "#26101c"), (60, 14), [f_vat, f_flesh, f_veins, f_eyes], 36, (130, 8), [m_flesh, m_chand, m_spine], 12),
    7: (("#0a0710", "#2a1218"), (30, 12), [f_niches, f_skulls, f_stair, f_spine, f_eyes], 37, (128, 10), [m_candles, m_spine, m_candles], 13),
    8: (("#08060c", "#2a0e1c"), (44, 16), [f_ribs, f_veins, f_flesh, f_eyes], 36, (130, 10), [m_rib, m_flesh, m_rib], 12),
    9: (("#0a0710", "#300f20"), (36, 10), [f_banner, f_spine, f_chand, f_eyes, f_drape], 37, (132, 8), [m_spine, m_chand, m_candles], 13),
    10: (("#0a060a", "#381020"), (40, 12), [f_great_eye, f_drape, f_niches, f_banner, f_eyes], 36, (130, 10), [m_spine, m_rib, m_candles], 13),
}


def membrane(L, wall, seed):
    """Swellings of flesh over the wall's rock, a shade lighter, so the wall reads as grown and not built."""
    a = np.array(L.img)
    c = hexc(wall)[:3]
    is_wall = (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]) & (a[..., 3] > 0)
    blot = Open()
    r = random.Random(seed + 7)
    for _ in range(140):
        x, y, w = r.randint(0, blot.img.width), r.randint(20, 150), r.randint(16, 50)
        ImageDraw.Draw(blot.img).ellipse([x - w, y - w // 3, x + w, y + w // 3], fill=hexc(mix(wall, FLESH, 0.3)))
    b = np.array(blot.img)
    take = is_wall & (b[..., 3] > 0)
    a[take] = b[take]
    L.img.paste(Image.fromarray(a))


def watching(L, wall, seed, n=900):
    """The wall's own eyes, small and many, wherever the wall shows: the old hall's thousand watchers."""
    a = np.array(L.img)
    c, m = np.array(hexc(wall)[:3]), np.array(hexc(mix(wall, FLESH, 0.3))[:3])
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randint(3, a.shape[1] - 4), r.randint(6, 146)
        if all((a[y, xx, :3] == c).all() or (a[y, xx, :3] == m).all() for xx in (x - 2, x + 2)) and a[y, x, 3] > 0:
            eye(L, x, y, 2, r.random() < 0.25)


def open_eyes(n):
    """The far wall of the hall behind in haze, the flesh-grown wall with its sights, the vault; then the near side:
    vertebra columns, skull heaps with candles, swellings of flesh, chandeliers."""
    (top, bot), (wb, wa), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    haze = mix(EC["far"], bot, 0.5)
    f.ridge(n * 100 + 78, wb - 20, wa, haze, mix(EC["far_rim"], bot, 0.4), step=3, rough=3, harm=(4, 9, 23, 47), masses=5, lift=24)
    hs = f.ridge(n * 100 + 71, wb, wa, EC["far"], EC["far_rim"], step=8, rough=1, harm=(2, 6, 13, 31), masses=3, lift=20)
    vault = mix(EC["far"], "#000000", 0.4)
    f.ceiling(n * 100 + 80, vault, 8, 6)
    f.clusters(n * 100 + 73, vault, EC["far_rim"], y0=8)
    membrane(f, EC["far"], n)
    watching(f, EC["far"], n)
    scatter(f, n * 100 + 72, fn, fpool, hs, start=40)
    mh = m.ridge(n * 100 + 74, mb + 2, ma, EC["mid"], EC["mid_rim"], harm=(3, 8, 17, 37), masses=4, lift=30)
    m.ceiling(n * 100 + 76, EC["mid"], 5, 4)
    scatter(m, n * 100 + 77, mn, mpool, mh)
    f.fills, m.fills = [EC["far"], haze, mix(EC["far"], FLESH, 0.3)], [EC["mid"]]
    return (top, bot), f, m


def sky_of(top, bot, seed):
    """The dark beyond the hall, a few red eyes watching out of it."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(bot), 0, H, 7)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    for _ in range(14):
        x, y = r.randint(0, W - 3), r.randint(10, 130)
        d.point([(x, y), (x + 2, y)], fill=hexc("#ff2b4e"))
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
        (top, bot), f_, m_ = open_eyes(n)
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
    sheet.save(os.path.join(ROOT, "Art", "Previews", "eyes_rooms.png"))


if __name__ == "__main__":
    main()
