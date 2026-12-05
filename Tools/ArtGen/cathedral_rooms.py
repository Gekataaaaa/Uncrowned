"""
The Cathedral of the Eye (3-2), ten backdrops in the old 3-2 look (kingdom.cathedral_layers): the inside of the
cathedral by day, light through the glass; the aisle wall of violet stone under its vault, rows of tall windows in
azure, crimson and gold with the Eye at their heads, a rose window, side chapels with their candles, organ pipes up
the wall, saints in niches, censers and banners hung on chains from the vault; close by, the piers of the nave with
gold capitals, pews, candelabra. Built on the open kit (pit_rooms.Open, scatter, depth_shade) as the prison was:
the far wall is a ridge under a vault, the near ridge the nave floor's furniture.

Reads  Assets/Resources/Art/Backgrounds/3-2_CathedralOfTheEye/*.png (floor, ledges)
Writes Assets/Resources/Art/Backgrounds/3-2_CathedralOfTheEye/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/cathedral_rooms.png.
Run:  python Tools/ArtGen/cathedral_rooms.py
"""
import glob
import os
import random
import shutil
import numpy as np
from PIL import Image
import pit_rooms as pr
from pit_rooms import Open, scatter, mix, depth_shade
from halls_rooms import LW
from pixel import hexc
from world import W, H, BLACK, bands

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "3-2_CathedralOfTheEye")
CC = dict(far="#2c2840", far_rim="#3c3652", mid="#1e1a2e", mid_rim="#3a3448")
LEAD = "#16121f"
GLASS = ("#4472bc", "#86b6ee", "#963440", "#d8b84a", "#4472bc")
GOLD, WAX, FLAME = "#eed878", "#e8dcc0", "#ffc44a"
OAK = "#432818"


def glass(L, x0, y0, x1, y1, r):
    """Stained glass in a lead grid, its colours set at random but never two the same side by side."""
    L.rect(x0, y0, x1, y1, LEAD)
    last = None
    for gy in range(y0 + 1, y1 - 1, 4):
        for gx in range(x0 + 1, x1 - 1, 4):
            c = r.choice([g for g in GLASS if g != last])
            last = c
            L.rect(gx, gy, min(gx + 2, x1 - 1), min(gy + 2, y1 - 1), c)


def eye_head(L, x, y, w):
    L.ell(x - w, y - w // 2, x + w, y + w // 2, "#d8d1c2")
    L.ell(x - w // 3, y - w // 3, x + w // 3, y + w // 3, "#2e4e88")


# far painters: (layer, x, wall top at x, rng); the wall rises to its vault
def f_lancets(L, x, y, r):
    """A row of tall lancet windows, the Eye in the head of each."""
    n, w = r.randint(2, 4), r.randint(8, 12)
    top = max(y + 10, 22)
    bot = r.randint(110, 130)
    for i in range(n):
        lx = x + i * (w * 2 + 8)
        L.ell(lx, top, lx + w * 2, top + w * 2, LEAD)
        glass(L, lx, top + w, lx + w * 2, bot, r)
        eye_head(L, lx + w, top + w, w - 3)
        L.rect(lx - 2, bot, lx + w * 2 + 2, bot + 2, CC["far_rim"])


def f_rose(L, x, y, r):
    """The rose window: a wheel of glass, the Eye at its hub."""
    R = r.randint(16, 24)
    cy = max(y + R + 8, 40)
    L.ell(x - R - 3, cy - R - 3, x + R + 3, cy + R + 3, CC["far_rim"])
    L.ell(x - R, cy - R, x + R, cy + R, LEAD)
    for k in range(12):
        a = k * np.pi / 6
        px, py = x + int(np.cos(a) * R * 0.65), cy + int(np.sin(a) * R * 0.65)
        L.ell(px - 4, py - 4, px + 4, py + 4, GLASS[k % 4])
    eye_head(L, x, cy, R // 3)


def f_chapel(L, x, y, r):
    """A side chapel opening off the aisle: its arch, the dark within, a little altar and its candles."""
    w = r.randint(14, 22)
    top = r.randint(80, 100)
    L.ell(x - w, top - w, x + w, top + w, "#141020")
    L.rect(x - w, top, x + w, 152, "#141020")
    L.rect(x - 8, 136, x + 8, 150, "#3a3448")
    for cx in (x - 6, x - 2, x + 3, x + 7):
        L.rect(cx, 131, cx, 135, WAX)
        L.d.point((cx, 130), fill=hexc(FLAME))


def f_organ(L, x, y, r):
    """The organ's pipes up the wall, in ranks, gold."""
    n = r.randint(8, 14)
    base = r.randint(90, 110)
    for i in range(n):
        h = 30 + int(abs(np.sin(i / n * np.pi)) * 40)
        L.rect(x + i * 4, base - h, x + i * 4 + 2, base, "#b38f2e")
        L.d.point((x + i * 4 + 1, base - h + 2), fill=hexc(LEAD))
    L.rect(x - 4, base, x + n * 4 + 2, 152, OAK)


def f_saint(L, x, y, r):
    """A saint in a niche in the wall, the blindfold with the painted eye."""
    top = r.randint(50, 80)
    L.ell(x - 8, top - 8, x + 8, top + 8, "#141020")
    L.rect(x - 8, top, x + 8, top + 34, "#141020")
    L.ell(x - 3, top - 2, x + 3, top + 4, "#a49c8c")
    L.rect(x - 3, top, x + 3, top + 1, "#4472bc")
    L.poly([(x - 5, top + 34), (x - 4, top + 6), (x + 4, top + 6), (x + 5, top + 34)], "#a49c8c")
    L.rect(x - 10, top + 34, x + 10, top + 37, CC["far_rim"])


def f_censer(L, x, y, r):
    """A censer on a long chain from the vault, its smoke a thin grey thread."""
    ln = r.randint(50, 90)
    pr.Open.chain(L, x, 0, ln, "#5e5878")
    L.ell(x - 3, ln, x + 3, ln + 6, "#b38f2e")
    for k in range(6):
        L.d.point((x + (k % 2), ln - 3 - k * 3), fill=hexc("#5e5878"))


def f_banner(L, x, y, r):
    """A banner of the Eye on a chain from the vault."""
    top = r.randint(20, 40)
    pr.Open.chain(L, x + 6, 0, top, "#5e5878")
    L.rect(x - 2, top, x + 14, top + 2, "#b38f2e")
    ln = r.randint(40, 60)
    L.poly([(x, top + 2), (x + 12, top + 2), (x + 12, top + ln), (x + 6, top + ln - 6), (x, top + ln)], "#4472bc")
    eye_head(L, x + 6, top + ln // 3, 4)


def f_gallery(L, x, y, r):
    """The triforium high up the wall: a row of small arches, dark behind."""
    n = r.randint(5, 9)
    gy = max(y + 12, 30)
    for i in range(n):
        ax = x + i * 9
        L.ell(ax, gy, ax + 6, gy + 6, "#141020")
        L.rect(ax, gy + 3, ax + 6, gy + 14, "#141020")
    L.rect(x - 2, gy + 14, x + n * 9, gy + 16, CC["far_rim"])


def f_tomb(L, x, y, r):
    """A wall tomb: an arch over a marble chest, an effigy lying on it."""
    L.ell(x - 18, 100, x + 18, 124, "#141020")
    L.rect(x - 18, 112, x + 18, 152, "#141020")
    L.rect(x - 14, 132, x + 14, 150, "#6a6488")
    L.rect(x - 12, 128, x + 12, 132, "#a49c8c")


# near painters: on the nave floor
def m_pier(L, x, y, r):
    """A pier of the nave from floor to vault, its capital gilded, the arch springing from it."""
    w = r.randint(6, 9)
    L.rect(x - w, 0, x + w, 152, CC["mid"])
    L.line([(x - w, 0), (x - w, 150)], CC["mid_rim"])
    L.rect(x - w - 3, 18, x + w + 3, 22, "#b38f2e")
    L.rect(x - w - 3, 140, x + w + 3, 152, CC["mid"])


def m_pews(L, x, y, r):
    """Rows of pews seen end-on, their backs a little lit."""
    for i in range(r.randint(2, 5)):
        px = x + i * 16
        L.rect(px, y - 12, px + 12, y + 4, "#2a1810")
        L.rect(px, y - 14, px + 2, y + 4, OAK)


def m_candelabrum(L, x, y, r):
    """A standing candelabrum, seven branches, all lit."""
    h = r.randint(30, 46)
    L.rect(x - 1, y - h, x + 1, y + 4, "#5a4a26")
    L.rect(x - 6, y + 1, x + 6, y + 4, "#5a4a26")
    L.line([(x - 10, y - h + 6), (x - 10, y - h), (x + 10, y - h), (x + 10, y - h + 6)], "#5a4a26")
    for cx in range(x - 10, x + 11, 5):
        L.rect(cx, y - h - 4, cx, y - h, WAX)
        L.d.point((cx, y - h - 5), fill=hexc(FLAME))


def m_chandelier(L, x, y, r):
    top = r.randint(40, 70)
    pr.Open.chain(L, x, 0, top, CC["mid_rim"])
    L.line([(x, top - 3), (x, top)], CC["mid_rim"])   # the last link reaches the dish
    L.ell(x - 12, top, x + 12, top + 4, "#5a4a26")
    for cx in range(x - 9, x + 10, 6):
        L.d.point((cx, top - 2), fill=hexc(FLAME))


CAVES = {
    # n: (vault top, wall), wall (base, amp), far sights, how many; near (base, amp), near sights, how many
    1: (("#141020", "#2a2440"), (20, 8), [f_lancets, f_saint, f_banner, f_chapel], 36, (138, 6), [m_pier, m_candelabrum, m_pews], 22),
    2: (("#141020", "#2a2440"), (16, 6), [f_lancets, f_gallery, f_lancets, f_censer], 38, (138, 6), [m_pier, m_pews, m_pews, m_chandelier], 24),
    3: (("#141020", "#2c2440"), (22, 8), [f_saint, f_chapel, f_saint, f_lancets, f_banner], 36, (138, 6), [m_pier, m_candelabrum, m_pews], 22),
    4: (("#120e1e", "#28223c"), (24, 10), [f_chapel, f_lancets, f_gallery, f_censer], 36, (138, 6), [m_pier, m_pews, m_chandelier], 22),
    5: (("#141020", "#2a2440"), (18, 8), [f_censer, f_lancets, f_banner, f_censer, f_saint], 36, (138, 6), [m_pier, m_candelabrum, m_chandelier], 22),
    6: (("#141020", "#2c2644"), (14, 6), [f_organ, f_lancets, f_gallery, f_rose], 34, (138, 6), [m_pier, m_pews, m_candelabrum], 23),
    7: (("#120e1e", "#2a2440"), (20, 8), [f_rose, f_saint, f_lancets, f_chapel], 34, (138, 6), [m_pier, m_candelabrum, m_chandelier], 22),
    8: (("#141020", "#2a2440"), (18, 10), [f_banner, f_lancets, f_gallery, f_banner, f_saint], 36, (138, 6), [m_pier, m_pews, m_chandelier], 22),
    9: (("#100c1a", "#241e36"), (26, 10), [f_tomb, f_chapel, f_saint, f_tomb, f_lancets], 34, (138, 6), [m_pier, m_candelabrum, m_pews], 22),
    10: (("#141020", "#2e2848"), (12, 6), [f_rose, f_lancets, f_banner, f_organ, f_lancets], 34, (138, 6), [m_pier, m_candelabrum, m_chandelier], 23),
}


def courses(L, wall):
    a = np.array(L.img)
    c = hexc(wall)[:3]
    is_wall = (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]) & (a[..., 3] > 0)
    ys, xs = np.arange(a.shape[0]), np.arange(a.shape[1])
    row = ys // 10
    seam = (ys[:, None] % 10 == 0) | ((xs[None, :] + (row[:, None] % 2) * 12) % 24 == 0)
    a[is_wall & seam] = np.array(hexc(mix(wall, "#000000", 0.25)))
    L.img.paste(Image.fromarray(a))


def open_cathedral(n):
    """The aisle wall under its vault with its windows, chapels and saints; then the nave: piers, pews, candles."""
    (top, bot), (wb, wa), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    hs = f.ridge(n * 100 + 31, wb, wa, CC["far"], CC["far_rim"], step=40, rough=0, harm=(2, 5, 11, 29), masses=3, lift=10)
    vault = mix(CC["far"], "#000000", 0.4)
    f.ceiling(n * 100 + 30, vault, 10, 4)
    courses(f, CC["far"])
    scatter(f, n * 100 + 32, fn, fpool, hs, start=40)
    mh = m.ridge(n * 100 + 34, mb + 2, ma, CC["mid"], CC["mid_rim"], step=20, rough=0, harm=(3, 8, 17, 37), masses=2, lift=4)
    m.ceiling(n * 100 + 36, CC["mid"], 6, 2)
    scatter(m, n * 100 + 37, mn, mpool, mh)
    f.fills, m.fills = [CC["far"]], [CC["mid"]]
    return (top, bot), f, m


def sky_of(top, bot, seed):
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(bot), 0, H, 6)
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
        (top, bot), f_, m_ = open_cathedral(n)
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
    sheet.save(os.path.join(ROOT, "Art", "Previews", "cathedral_rooms.png"))


if __name__ == "__main__":
    main()
