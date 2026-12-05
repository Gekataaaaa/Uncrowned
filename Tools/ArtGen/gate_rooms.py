"""
The Gilded Gate (3-1), ten backdrops in the old 3-1 look (kingdom.gate_layers): dawn over Etheraion, the sky going
from night blue to a low warm sun; the city beyond the wall, roofs and spires with their windows lit, the cathedral's
needle, domes with gold on them, the palace far off; close by, the city wall itself, battlements along its top,
towers with azure roofs, dark gate arches, banners of the Eye hung down its face. Built on the open kit
(pit_rooms.Open, scatter, depth_shade): the far ridge is the city's roofline, the near ridge the wall, high here
and stepped down there.

Reads  Assets/Resources/Art/Backgrounds/3-1_GildedGate/*.png (floor, ledges)
Writes Assets/Resources/Art/Backgrounds/3-1_GildedGate/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/gate_rooms.png.
Run:  python Tools/ArtGen/gate_rooms.py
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
from ashen_rooms import tree
from pixel import hexc
from world import W, H, BLACK, bands, glow as world_glow

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "3-1_GildedGate")
GC = dict(far="#5a4a7a", far_rim="#7a6a9a", mid="#3a3456", mid_rim="#524a72")
LIT, GOLD = "#ffd87a", "#eed878"
DARK = "#1c1830"
AZURE, AZURE_LIT = "#4472bc", "#86b6ee"
ROOF = "#4a3c6a"


def windows(L, x0, x1, y0, y1, r, p=0.35):
    for wy in range(y0 + 3, y1 - 3, 7):
        for wx in range(x0 + 2, x1 - 2, 5):
            if r.random() < p:
                L.rect(wx, wy, wx + 1, wy + 2, LIT)


# far painters: (layer, x, roofline at x, rng); the city's buildings rise from the roofline
def f_houses(L, x, y, r):
    """A row of tall town houses, pointed roofs, a few windows lit for the early risers."""
    for i in range(r.randint(3, 6)):
        w, h = r.randint(7, 12), r.randint(14, 40)
        hx = x + i * r.randint(10, 15)
        L.rect(hx, y - h, hx + w, y + 2, GC["far"])
        L.poly([(hx - 2, y - h), (hx + w // 2, y - h - r.randint(8, 16)), (hx + w + 2, y - h)], ROOF)
        windows(L, hx, hx + w, y - h, y, r)


def f_spire(L, x, y, r):
    """A church needle over the roofs, a gold point catching the first sun."""
    w, h = r.randint(8, 12), r.randint(40, 70)
    L.rect(x - w // 2, y - h // 2, x + w // 2, y + 2, GC["far"])
    L.poly([(x - w // 2 - 2, y - h // 2), (x, y - h), (x + w // 2 + 2, y - h // 2)], ROOF)
    L.rect(x, y - h - 6, x, y - h, GC["far_rim"])
    L.d.point((x, y - h - 7), fill=hexc(GOLD))
    L.rect(x - 1, y - h // 2 + 6, x + 1, y - h // 2 + 10, LIT)


def f_dome(L, x, y, r):
    """A domed hall, its lantern gilded."""
    w = r.randint(12, 20)
    L.rect(x - w, y - w // 2, x + w, y + 2, GC["far"])
    L.ell(x - w + 2, y - w - w // 2, x + w - 2, y - w // 2 + w // 2, ROOF)
    L.rect(x - 1, y - w - w // 2 - 6, x + 1, y - w - w // 2, GOLD)
    windows(L, x - w, x + w, y - w // 2, y, r, 0.5)


def f_cathedral(L, x, y, r):
    """The Cathedral of the Eye over the city: two towers, the nave between, the rose window lit."""
    h = r.randint(60, 90)
    for tx in (x - 14, x + 14):
        L.rect(tx - 6, y - h, tx + 6, y + 2, GC["far"])
        L.poly([(tx - 8, y - h), (tx, y - h - 24), (tx + 8, y - h)], ROOF)
        L.d.point((tx, y - h - 25), fill=hexc(GOLD))
    L.rect(x - 8, y - h + 20, x + 8, y + 2, GC["far"])
    L.ell(x - 5, y - h + 26, x + 5, y - h + 36, LIT)
    L.ell(x - 2, y - h + 29, x + 2, y - h + 33, AZURE)


def f_palace(L, x, y, r):
    """The palace far up on its hill: towers on towers, the highest flying the azure."""
    for i, (dx, h) in enumerate(((-24, 40), (-12, 60), (0, 80), (12, 56), (24, 36))):
        L.rect(x + dx - 5, y - h, x + dx + 5, y + 2, GC["far"])
        L.poly([(x + dx - 7, y - h), (x + dx, y - h - 14), (x + dx + 7, y - h)], ROOF)
        windows(L, x + dx - 5, x + dx + 5, y - h, y, r, 0.3)
    L.rect(x, y - 108, x, y - 94, GC["far_rim"])
    L.poly([(x + 1, y - 108), (x + 9, y - 105), (x + 1, y - 102)], AZURE)


def f_aqueduct(L, x, y, r):
    """The aqueduct bringing water to the high town, its arches over the roofs."""
    n = r.randint(4, 8)
    top = y - r.randint(20, 30)
    L.rect(x, top, x + n * 12, top + 5, GC["far"])
    for i in range(n):
        ax = x + i * 12
        L.rect(ax, top + 5, ax + 3, y + 2, GC["far"])
    L.line([(x, top), (x + n * 12, top)], GC["far_rim"])


def f_cypress(L, x, y, r):
    """Cypresses in a garden between the houses, dark spears."""
    for i in range(r.randint(2, 5)):
        cx, h = x + i * r.randint(5, 8), r.randint(14, 30)
        L.poly([(cx - 3, y + 2), (cx - 3, y - h // 2), (cx, y - h), (cx + 3, y - h // 2), (cx + 3, y + 2)], "#3a3054")


def f_flags(L, x, y, r):
    """Tall poles over the roofs, each with a long azure pennant streaming in the dawn wind."""
    for i in range(r.randint(2, 4)):
        fx, h = x + i * r.randint(12, 20), r.randint(30, 50)
        L.rect(fx, y - h, fx, y + 2, GC["far_rim"])
        L.poly([(fx + 1, y - h), (fx + 14, y - h + 3), (fx + 1, y - h + 6)], AZURE)


# near painters: on the wall's top
def m_tower(L, x, y, r):
    """A round tower of the wall, its conical roof azure, an arrow slit and a lit window."""
    w, h = r.randint(9, 14), r.randint(20, 40)
    L.rect(x - w, y - h, x + w, 152, GC["mid"])
    L.line([(x - w, y - h), (x - w, 150)], GC["mid_rim"])
    L.poly([(x - w - 3, y - h), (x, y - h - r.randint(18, 30)), (x + w + 3, y - h)], AZURE)
    L.line([(x - w - 3, y - h), (x, y - h - 20)], AZURE_LIT)
    L.rect(x - 1, y - h + 8, x + 1, y - h + 14, LIT)
    L.rect(x - 1, y - h + 22, x, y - h + 28, DARK)


def m_arch(L, x, y, r):
    """A gate arch in the wall face, dark through to the far side."""
    w = r.randint(10, 16)
    top = min(y + 14, 120)
    L.ell(x - w, top - w, x + w, top + w, DARK)
    L.rect(x - w, top, x + w, 152, DARK)


def m_banner(L, x, y, r):
    """A long banner of the Eye hung from the battlements down the wall's face."""
    ln = r.randint(26, 44)
    top = y + 4
    L.poly([(x, top), (x + 12, top), (x + 12, top + ln), (x + 6, top + ln - 6), (x, top + ln)], AZURE)
    L.line([(x, top), (x, top + ln - 1)], AZURE_LIT)
    L.rect(x + 4, top + 8, x + 8, top + 10, GOLD)


def m_lamp(L, x, y, r):
    """A lamp on a bracket on the wall's face, still lit from the night."""
    ly = y + r.randint(16, 30)
    L.line([(x, ly), (x + 5, ly)], DARK)
    L.rect(x + 4, ly + 1, x + 7, ly + 5, LIT)
    L.rect(x + 3, ly, x + 8, ly, DARK)


def m_buttress(L, x, y, r):
    """A buttress stepping out of the wall from its foot."""
    w = r.randint(5, 8)
    L.poly([(x - w, 152), (x - w, y + 10), (x, y + 4), (x + w, y + 10), (x + w, 152)], GC["mid"])
    L.line([(x - w, y + 10), (x - w, 150)], GC["mid_rim"])


def m_cypress(L, x, y, r):
    """A tall cypress in front of the wall."""
    h = r.randint(40, 70)
    L.poly([(x - 5, 152), (x - 5, 150 - h // 2), (x, 150 - h), (x + 5, 150 - h // 2), (x + 5, 152)], "#24203a")


CAVES = {
    # n: (sky top, glow), roofline (base, amp), far sights, how many; wall top (base, amp), near sights, how many
    1: (("#1c2550", "#f0a060"), (104, 10), [f_houses, f_spire, f_cypress, f_houses, f_flags], 34, (118, 20), [m_tower, m_arch, m_banner, m_lamp], 26),
    2: (("#1e2652", "#ec9a5e"), (100, 8), [f_houses, f_dome, f_houses, f_cypress], 34, (110, 18), [m_banner, m_lamp, m_arch, m_buttress], 26),
    3: (("#1c2550", "#f4a862"), (106, 10), [f_houses, f_cypress, f_flags, f_houses, f_dome], 34, (122, 16), [m_cypress, m_lamp, m_banner, m_tower], 25),
    4: (("#202852", "#f0a464"), (102, 12), [f_houses, f_spire, f_aqueduct, f_houses], 34, (114, 20), [m_buttress, m_banner, m_tower, m_lamp], 26),
    5: (("#1c2550", "#e89860"), (98, 10), [f_houses, f_flags, f_spire, f_dome], 34, (106, 18), [m_tower, m_lamp, m_arch, m_buttress], 26),
    6: (("#222a54", "#f0aa6a"), (104, 8), [f_houses, f_cathedral, f_houses, f_cypress, f_spire], 32, (118, 16), [m_banner, m_banner, m_lamp, m_cypress], 26),
    7: (("#202852", "#f2ac6a"), (96, 12), [f_houses, f_aqueduct, f_dome, f_flags], 34, (104, 22), [m_buttress, m_tower, m_banner], 25),
    8: (("#1e2650", "#ec9c62"), (102, 10), [f_houses, f_spire, f_cypress, f_houses], 34, (110, 20), [m_arch, m_lamp, m_buttress, m_tower], 26),
    9: (("#242c56", "#f4b070"), (100, 10), [f_houses, f_dome, f_flags, f_palace, f_houses], 32, (114, 18), [m_banner, m_buttress, m_lamp], 25),
    10: (("#262e58", "#f8b874"), (96, 10), [f_palace, f_houses, f_spire, f_flags, f_cathedral], 30, (106, 18), [m_tower, m_banner, m_arch, m_banner], 26),
}


def battlements(L, hs, col):
    """Merlons all along the wall's top, following its steps."""
    for x in range(0, pr.WW - 4, 8):
        y = min(hs[x], hs[x + 4])
        L.rect(x, y - 5, x + 4, y, col)


def masonry(L, wall):
    """Courses of the wall's dressed stone, as on the old wall: mortar lines, joints staggered row by row."""
    a = np.array(L.img)
    c = hexc(wall)[:3]
    is_wall = (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2]) & (a[..., 3] > 0)
    ys, xs = np.arange(a.shape[0]), np.arange(a.shape[1])
    row = ys // 7
    seam = (ys[:, None] % 7 == 0) | ((xs[None, :] + (row[:, None] % 2) * 8) % 16 == 0)
    a[is_wall & seam] = np.array(hexc(mix(wall, "#000000", 0.3)))
    L.img.paste(Image.fromarray(a))


def open_gate(n):
    """The city far off in haze, the city's own roofline with its sights; then the wall: battlements, towers, arches,
    banners, lamps."""
    (top, glow), (fb, fa), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    r = random.Random(n * 41)
    haze = mix(GC["far"], glow, 0.4)
    hz = f.ridge(n * 100 + 58, fb - 20, fa, haze, mix(GC["far_rim"], glow, 0.4), step=3, rough=2, harm=(4, 9, 23, 47), masses=4, lift=14)
    x = 10
    while x < pr.WW - 20:                                         # the far town: small roofs and needles on the haze
        w, h = r.randint(4, 9), r.randint(4, 18)
        f.rect(x, hz[x] - h, x + w, hz[x] + 2, haze)
        f.poly([(x - 1, hz[x] - h), (x + w // 2, hz[x] - h - r.randint(4, 10 if r.random() < 0.9 else 26)), (x + w + 1, hz[x] - h)], haze)
        x += r.randint(5, 14)
    hs = f.ridge(n * 100 + 51, fb, fa, GC["far"], GC["far_rim"], step=8, rough=0, harm=(2, 5, 11, 29), masses=3, lift=10)
    scatter(f, n * 100 + 52, fn, fpool, hs, start=40)
    mh = m.ridge(n * 100 + 54, mb, ma, GC["mid"], GC["mid_rim"], step=40, rough=0, harm=(2, 5, 9, 17), masses=4, lift=26)
    masonry(m, GC["mid"])
    battlements(m, mh, GC["mid"])
    scatter(m, n * 100 + 57, mn, mpool, mh)
    f.fills, m.fills = [GC["far"], haze], [GC["mid"]]
    return (top, glow), f, m


def sky_of(top, glow, seed):
    """Dawn: night blue above, the low sun and its glow, long clouds lit from under, a few last stars."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(glow), 0, H, 8)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    gx = r.randint(50, W - 50)
    world_glow(sky, gx, 112, 88, hexc("#ffe8a0"), 0.4, 4, sky=True, squash=88 / 56)   # the low sun's glow
    d.ellipse([gx - 12, 100, gx + 12, 124], fill=hexc("#fff3c8"))
    for _ in range(r.randint(2, 4)):
        cx, cy, w = r.randint(-40, W), r.randint(18, 70), r.randint(40, 90)
        d.rectangle([cx, cy, cx + w, cy + 2], fill=hexc("#5a5a90"))
        d.rectangle([cx + w // 5, cy - 2, cx + w * 3 // 4, cy], fill=hexc("#7a6a9a"))
    for _ in range(12):
        d.point((r.randint(0, W - 1), r.randint(0, 40)), fill=hexc("#ffe8a0"))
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
        (top, glow), f_, m_ = open_gate(n)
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
    sheet.save(os.path.join(ROOT, "Art", "Previews", "gate_rooms.png"))


if __name__ == "__main__":
    main()
