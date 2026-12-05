"""
The Chasm of Echoes (1-3), ten open backdrops in the old 1-3 look (act1.chasm_layers: CHASM palette): the far wall of
the chasm across the dark, pillars of rock rising out of the deep, old rope bridges slung between their tops, rings of
sound in the dark below. Built on the Pit's open kit (pit_rooms.Open, scatter, depth_shade): every location its own
skyline and pool of sights, never the same one twice running, nothing in the air - every bridge hangs between two
pillars that stand on the bottom, every ladder rests on a ledge.

Reads  Assets/Resources/Art/Backgrounds/1-3_ChasmOfEchoes/*.png (floor, ledges)
Writes Assets/Resources/Art/Backgrounds/1-3_ChasmOfEchoes/cave<1..10>/  0_sky 1_far 2_mid + the floor art,
and Art/Previews/chasm_rooms.png.
Run:  python Tools/ArtGen/chasm_rooms.py
"""
import glob
import math
import os
import random
import shutil
import numpy as np
from PIL import Image, ImageDraw
import pit_rooms as pr
from pit_rooms import Open, every, scatter, mix, column, depth_shade, ladder, WW
from halls_rooms import LW
from pixel import hexc
from world import W, H, BLACK, bands, soft_shaft

ROOT = pr.ROOT
BASE = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "1-3_ChasmOfEchoes")
CC = dict(far="#141a2c", far_rim="#263052", mid="#0c0f1a", mid_rim="#2a3a5a")
PILLAR, PILLAR_RIM = "#1c2440", "#3a4a78"
ROPE, PLANK = "#4a4638", "#3a3428"
ECHO, ECHO_D = "#4fa6b8", "#2a6478"
LAMP = "#c08a3a"


def pillar(L, x, top, w, r):
    """A pillar of rock from the bottom of the layer up to `top`, a flat top with a lit lip."""
    lean = r.randint(-3, 3)
    L.poly([(x - w - 4, H), (x - w + lean, top + 6), (x - w + 2 + lean, top), (x + w - 2 + lean, top), (x + w + lean, top + 4), (x + w + 4, H)], PILLAR)
    L.line([(x - w + 2 + lean, top), (x + w - 2 + lean, top)], PILLAR_RIM)
    return x + lean


def bridge(L, x0, y0, x1, y1, r, broken=False):
    """A plank bridge between two pillar tops: a post at each end, a sagging deck, a rope rail."""
    w = x1 - x0
    sag = r.randint(5, 12)
    for px, py in ((x0, y0), (x1, y1)):
        L.line([(px, py), (px, py - 8)], PLANK, 2)
    deck = [(x0 + k, int(y0 + (y1 - y0) * k / w + sag * math.sin(math.pi * k / w))) for k in range(0, w + 1, 2)]
    if broken:                                                        # snapped in the middle: each half hangs from its own end
        cut = len(deck) // 2 + r.randint(-3, 3)
        left = [(x0 + (px - x0) * 0.25, y0 + (px - x0) * 0.9) for px, _ in deck[:cut]]
        right = [(x1 - (x1 - px) * 0.25, y1 + (x1 - px) * 0.9) for px, _ in deck[cut:]]
        for part in (left, right):
            L.line(part, ROPE)
            for px, py in part[::3]:
                L.line([(px - 2, py), (px + 2, py)], PLANK)
        return
    for px, py in deck[::2]:
        L.line([(px, py), (px, py + 2)], PLANK)
    L.line(deck, "#5a5444")
    L.line([(px, py - 7) for px, py in deck], ROPE)
    for px, py in deck[4::8]:
        L.line([(px, py - 7), (px, py)], ROPE)


def rings(L, cx, cy, r, n=3):
    for k in range(n):
        rr = 8 + k * 10
        L.d.arc([cx - rr * 2, cy - rr, cx + rr * 2, cy + rr], 200, 340, fill=hexc(ECHO if k == 0 else ECHO_D if k == 1 else CC["far_rim"]))


# far painters: (layer, x, ground y at x, rng)
def f_span(L, x, y, r):
    """Two pillars out of the deep, a bridge between their tops."""
    w = r.randint(60, 120)
    t0, t1 = r.randint(50, 90), r.randint(50, 90)
    a = pillar(L, x, t0, r.randint(7, 12), r)
    b = pillar(L, x + w, t1, r.randint(7, 12), r)
    bridge(L, a + 4, t0, b - 4, t1, r)


def f_broken(L, x, y, r):
    """Two pillars and the bridge between them snapped, both halves hanging down the pillars' sides."""
    w = r.randint(50, 90)
    t0, t1 = r.randint(55, 90), r.randint(55, 90)
    a = pillar(L, x, t0, r.randint(7, 11), r)
    b = pillar(L, x + w, t1, r.randint(7, 11), r)
    bridge(L, a + 4, t0, b - 4, t1, r, broken=True)


def f_pillar(L, x, y, r):
    """A lone pillar, an anchor post on its top with the rope's end hanging down its face."""
    t = r.randint(40, 100)
    px = pillar(L, x, t, r.randint(6, 14), r)
    if r.random() < 0.6:
        L.line([(px, t), (px, t - 10)], PLANK, 2)
        L.line([(px + 1, t - 6), (px + 6, t + 4), (px + 8, t + r.randint(20, 50))], ROPE)


def f_rings(L, x, y, r):
    """Rings of sound in the dark under the bridges: something below answered."""
    rings(L, x, min(y - 12, r.randint(96, 124)), r, r.randint(2, 3))


def f_echostone(L, x, y, r):
    """An echo stone on the far ridge, a faint ring of light in its face."""
    w = r.randint(5, 9)
    L.poly([(x - w, y + 2), (x - w + 2, y - w * 2), (x + 1, y - w * 2 - 3), (x + w, y - w * 2 + 2), (x + w, y + 2)], CC["far"])
    L.d.ellipse([x - 3, y - w - 3, x + 3, y - w + 3], outline=hexc(ECHO))


def f_stalag(L, x, y, r):
    for i in range(r.randint(2, 5)):
        sx, h, w = x + i * r.randint(6, 12), r.randint(10, 34), r.randint(3, 6)
        L.poly([(sx - w, y + 2), (sx, y - h), (sx + w, y + 2)], CC["far"])
        L.line([(sx, y - h), (sx + w, y + 2)], CC["far_rim"])


def f_climb(L, x, y, r):
    """A pillar with a ledge partway up and a ladder from the ridge to the ledge."""
    t = r.randint(40, 70)
    px = pillar(L, x, t, r.randint(8, 12), r)
    ly = r.randint(t + 20, min(y - 10, t + 50)) if y - 10 > t + 20 else t + 20
    L.rect(px - 18, ly, px - 6, ly + 3, PILLAR)
    L.line([(px - 18, ly), (px - 6, ly)], PILLAR_RIM)
    ladder(L, px - 20, y + 1, px - 16, ly + 1)


def f_tower(L, x, y, r):
    """A watchtower on a pillar, a slit window, its roof gone."""
    t = r.randint(60, 90)
    px = pillar(L, x, t, 12, r)
    h = r.randint(20, 34)
    L.rect(px - 8, t - h, px + 8, t + 1, "#1a2036")
    for k in range(px - 8, px + 9, 5):
        L.rect(k, t - h - 3, k + 2, t - h, "#1a2036")
    L.rect(px - 1, t - h + 8, px + 1, t - h + 14, "#05060c")


def f_fallen_tower(L, x, y, r):
    """A tower come down across the ridge: its drum on its side, the stones of its top scattered."""
    w = r.randint(30, 50)
    L.rect(x, y - 12, x + w, y + 2, "#1a2036")
    L.ell(x + w - 6, y - 12, x + w + 6, y + 2, "#22283e")
    for k in range(x + 4, x + w, 6):
        L.line([(k, y - 12), (k, y + 1)], CC["far"])
    for i in range(3):
        L.rect(x - 14 - i * 7, y - 3, x - 10 - i * 7, y + 2, "#1a2036")


def f_roost(L, x, y, r):
    """Bats asleep under the vault, a row of small dark shapes hung from a stalactite."""
    ln = r.randint(20, 40)
    L.poly([(x - 8, 8), (x + 8, 8), (x + 1, 8 + ln)], mix(CC["far"], "#000000", 0.4))
    for k in range(r.randint(3, 6)):
        bx, by = x + r.randint(-14, 14), 10 + r.randint(0, ln // 2)
        L.rect(bx - 1, by, bx + 1, by + 4, "#0a0a12")


def f_nest(L, x, y, r):
    """A shrieker nest on a pillar top: a heap of rags and bones."""
    t = r.randint(70, 110)
    px = pillar(L, x, t, r.randint(10, 16), r)
    L.ell(px - 10, t - 6, px + 10, t + 2, "#2a2c3a")
    for k in range(3):
        L.line([(px - 6 + k * 5, t - 4), (px - 4 + k * 5, t - 9)], "#5c5a56")


def f_skin(L, x, y, r):
    """The wyrm's shed skin draped over the ridge, pale, long."""
    w = r.randint(60, 110)
    pts = [(x + k, y - 3 + int(3 * math.sin(k / 9))) for k in range(0, w, 3)]
    L.line(pts, "#3e3a52", 4)
    L.line([(px, py - 1) for px, py in pts], "#56506e")


def f_lamp(L, x, y, r):
    h = r.randint(16, 26)
    L.line([(x, y + 2), (x, y - h)], PLANK, 2)
    L.line([(x, y - h + 1), (x + 5, y - h + 1)], PLANK)
    L.rect(x + 4, y - h + 2, x + 6, y - h + 5, LAMP)


def f_ring_stones(L, x, y, r):
    """Standing stones round the end of the ledge, each with a faint ring in it."""
    for i in range(r.randint(3, 5)):
        sx, h = x + i * r.randint(12, 18), r.randint(12, 24)
        L.poly([(sx - 4, y + 2), (sx - 3, y - h), (sx + 3, y - h - 2), (sx + 4, y + 2)], CC["far"])
        L.d.point((sx, y - h // 2), fill=hexc(ECHO))


# near painters: on the mid ridge
def m_spire(L, x, y, r):
    pr.m_spire(L, x, y, r, CC["mid"], CC["mid_rim"])


def m_boulder(L, x, y, r):
    w, h = r.randint(10, 26), r.randint(8, 20)
    L.poly([(x - w, y + 4), (x - w + 4, y - h + 4), (x + r.randint(-4, 4), y - h), (x + w, y - h // 2), (x + w + 2, y + 4)], CC["mid"])
    L.line([(x - w + 4, y - h + 4), (x, y - h)], CC["mid_rim"])


def m_stalags(L, x, y, r):
    for i in range(r.randint(2, 4)):
        sx, h, w = x + i * r.randint(8, 14), r.randint(20, 70), r.randint(4, 9)
        L.poly([(sx - w, 150), (sx - 1, 150 - h + 6), (sx, 150 - h), (sx + w, 150)], CC["mid"])
        L.line([(sx, 150 - h), (sx + w, 150)], CC["mid_rim"])


def m_post(L, x, y, r):
    """A bridge post at the near edge, the rope off it going down into the dark below the road."""
    h = r.randint(24, 44)
    L.rect(x - 3, 150 - h, x + 3, 150, "#14121a")
    L.line([(x + 2, 150 - h + 6), (x + 14, 150 - h + 20), (x + 18, 150)], ROPE)


def m_echo(L, x, y, r):
    """A tall echo stone near by, the ring in it dim."""
    h, w = r.randint(30, 50), r.randint(8, 12)
    L.poly([(x - w, 150), (x - w + 2, 150 - h + 6), (x, 150 - h), (x + w - 2, 150 - h + 4), (x + w, 150)], CC["mid"])
    L.d.ellipse([x - 4, 150 - h + 12, x + 4, 150 - h + 20], outline=hexc(ECHO_D))


CAVES = {
    # n: (sky top, sky bottom, shaft), far ridge (base, amp, colour, rim), far sights, how many; near ridge, near sights, how many
    1: (("#06080e", "#1a2440", [(150, 0), (196, 0), (240, H), (130, H)]), (126, 12, CC["far"], CC["far_rim"]),
        [f_span, f_pillar, f_rings, f_echostone], 17, (130, 10), [m_post, m_boulder, m_spire], 12),
    2: (("#05070c", "#162038", None), (134, 8, CC["far"], CC["far_rim"]),
        [f_span, f_pillar, f_rings, f_stalag], 17, (132, 8), [m_post, m_stalags, m_boulder], 12),
    3: (("#06080e", "#1a2440", None), (128, 12, CC["far"], CC["far_rim"]),
        [f_broken, f_pillar, f_echostone, f_rings, f_span], 17, (130, 10), [m_echo, m_boulder, m_post], 12),
    4: (("#05070c", "#18223c", [(220, 0), (250, 0), (280, H), (190, H)]), (110, 18, CC["far"], CC["far_rim"]),
        [f_climb, f_pillar, f_stalag, f_rings], 16, (128, 10), [m_stalags, m_spire, m_boulder], 12),
    5: (("#04060a", "#141c30", None), (104, 16, CC["far"], CC["far_rim"]),
        [f_roost, f_stalag, f_echostone, f_climb], 17, (128, 10), [m_spire, m_stalags, m_echo], 13),
    6: (("#06080e", "#1a2440", None), (100, 20, CC["far"], CC["far_rim"]),
        [f_span, f_stalag, f_broken, f_roost], 17, (130, 12), [m_stalags, m_boulder, m_spire], 13),
    7: (("#06080e", "#1c2442", [(80, 0), (110, 0), (140, H), (60, H)]), (118, 14, CC["far"], CC["far_rim"]),
        [f_tower, f_fallen_tower, f_pillar, f_rings], 15, (130, 10), [m_boulder, m_spire, m_post], 12),
    8: (("#05070c", "#162038", None), (136, 8, CC["far"], CC["far_rim"]),
        [f_nest, f_pillar, f_broken, f_rings], 17, (134, 8), [m_spire, m_boulder, m_echo], 13),
    9: (("#06080e", "#1a2440", None), (124, 12, CC["far"], CC["far_rim"]),
        [f_skin, f_span, f_tower, f_broken, f_rings], 17, (130, 10), [m_post, m_stalags, m_boulder], 12),
    10: (("#04050a", "#141a30", None), (130, 10, "#10142a", "#222c4c"),
         [f_ring_stones, f_lamp, f_span, f_rings], 15, (132, 8), [m_echo, m_boulder, m_spire], 13),
}


def open_chasm(n):
    """The far wall of the chasm in haze, the vault and its teeth, a low near rim of the deep with pillars standing
    out of it and the sights; columns where the place is closed in; then the near ridge with its own sights."""
    (top, bot, shaft), (fb, fa, fc, frim), fpool, fn, (mb, ma), mpool, mn = CAVES[n]
    f, m = Open(), Open()
    haze, haze_rim = mix(fc, top, 0.45), mix(frim, top, 0.4)                 # the far wall, dim across the dark
    f.ridge(n * 100 + 48, fb - 40, fa, haze, haze_rim, step=3, rough=3, harm=(4, 9, 23, 47), masses=5, lift=40)
    vault = mix(fc, "#000000", 0.4)
    f.ceiling(n * 100 + 50, vault, 10, 8)
    f.clusters(n * 100 + 43, vault, frim, y0=10)
    rim = Open()                                                              # the near rim of the deep, drawn over the
    hs = rim.ridge(n * 100 + 41, fb + 6, fa, fc, frim, harm=(2, 6, 13, 31), masses=3, lift=30)   # pillars' feet
    scatter(f, n * 100 + 42, fn, fpool, hs)
    for x, rr in every(n * 100 + 51, 2, 300):
        if n in (5, 7):                                                       # the shelves and the tower are closed in
            column(f, x, 12, hs[min(x, WW - 1)] + 8, rr.randint(8, 14), vault, frim)
    mc, mrim = CC["mid"], CC["mid_rim"]
    mh = m.ridge(n * 100 + 44, mb + 2, ma, mc, mrim, harm=(3, 8, 17, 37), masses=4, lift=40)
    m.ceiling(n * 100 + 46, mc, 5, 4)
    m.clusters(n * 100 + 45, mc, mrim, y0=4)
    scatter(m, n * 100 + 47, mn, mpool, mh)
    f.fills, rim.fills, m.fills = [haze, PILLAR], [fc], [mc]
    return (top, bot, shaft), f, rim, m


def deep(img, y0=60, y1=140, low=0.25):
    """The bottomless part: below y0 everything behind the rim sinks into the dark, to `low` at y1."""
    a = np.array(img).astype(float)
    k = np.clip((np.arange(a.shape[0]) - y0) / (y1 - y0), 0, 1)
    a[..., :3] *= (1 - (1 - low) * k)[:, None, None]
    return Image.fromarray(a.astype(np.uint8))


def sky_of(top, bot, shaft, seed):
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc(top), hexc(bot), 0, H, 7)
    if shaft:
        soft_shaft(sky, shaft, hexc("#a0c8ff"), 16)
    r = random.Random(seed)
    d = ImageDraw.Draw(sky)
    for _ in range(40):
        d.point((r.randint(0, W - 1), r.randint(0, 140)), fill=hexc(ECHO))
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
        (top, bot, shaft), f_, rim, m_ = open_chasm(n)
        sky = sky_of(top, bot, shaft, n)
        far = deep(depth_shade(f_.img, f_.fills))
        far.alpha_composite(depth_shade(rim.img, rim.fills))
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
    sheet.save(os.path.join(ROOT, "Art", "Previews", "chasm_rooms.png"))


if __name__ == "__main__":
    main()
