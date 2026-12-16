"""
Interface ideas as full 1920x1080 mock screens, put together from the game's own sprites, Hollows skin and font.
Nothing here is loaded by the game: it only reads Assets/Resources and writes to

  Art/Concepts/UI/1_fight_hud.png, 2_boss_fight.png, 3_item_compare.png, 4_map_card.png, 5_death.png, 6_cleared.png,
  7_town_service.png, 8_death_boss.png

Run:  python Tools/ArtGen/ui_concepts.py [number ...]
"""
import math
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont

from dodge_icons import draw as dodge

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = os.path.join(ROOT, "Assets", "Resources")
OUT = os.path.join(ROOT, "Art", "Concepts", "UI")
W, H = 1920, 1080
U = 3          # screen pixels per art pixel of the UI
WORLD = 5      # of mobs and the hero (ArtKit: an integer 5x at 1080p)

TEAL, MUTED, DIM = (158, 224, 232), (168, 194, 204), (122, 145, 156)
WHITE, GOLD, INK = (240, 246, 246), (237, 217, 120), (7, 13, 16)
SOFT = (200, 222, 228)
GOOD, BAD = (122, 232, 140), (255, 118, 110)
HP, MANA, XP, BOSS = (217, 41, 46), (56, 115, 250), (77, 199, 204), (158, 51, 184)
RAR = dict(Common=(168, 168, 178), Rare=(115, 204, 255), Epic=(191, 107, 255), Legendary=(255, 219, 77),
           Mythic=(255, 115, 170), Unique=(77, 242, 178))


# ------------------------------------------------------------------ pieces
def art(path):
    return Image.open(os.path.join(RES, "Art", path + ".png")).convert("RGBA")


def big(im, s):
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def fit(im, n):
    return im.resize((n, n), Image.NEAREST)


def tint(im, c):
    return ImageChops.multiply(im, Image.new("RGBA", im.size, tuple(c[:3]) + (255,)))


def skin(name):
    own = os.path.join(RES, "Art", "UI", "Hollows", name + ".png")
    return art("UI/Hollows/" + name) if os.path.exists(own) else art("UI/" + name)


def put(cv, im, cx, cy):
    """Centred; may hang over the canvas edge."""
    cv.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def nine(name, w, h, s=U):
    """A 9-sliced skin piece of w x h screen pixels."""
    b = int(re.search(r"_9s(\d+)", name).group(1))
    src = skin(name)
    aw, ah = max(2 * b, round(w / s)), max(2 * b, round(h / s))
    out = Image.new("RGBA", (aw, ah))
    xs = [(0, b), (b, src.width - b), (src.width - b, src.width)]
    ys = [(0, b), (b, src.height - b), (src.height - b, src.height)]
    dx, dy = [(0, b), (b, aw - b), (aw - b, aw)], [(0, b), (b, ah - b), (ah - b, ah)]
    for (x0, x1), (a0, a1) in zip(xs, dx):
        for (y0, y1), (b0, b1) in zip(ys, dy):
            if a1 > a0 and b1 > b0:
                out.paste(src.crop((x0, y0, x1, y1)).resize((a1 - a0, b1 - b0), Image.NEAREST), (a0, b0))
    return big(out, s)


def box(cv, name, x, y, w, h, s=U):
    cv.alpha_composite(nine(name, w, h, s), (int(x), int(y)))


FONTS = {}


def font(size):
    if size not in FONTS:
        FONTS[size] = ImageFont.truetype(os.path.join(RES, "Fonts", "alagard.ttf"), size)
    return FONTS[size]


def width(s, size=32):
    return int(font(size).getlength(s))


def text(cv, x, y, s, size=32, color=WHITE, align="l", outline=True):
    """One line, y = its middle. Sizes are steps of 16 px, as CrispText."""
    d = ImageDraw.Draw(cv)
    d.fontmode = "1"
    x = int(x - {"l": 0, "c": width(s, size) / 2, "r": width(s, size)}[align])
    o = max(1, size // 16)
    if outline:
        for ox, oy in ((-o, 0), (o, 0), (0, -o), (0, o), (o, o), (-o, o), (o, -o), (-o, -o), (0, 2 * o)):
            d.text((x + ox, y + oy), s, font=font(size), fill=(5, 8, 10), anchor="lm")
    d.text((x, y), s, font=font(size), fill=color, anchor="lm")


def wrap(s, w, size):
    lines, cur = [], ""
    for word in s.split():
        if cur and width(cur + " " + word, size) > w:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return lines + [cur]


def bar(cv, x, y, w, h, frac, color, chip=0.0, chip_color=(255, 240, 214)):
    """HUD pill bar: trough, the last hit draining away (chip), fill, rim."""
    s = max(1, h // 16)
    cv.alpha_composite(nine("pill_9s7", w, h, s), (x, y))
    mask = nine("pill_mask_9s7", w - 4 * s, h - 2 * s, s).getchannel("A")
    iw, ih = mask.size
    fill = Image.new("RGBA", (iw, ih))
    d = ImageDraw.Draw(fill)
    if chip > frac:
        d.rectangle([0, 0, int(iw * chip), ih], fill=chip_color + (255,))
    f = int(iw * frac)

    def tone(k):
        return tuple(min(255, int(c * k)) for c in color) + (255,)
    if f:
        d.rectangle([0, 0, f, ih], fill=tone(1))
        d.rectangle([0, 0, f, ih * 3 // 10], fill=tone(1.3))
        d.rectangle([0, ih * 7 // 10, f, ih], fill=tone(0.7))
    fill.putalpha(ImageChops.multiply(fill.getchannel("A"), mask))
    cv.alpha_composite(fill, (x + (w - iw) // 2, y + (h - ih) // 2))
    cv.alpha_composite(nine("pill_frame_9s7", w, h, s), (x, y))


SRC = open(os.path.join(ROOT, "Assets", "Scripts", "UI", "KeyIcons.cs"), encoding="utf-8").read()
GLYPHS = [{ch: re.findall(r'"([#.]+)"', rows) for ch, rows in re.findall(r"\['(.)'\] = new\[\] \{([^}]*)\}", part)}
          for part in SRC.split("Small = new()")[:2]]
MOUSE = re.findall(r'"([oLRdfs.]{11})"', SRC)


def key(k, s=U):
    """A key cap or the mouse, as KeyIcons draws them."""
    rim, lip, face, edge, skirt, dark, ink = [tuple(int(v * 255) for v in c) + (255,) for c in (
        (.2, .19, .25), (1, 1, 1), (.9, .9, .93), (.79, .79, .85), (.6, .6, .67), (.47, .47, .55), (.26, .25, .32))]
    if k in ("LMB", "RMB"):
        im = Image.new("RGBA", (11, 14))
        for y, row in enumerate(MOUSE[:14]):
            for x, ch in enumerate(row):
                c = {"o": rim, "d": dark, "f": face, "s": skirt, "L": face, "R": face}.get(ch)
                if ch == k[0]:
                    c = (255, 204, 82, 255)
                if c:
                    im.putpixel((x, y), c)
        return big(im, s)
    if k == "SPACE":   # the bar's own sign: the small glyphs have no P or A
        gl = [["#.............#", "#.............#", "###############"]]
    else:
        gl = [GLYPHS[0][k]] if len(k) == 1 and k in GLYPHS[0] else [GLYPHS[1][c] for c in k.upper() if c in GLYPHS[1]]
    w, h = sum(len(g[0]) for g in gl) + len(gl) - 1 + 8, 15
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 2, fill=skirt, outline=rim)
    d.line([(2, h - 2), (w - 3, h - 2)], fill=dark)
    d.rectangle([2, 1, w - 3, h - 5], fill=face)
    d.line([(2, 1), (w - 3, 1)], fill=lip)
    d.line([(2, h - 5), (w - 3, h - 5)], fill=edge)
    x = 4
    for g in gl:
        y0 = 2 + (h - 7 - len(g)) // 2
        for r, row in enumerate(g):
            for c, ch in enumerate(row):
                if ch == "#":
                    im.putpixel((x + c, y0 + r), ink)
        x += len(g[0]) + 1
    return big(im, s)


def ability(which):
    """IconFactory's 32x32 skill icons, ported."""
    n = 32
    px = {}
    steel, gold, leather, sky, ember, ruby = [tuple(int(v * 255) for v in c) + (255,) for c in (
        (.85, .87, .92), (1, .8, .25), (.55, .35, .2), (.55, .85, 1), (1, .5, .2), (.9, .2, .3))]
    white = (255, 255, 255, 255)

    def dot(cx, cy, r, c):
        for y in range(n):
            for x in range(n):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    px[x, y] = c

    def line(x0, y0, x1, y1, t, c):
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(steps + 1):
            x, y = x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps
            if t == 0:
                px[round(x), round(y)] = c
            else:
                dot(x, y, t * .75, c)

    def arc(cx, cy, r, t, a0, a1, c):
        for y in range(n):
            for x in range(n):
                if abs(math.hypot(x - cx, y - cy) - r) > t * .5 + .5:
                    continue
                a = math.degrees(math.atan2(y - cy, x - cx))
                if a0 >= 0 and a < 0:
                    a += 360
                if a0 <= a <= a1:
                    px[x, y] = c

    if which == "combo":
        line(11, 11, 27, 27, 2, steel)
        line(13, 13, 27, 27, 0, white)
        line(7, 14, 14, 7, 1, gold)
        line(4, 4, 9, 9, 1, leather)
        dot(3, 3, 1.5, gold)
        line(4, 22, 11, 27, 0, sky)
        line(6, 19, 13, 24, 0, sky)
        line(20, 4, 25, 11, 0, sky)
    elif which == "dash":
        line(10, 16, 25, 16, 2, steel)
        line(27, 16, 19, 24, 2, steel)
        line(27, 16, 19, 8, 2, steel)
        line(2, 10, 8, 10, 0, sky)
        line(1, 16, 6, 16, 0, sky)
        line(2, 22, 8, 22, 0, sky)
    elif which == "wide":
        arc(16, 16, 11, 2, 40, 320, sky)
        line(25, 23, 25, 16, 1, sky)
        line(25, 23, 18, 25, 1, sky)
        line(25, 9, 25, 16, 1, sky)
        line(25, 9, 18, 7, 1, sky)
        line(12, 12, 20, 20, 1, steel)
        line(10, 16, 16, 10, 0, gold)
    elif which == "cry":
        dot(9, 16, 4.5, ember)
        dot(10, 16, 2, ruby)
        arc(9, 16, 9, 1, -50, 50, ember)
        arc(9, 16, 14, 1, -45, 45, gold)
        arc(9, 16, 19, 1, -40, 40, ember)
    elif which == "roll":
        arc(15.5, 15.5, 10, 3, 45, 310, sky)
        arc(15.5, 15.5, 11, 0, 70, 200, white)
        for i in range(8):     # the arrow's head on the arc's end
            line(17 + i, 3 + i // 2, 27 - i // 3, 13 - i, 0, sky)
    else:
        for x in range(5, 27):
            zig = abs(((x - 5) / 21 * 4) % 2 - 1)
            for y in range(9, round(17 + 9 * zig) + 1):
                px[x, y] = gold
            px[x, 9] = px[x, 10] = leather
        dot(5, 26, 1.6, ruby)
        dot(15.5, 26, 1.6, white)
        dot(26, 26, 1.6, ruby)
        dot(15.5, 14, 2, ruby)
        line(15, 6, 10, 2, 0, sky)
        line(17, 6, 22, 2, 0, sky)
        line(16, 6, 16, 1, 0, sky)
    px = {(x, n - 1 - y): c for (x, y), c in px.items() if 0 <= x < n and 0 <= y < n}
    im = Image.new("RGBA", (n, n))
    for x, y in px:
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                if 0 <= x + ox < n and 0 <= y + oy < n:
                    im.putpixel((x + ox, y + oy), (15, 13, 20, 255))
    for at, c in px.items():
        im.putpixel(at, c)
    return im


# ------------------------------------------------------------------ the world behind
HOLLOWS = ("1-2_WeepingHollows", ["0_sky", "1_far", "2_mid", "3_ground"])
GROUND = 906


def scene(folder, layers, dim=1.0):
    cv = Image.new("RGBA", (320, 180), (0, 0, 0, 255))
    for layer in layers:
        cv.alpha_composite(art(f"Backgrounds/{folder}/{layer}"))
    cv = big(cv, 6)
    return ImageEnhance.Brightness(cv).enhance(dim) if dim != 1 else cv


def shade(cv, k, c=(4, 10, 14)):
    return Image.blend(cv, Image.new("RGBA", cv.size, c + (255,)), k)


def hero(cv, x, frame, y=GROUND):
    put(cv, big(art("Hero/knight_" + frame), WORLD), x, y - 24 * WORLD)


def trimmed(path):
    im = art(path)
    return im.crop(im.getbbox())


def mob(cv, x, name, level=None, hp=1.0, chip=0.0, flip=False, y=GROUND, elite=False):
    im = trimmed(name)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    im = big(im, WORLD)
    cv.alpha_composite(im, (x - im.width // 2, y - im.height))
    if level is None:
        return
    d = ImageDraw.Draw(cv)
    bx, by, bw = x - 30, y - im.height - 22, 100
    rim = GOLD if elite else INK
    d.rectangle([bx - 3, by - 3, bx + bw + 3, by + 11], fill=rim)
    d.rectangle([bx, by, bx + bw, by + 8], fill=(30, 12, 16))
    if chip:
        d.rectangle([bx, by, bx + int(bw * chip), by + 8], fill=(255, 240, 214))
    d.rectangle([bx, by, bx + int(bw * hp), by + 8], fill=(255, 140, 38) if elite else (219, 41, 41))
    d.rectangle([bx - 43, by - 11, bx - 5, by + 19], fill=rim)
    d.rectangle([bx - 40, by - 8, bx - 8, by + 16], fill=(22, 36, 42))
    text(cv, bx - 24, by + 4, str(level), 16, GOLD if elite else WHITE, "c", False)


# ------------------------------------------------------------------ HUD parts
def portrait(cv, cx, cy, level, xp, hurt=False):
    """The portrait; experience runs around it in ticks instead of taking a third bar."""
    put(cv, big(skin("round_well"), U), cx, cy)
    face = big(art("Hero/knight_idle0").crop((43, 25, 65, 47)), 5)
    disc = Image.new("L", face.size)
    ImageDraw.Draw(disc).ellipse([2, 2, face.width - 3, face.height - 3], fill=255)
    if hurt:
        face = tint(face, (255, 175, 170))
    face.putalpha(ImageChops.multiply(face.getchannel("A"), disc))
    put(cv, face, cx, cy)
    ring = skin("round_frame")
    put(cv, big(tint(ring, (255, 110, 100)) if hurt else ring, U), cx, cy)
    ticks = Image.new("RGBA", (62, 62))
    d = ImageDraw.Draw(ticks)
    n = 36
    for i in range(n):
        a = math.radians(-90 + i * 360 / n)
        x, y = round(30.5 + 27 * math.cos(a)), round(30.5 + 27 * math.sin(a))
        d.rectangle([x - 1, y - 1, x + 2, y + 2], fill=INK + (255,))
        d.rectangle([x, y, x + 1, y + 1], fill=((168, 244, 240) if i < n * xp else (34, 58, 66)) + (255,))
    put(cv, big(ticks, U), cx, cy)
    put(cv, fit(skin("round_button"), 60), cx + 62, cy + 62)
    text(cv, cx + 63, cy + 62, str(level), 32, TEAL, "c")


def vitals(cv, hp, hpmax, chip=0.0, xp=.62, hurt=False, statuses=()):
    portrait(cv, 108, 108, 18, xp, hurt)
    bar(cv, 214, 44, 424, 48, hp / hpmax, (255, 70, 60) if hurt else HP, chip)
    text(cv, 426, 67, f"{hp:,} / {hpmax:,}", 32, WHITE, "c")
    bar(cv, 214, 98, 340, 32, .74, MANA)
    text(cv, 384, 113, "80 / 108", 16, WHITE, "c")
    for i, (icon, left, good) in enumerate(statuses):
        put(cv, big(tint(skin("round_slot"), (115, 255, 128) if good else (255, 90, 77)), 2), 246 + i * 68, 168)
        put(cv, big(skin(icon), 2), 246 + i * 68, 168)
        text(cv, 246 + i * 68, 206, left, 16, WHITE, "c")


def purse(cv, x, y):
    for icon, val, c, w in (("i_gold", "27,790", GOLD, 180), ("i_crystal", "1,836", (209, 168, 255), 160)):
        x -= w
        box(cv, "pill_9s7", x, y, w - 10, 48)
        put(cv, big(skin(icon), 2), x + 30, y + 23)
        text(cv, x + w - 28, y + 22, val, 32, c, "r")


def menu(cv, news=()):
    for i, (icon, k) in enumerate((("icon_bag", "I"), (None, "U"), ("icon_book", "K"), ("icon_map", "M"), ("i_gear", "Esc"))):
        x, y = 1534 + i * 84, 50
        put(cv, fit(skin("round_button"), 72), x, y)
        ic = skin(icon) if icon else ability("ult")
        put(cv, big(ic, 2) if ic.width <= 18 else ic, x, y - 1)
        put(cv, key(k, 2), x, y + 40)
        if k in news:   # something new waits behind this button
            g = Image.new("RGBA", (9, 9))
            ImageDraw.Draw(g).polygon([(4, 0), (8, 4), (4, 8), (0, 4)], fill=(255, 219, 77, 255), outline=(60, 38, 8, 255))
            put(cv, big(g, 3), x + 27, y - 24)


def skills(cv, pips, cds, ready=True):
    """The skill bar with the sword chain's blows as three pips and a ready mark over the ultimate."""
    box(cv, "pill_9s7", 657, 940, 606, 112, 7)
    ring = (163, 204, 214)
    for i, (a, k) in enumerate((("combo", "LMB"), ("wide", "RMB"), ("dash", "Shift"), ("cry", "Q"), ("ult", "R"))):
        x, y = 732 + i * 114, 996
        put(cv, big(skin("round_well"), 2), x, y)
        ic = big(ability(a), 2)
        put(cv, ImageEnhance.Brightness(ic).enhance(.35) if a in cds else ic, x, y)
        lit = a == "ult" and ready
        put(cv, big(tint(skin("round_ring"), WHITE if lit else ring), 2), x, y)
        if a in cds:   # the time left runs around the rim, the number stays readable
            frac, left = cds[a]
            d = ImageDraw.Draw(cv)
            for t in range(28):
                if t / 28 < frac:
                    an = math.radians(-90 + t * 360 / 28)
                    px, py = x + 43 * math.cos(an), y + 43 * math.sin(an)
                    d.rectangle([px - 3, py - 3, px + 2, py + 2], fill=(79, 196, 200))
            text(cv, x, y, left, 48, WHITE, "c")
        put(cv, key(k), x, y + 52)
        if a == "combo":
            for p in range(3):
                g = big(skin("tree_diamond"), 3 if p == 2 else 2)
                put(cv, tint(g, (255, 235, 150) if p < pips else (84, 110, 120)), x - 28 + p * 28, y - 64)
        if lit:
            for ox, oy, s in ((-26, -58, 3), (0, -66, 5), (26, -58, 3)):
                put(cv, big(skin("gem"), s), x + ox, y + oy)
    # the roll and the potions stay as they are now
    box(cv, "pill_9s7", 545, 956, 96, 80, 5)
    put(cv, fit(skin("round_well"), 66), 593, 996)
    put(cv, fit(ability("roll"), 48), 593, 996)
    put(cv, fit(tint(skin("round_ring"), ring), 66), 593, 996)
    put(cv, key("Ctrl", 2), 593, 1036)
    box(cv, "pill_9s7", 1279, 956, 166, 80, 5)
    for i, (p, n) in enumerate((("p_heal", "10"), ("p_mana", "4"))):
        x = 1325 + i * 74
        put(cv, fit(skin("round_well"), 62), x, 996)
        put(cv, big(skin(p), 2), x, 994)
        text(cv, x + 20, 1012, n, 16, WHITE, "c")
        put(cv, key(str(i + 1), 2), x, 1038)


def slot(cv, cx, cy, icon, rarity=None, s=4, count=None):
    """An item cell of 20 x 20 art pixels: rim and floor in the quality's colour."""
    c = RAR.get(rarity, (90, 118, 128))
    im = Image.new("RGBA", (22, 22), INK + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle([1, 1, 20, 20], fill=c)
    d.rectangle([2, 2, 19, 19], fill=tuple(int(v * .2 + 8) for v in c))
    d.rectangle([2, 12, 19, 19], fill=tuple(int(v * .32 + 8) for v in c))
    put(cv, big(im, s), cx, cy)
    ic = trimmed(icon)
    put(cv, big(ic, max(1, min(s, int(18 * s / max(ic.size))))), cx, cy)
    if count:
        text(cv, cx + 9 * s, cy + 8 * s - 2, count, 16, WHITE, "r")


def arrow(cv, cx, cy, up=True, s=3):
    c = (GOOD if up else BAD) + (255,)
    im = Image.new("RGBA", (9, 9))
    d = ImageDraw.Draw(im)
    d.polygon([(4, 0), (8, 4), (0, 4)], fill=c)
    d.rectangle([3, 4, 5, 8], fill=c)
    put(cv, big(im if up else im.transpose(Image.FLIP_TOP_BOTTOM), s), cx, cy)


def ribbon(cv, cx, y, w, s, size=32):
    im = nine("ribbon_9s10", w, 80, 4)
    put(cv, im, cx, y + im.height // 2)
    text(cv, cx, y + im.height // 2 - (4 if size == 32 else 0), s, size, TEAL, "c")


def divider(cv, cx, y, w):
    ImageDraw.Draw(cv).rectangle([cx - w // 2, y - 1, cx + w // 2, y + 1], fill=(34, 112, 124))
    put(cv, big(skin("divider"), U), cx, y)


def button(cv, cx, cy, w, s, k=None, kind="button_9s5", h=66):
    box(cv, kind, cx - w // 2, cy - h // 2, w, h)
    kw = key(k).width + 14 if k else 0
    text(cv, cx + kw / 2, cy - 2, s, 32, TEAL, "c")
    if k:
        put(cv, key(k), cx - width(s) / 2 - 7, cy)


# ------------------------------------------------------------------ 1: the fight HUD
def fight_hud():
    cv = scene(*HOLLOWS)
    mob(cv, 1560, "Mobs/drowned_mourner", 17)
    mob(cv, 1330, "Mobs/mother_brood", 18, .8, elite=True)
    mob(cv, 1080, "Mobs/weeping_sentinel", 17, .35, .62)
    hero(cv, 860, "angry_atkA2")
    text(cv, 1130, 620, "1,284", 48, (255, 236, 160), "c")
    vitals(cv, 6120, 7480, .9, statuses=(("s_warcry", "6", True), ("s_slow", "1.4", False)))

    # the road: how far, what is ahead, where the gate is
    text(cv, 960, 32, "Weeping Hollows IV", 32, TEAL, "c")
    x, y, w = 710, 86, 500
    bar(cv, x, y - 16, w, 32, .46, XP)
    for at, icon, done in ((.16, "i_skull", True), (.32, "i_chest", True), (.72, "i_skull", False), (1.0, "icon_door", False)):
        ring = big(skin("round_slot"), 2)
        put(cv, tint(ring, (110, 150, 158)) if done else ring, x + w * at, y)
        ic = skin(icon)
        ic = big(ic, 2) if ic.width <= 18 else ic
        put(cv, ImageEnhance.Brightness(ic).enhance(.45) if done else ic, x + w * at, y)
    put(cv, big(art("WorldMap/Icons/hero_marker"), 3), x + w * .46, y - 6)

    menu(cv, news=("I", "K"))
    purse(cv, 1916, 118)
    # the pinned quest counts by itself
    box(cv, "inset_9s4", 1576, 184, 330, 96)
    text(cv, 1594, 212, "Rattling Chains", 32, TEAL)
    text(cv, 1594, 250, "Elites", 16, MUTED)
    for i in range(6):
        put(cv, tint(big(skin("tree_diamond"), 3), WHITE if i < 4 else (60, 84, 94)), 1666 + i * 32, 250)
    text(cv, 1890, 250, "4/6", 16, WHITE, "r")

    # what was just picked up, older rows fade
    rows = (("Items/helmet_7_0", "Rare", "Murk Crown Helm", "+6.2% power"),
            ("Craft/mat_1-2", None, "Weeping Silk  x3", None), ("UI/i_gold", None, "+84", None))
    for i, (icon, rar, name, up) in enumerate(rows):
        yy = 824 + i * 76
        layer = Image.new("RGBA", cv.size)
        box(layer, "pill_9s7", 14, yy - 32, 400 if up else 350 if i == 1 else 190, 64, 4)
        slot(layer, 54, yy, icon, rar, 2)
        text(layer, 88, yy - (12 if up else 0), name, 32, RAR.get(rar, GOLD if i == 2 else WHITE))
        if up:
            arrow(layer, 98, yy + 17, True, 2)
            text(layer, 114, yy + 17, up + " over worn", 16, GOOD)
        layer.putalpha(layer.getchannel("A").point(lambda a, k=(1, .85, .6)[i]: int(a * k)))
        cv.alpha_composite(layer)
    skills(cv, 2, {"dash": (.6, "3")})
    return cv


# ------------------------------------------------------------------ 2: the boss fight
def boss_fight():
    cv = scene("3-3_ThroneRoom", ["0_sky", "1_back", "3_ground"], .8)
    king = trimmed("Bosses/KingAurelian/idle_p1")
    cv.alpha_composite(big(king, WORLD), (1080, GROUND - king.height * WORLD))
    hero(cv, 720, "angry_idle0")

    # nearly dead: the edges of the screen close in, in dithered steps
    v = Image.new("RGBA", (320, 180))
    for yy in range(180):
        for xx in range(320):
            t = 1 - min(xx, yy * 1.4, 319 - xx, (179 - yy) * 1.4) / 30
            step = t * 3 + (((xx % 2) * 2 + (yy % 2) * 3) % 4) / 4 - .5
            if step > 0:
                v.putpixel((xx, yy), (124, 10, 22, (0, 45, 80, 120)[min(3, int(step) + (step > .5))]))
    cv.alpha_composite(big(v, 6))
    vitals(cv, 1120, 7480, .34, hurt=True, statuses=(("s_burn", "2.1", False),))

    # the boss: face, name, the phase mark on the bar
    x, y, w = 800, 96, 1080
    bar(cv, x, y - 24, w, 48, .63, BOSS, .70)
    put(cv, big(skin("gem"), 5), x + w * .5, y)
    text(cv, x + w * .5, y + 46, "the mantle falls", 32, TEAL, "c")
    put(cv, big(skin("tree_hex"), 4), x - 14, y - 2)
    cell = Image.new("RGBA", (34, 34), (22, 36, 42, 255))
    cell.alpha_composite(king.crop((5, 0, 39, 34)), (0, 2))
    inner = skin("tree_hex_fill").getchannel("A").resize((26, 26), Image.NEAREST)
    m = Image.new("L", (34, 34))
    m.paste(inner, (4, 4))
    cell.putalpha(m)
    put(cv, big(cell, 4), x - 14, y - 2)
    text(cv, x + 68, y - 52, "KING AURELIAN", 48, (242, 217, 255))
    text(cv, x + w - 14, y - 48, "Lv 150", 32, MUTED, "r")
    text(cv, x + w * .25 + 20, y - 1, "1.58M / 2.51M", 32, WHITE, "c")
    skills(cv, 0, {"ult": (.35, "24"), "cry": (.8, "9")}, ready=False)
    return cv


# ------------------------------------------------------------------ 3: comparing two items
def item_compare():
    cv = shade(scene(*HOLLOWS), .62)

    def card(x, head, icon, rar, name, kind, main, rows, gems):
        y, w, h = 150, 600, 800
        c = RAR[rar]
        box(cv, "panel_9s8", x, y, w, h)
        d = ImageDraw.Draw(cv)
        for i, t in enumerate((.42, .32, .23, .15, .08)):     # the quality's colour fades down the head in steps
            d.rectangle([x + 12, y + 12 + i * 30, x + w - 13, y + 41 + i * 30],
                        fill=tuple(int(a * t + b * (1 - t)) for a, b in zip(c, (22, 36, 42))))
        d.rectangle([x + 12, y + 12, x + w - 13, y + 17], fill=c)
        slot(cv, x + 92, y + 96, icon, rar, 6)
        text(cv, x + 176, y + 42, head, 16, WHITE)
        lines = wrap(name, w - 200, 32)
        for i, line in enumerate(lines):
            text(cv, x + 176, y + 76 + i * 34, line, 32, c)
        text(cv, x + 176, y + 80 + len(lines) * 34, kind, 16, SOFT)
        text(cv, x + 40, y + 214, main[0], 64, WHITE)
        text(cv, x + 56 + width(main[0], 64), y + 222, main[1], 32, MUTED)
        divider(cv, x + w // 2, y + 266, w - 80)
        for i, (ic, label, val, roll) in enumerate(rows):
            yy = y + 322 + i * 84
            put(cv, big(skin(ic), 2), x + 58, yy)
            text(cv, x + 92, yy - 8, label, 32, SOFT)
            text(cv, x + w - 40, yy - 8, val, 32, WHITE, "r")
            for t in range(24):     # how close the roll is to the best one possible
                on = t < round(24 * roll)
                col = (GOLD if roll >= .95 else (79, 196, 200)) if on else (32, 48, 56)
                d.rectangle([x + 92 + t * 19, yy + 20, x + 106 + t * 19, yy + 26], fill=col)
        yy = y + 600
        text(cv, x + 40, yy, "SOCKETS", 16, DIM)
        for i, g in enumerate(gems):
            put(cv, big(skin("round_slot"), 3), x + 84 + i * 100, yy + 66)
            if g:
                put(cv, big(art("Gems/" + g), 3), x + 84 + i * 100, yy + 66)

    card(60, "WORN", "Items/weapon_3_0", "Epic", "Warden's Executioner +4", "Epic Greatsword  |  item level 17", ("412", "damage"),
         (("i_crit", "Critical damage", "+14%", .55), ("i_health", "Health per kill", "+38", .8),
          ("i_speed", "Attack speed", "+3%", .3)), ("ruby_2", None))
    card(1260, "IN THE BAG", "Items/weapon_7_0", "Unique", "Weeping Steel", "Unique Greatsword  |  item level 18", ("486", "damage"),
         (("i_speed", "Attack speed", "+9%", .7), ("i_regen", "Mana regeneration", "+6", 1.0),
          ("i_damage", "Damage to elites", "+11%", .6)), (None, None, None))

    # the verdict stands between them
    x, w = 690, 540
    box(cv, "panel_9s8", x, 230, w, 640)
    ribbon(cv, 960, 194, 420, "IF YOU WEAR IT")
    for i, (n, v, up) in enumerate((("Power", "+12.4%", True), ("Toughness", "-3.1%", False))):
        cx = x + 140 + i * 260
        text(cv, cx, 310, n, 32, MUTED, "c")
        text(cv, cx, 356, v, 48, GOOD if up else BAD, "c")
        arrow(cv, cx, 412, up, 4)
    divider(cv, 960, 458, w - 80)
    for i, (n, v, up) in enumerate((("Damage", "+74", True), ("Attack speed", "+6%", True), ("Mana regeneration", "+6", True),
                                    ("Critical damage", "-14%", False), ("Health per kill", "-38", False))):
        text(cv, x + 40, 500 + i * 46, n, 32, SOFT)
        text(cv, x + w - 40, 500 + i * 46, v, 32, GOOD if up else BAD, "r")
    text(cv, 960, 736, "a ruby is still set in the worn blade", 16, (255, 210, 130), "c")
    button(cv, 960, 796, 300, "Wear", "E", "button_hover_9s5", 78)
    text(cv, 960, 1012, "\"Wet with someone else's tears.\"", 32, RAR["Unique"], "c")
    ribbon(cv, 960, 36, 520, "COMPARE")
    return cv


# ------------------------------------------------------------------ 4: the map
def map_card():
    cv = big(art("WorldMap/Big/map").crop((80, 540, 1040, 1080)), 2)
    d = ImageDraw.Draw(cv)
    ribbon(cv, 600, 26, 560, "I. THE UPPER ABYSS")
    # x, y, how many difficulties are cleared; -1 is locked
    road = [(330, 984, 3), (500, 940, 2), (700, 966, 2), (880, 930, 1), (1030, 820, 1), (880, 742, 1), (700, 770, 1),
            (520, 730, 1), (340, 760, 0), (170, 716, -1), (250, 580, -1), (470, 550, -1), (700, 580, -1), (930, 540, -1)]
    for (x0, y0, _), (x1, y1, s) in zip(road, road[1:]):
        n = int(math.hypot(x1 - x0, y1 - y0) / 16)
        for i in range(1, n):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            d.rectangle([x - 4, y - 4, x + 3, y + 3], fill=INK)
            d.rectangle([x - 2, y - 2, x + 1, y + 1], fill=(168, 244, 240) if s >= 0 else (84, 104, 112))
    for i, (x, y, s) in enumerate(road):
        name = "node_boss" if i in (3, 9) else "node_stage_" + ("cleared" if s > 0 else "open" if s == 0 else "locked")
        put(cv, big(art("WorldMap/Icons/" + name), 5 if s == 0 else 4), x, y)
        for p in range(3 if s >= 0 else 0):     # a mark each for Normal, Hard, Hell
            put(cv, tint(big(skin("tree_diamond"), 2), ((168, 244, 240), (255, 170, 80), (255, 90, 90))[p] if p < s else (64, 82, 90)),
                x - 22 + p * 22, y + (64 if x == 520 else 42))
    put(cv, big(skin("round_frame"), 2), 520, 730)
    put(cv, big(art("WorldMap/Icons/hero_marker"), 4), 520, 664)

    # the card of the picked location
    x, y, w = 1200, 24, 690
    box(cv, "panel_9s8", x, y, w, 1032)
    view = scene(*HOLLOWS)
    mob(view, 720, "Mobs/drowned_mourner", flip=True)
    mob(view, 960, "Mobs/weeping_sentinel")
    mob(view, 1230, "Mobs/mother_brood")
    cv.alpha_composite(view.crop((600, 640, 600 + 636, 640 + 282)), (x + 27, y + 27))
    d.rectangle([x + 24, y + 24, x + 24 + 641, y + 24 + 287], outline=(79, 196, 200), width=3)
    ribbon(cv, x + w // 2, y + 274, 520, "Weeping Hollows IV")
    for i, line in enumerate(wrap("Caverns that cry in borrowed voices. The Sentinels keep their silent watch.", 620, 32)):
        text(cv, x + w // 2, y + 380 + i * 34, line, 32, MUTED, "c")
    text(cv, x + 40, y + 464, "WHO LIVES HERE", 16, TEAL)
    text(cv, x + w - 40, y + 464, "monster level 17", 16, WHITE, "r")
    for i, n in enumerate(("weeping_sentinel", "tear_leech", "murmur_moth", "drowned_mourner", "mother_brood")):
        box(cv, "inset_9s4", x + 38 + i * 126, y + 482, 108, 108)
        put(cv, big(trimmed("Mobs/" + n), 2), x + 92 + i * 126, y + 536)
    text(cv, x + 40, y + 622, "WHAT THEY KEEP", 16, TEAL)
    for i, (ic, r) in enumerate((("Items/helmet_0_0", "Epic"), ("Items/amulet_5_0", "Epic"), ("Items/weapon_7_0", "Unique"),
                                 ("Craft/mat_1-2", None), ("Craft/relic_1-2", "Unique"))):
        slot(cv, x + 92 + i * 126, y + 686, ic, r, 4)
    for i, (n, sub, col, on) in enumerate((("Normal", "cleared", (168, 244, 240), False), ("Hard", "richer loot", (255, 170, 80), True),
                                           ("Hell", "4 / 10", (255, 90, 90), False))):
        cx = x + 126 + i * 219
        box(cv, "button_hover_9s5" if on else "button_down_9s5", cx - 102, y + 750, 204, 132)
        for p in range(i + 1):
            put(cv, big(tint(skin("i_skull"), col), 2), cx - 18 * i + p * 36, y + 786)
        text(cv, cx, y + 824, n, 32, col if on else MUTED, "c")
        if i == 2:
            put(cv, art("Craft/abyss_key").resize((32, 32), Image.NEAREST), cx - 38, y + 856)
        text(cv, cx + (6 if i == 2 else 0), y + 856, sub, 16, BAD if i == 2 else WHITE if on else DIM, "c")
    button(cv, x + w // 2, y + 954, 400, "Enter", "E", "button_hover_9s5", 84)
    return cv


# ------------------------------------------------------------------ 5: death
def death(look="Mobs/weeping_sentinel", name="Weeping Sentinel", level="17", blow="Tear of Light", tip="roll", keycap="CTRL",
          part=.46, best=.31, boss=False):
    """Pictures for words: who, with what, how to get away from it, how far, and the two ways on."""
    cv = shade(ImageEnhance.Color(scene(*HOLLOWS)).enhance(.35), .45)
    if not boss:
        hero(cv, 360, "death5")
        mob(cv, 560, look)
    purse(cv, 1880, 110)
    w, h = 660, 640
    x, y = (W - w) // 2, 200
    c = x + w // 2
    box(cv, "panel_9s8", x, y, w, h)
    ribbon(cv, c, y - 44, 560, name, 48)
    # who: the picture, his level in its corner
    box(cv, "inset_9s4", x + 42, y + 72, 270, 250)
    im = trimmed(look)
    put(cv, big(im, max(1, min(6, 234 // im.width, 214 // im.height))), x + 177, y + 197)
    box(cv, "pill_9s7", x + 54, y + 278, 66, 34, 2)
    text(cv, x + 87, y + 294, level, 32, SOFT, "c")
    # with what, and the way out of it
    text(cv, x + 474, y + 100, blow, 32, (255, 150, 140), "c")
    box(cv, "inset_9s4", x + 342, y + 130, 264, 192)
    put(cv, big(dodge(tip), 5), x + 474, y + 206)
    if keycap:
        put(cv, key(keycap), x + 474, y + 296)
    # how far: the bar, the best try's mark, what waits at the end
    bar(cv, x + 60, y + 370, w - 160, 32, part, BOSS if boss else XP)
    bx = x + 60 + int((w - 160) * best)
    ImageDraw.Draw(cv).rectangle([bx - 3, y + 366, bx + 3, y + 405], fill=WHITE, outline=INK)
    if not boss:
        put(cv, big(art("WorldMap/Icons/hero_marker"), 3), x + 60 + (w - 160) * part, y + 380)
    put(cv, big(skin("i_skull" if boss else "icon_door"), 3), x + w - 62, y + 386)
    # up again here, or the town
    button(cv, c, y + 478, 420, "Revive   7", None, "button_hover_9s5", 84)
    put(cv, big(skin("i_crystal"), 3), c + width("Revive   7") // 2 + 34, y + 476)
    button(cv, c, y + 570, 420, "    Lastlight", None, h=66)
    put(cv, big(skin("icon_town"), 2), c - width("    Lastlight") // 2 + 6, y + 568)
    return cv


def death_boss():
    return death("Mobs/grave_gnawer", "The Grave Gnawer", "10", "Grave Quake", "jump", "SPACE", .12, .34, True)


# ------------------------------------------------------------------ 7: a town service with the words taken out
def service():
    """The Enchanter: what was said in words (docs: Docs/Screens/npc_Enchanter.png) told by icons and places."""
    cv = shade(scene(*HOLLOWS), .3)
    x, y, w, h = 60, 150, 600, 800
    ribbon(cv, W // 2, 24, 560, "THE ENCHANTER", 48)
    purse(cv, 420, 70)
    for px, pw in ((x, w), (x + 630, 520), (x + 1180, 620)):
        box(cv, "panel_9s8", px, y, pw, h)
    # the item on the table
    slot(cv, x + 100, y + 110, "Items/amulet_5_0", "Legendary", 6)
    text(cv, x + 180, y + 74, "Grasping Bone Talisman", 32, RAR["Legendary"])
    text(cv, x + 180, y + 108, "of the Hunt", 32, RAR["Legendary"])
    text(cv, x + 152, y + 158, "11", 16, WHITE, "r")
    d = ImageDraw.Draw(cv)
    for k in range(2):   # its sockets
        d.rectangle([x + 182 + k * 44, y + 134, x + 214 + k * 44, y + 166], fill=INK, outline=TEAL, width=3)
    divider(cv, x + w // 2, y + 200, w - 90)
    put(cv, big(skin("i_health"), 3), x + 70, y + 246)
    text(cv, x + 106, y + 246, "Health", 32, WHITE)
    text(cv, x + w - 100, y + 246, "+333", 32, WHITE, "r")
    put(cv, big(skin("i_lock"), 2), x + w - 62, y + 244)   # the first stat stays
    for i, (ic, n, v) in enumerate((("i_mana", "Mana regen", "+0.4"), ("i_move", "Pickup radius", "+13%"),
                                    ("i_skull", "Elite damage", "+8%"), ("i_regen", "Health regen", "+22"))):
        yy = y + 306 + i * 56
        put(cv, big(skin(ic), 3), x + 70, yy)
        text(cv, x + 106, yy, n, 32, (150, 200, 255))
        text(cv, x + w - 100, yy, v, 32, (150, 200, 255), "r")
        put(cv, ability_roll(), x + w - 62, yy)        # these are re-rolled
    button(cv, x + w // 2, y + 640, 420, "Enchant", None, "button_hover_9s5", 84)
    for dx, ic, n, col in ((-90, "i_gold", "130", GOLD), (60, "i_crystal", "4", (209, 168, 255))):
        put(cv, big(skin(ic), 2), x + w // 2 + dx, y + 716)
        text(cv, x + w // 2 + dx + 24, y + 716, n, 32, col)
    # worn: no title, the figure says it
    put(cv, big(trimmed("Hero/knight_idle0"), 6), x + 890, y + 390)
    worn = (("helmet_5_0", "Epic"), ("armor_3_0", "Common"), ("gloves_3_0", "Rare"), ("boots_5_0", "Epic"))
    for i, (ic, r) in enumerate(worn):
        slot(cv, x + 720, y + 160 + i * 130, f"Items/{ic}", r, 4)
    for i, (ic, r) in enumerate((("amulet_3_0", "Rare"), ("ring_5_0", "Rare"), ("weapon_3_0", "Epic"))):
        slot(cv, x + 1060, y + 160 + i * 195, f"Items/{ic}", r, 4)
    # the bag: cells, and how full it is by the icon
    names = ["amulet_3_0", "gloves_3_0", "helmet_5_0", "ring_5_0", "weapon_3_0", "boots_5_0", "amulet_5_0"]
    for i in range(42):
        cx, cy = x + 1236 + i % 6 * 102, y + 90 + i // 6 * 92
        if i < 17:
            slot(cv, cx, cy, "Items/" + names[i * 5 % 7], ("Common", "Rare", "Common", "Epic", "Rare")[i % 5], 4)
        else:
            box(cv, "slot_9s4", cx - 42, cy - 42, 84, 84)
    put(cv, big(skin("icon_bag"), 2), x + 1440, y + h - 52)
    text(cv, x + 1470, y + h - 52, "17 / 48", 32, MUTED)
    return cv


def ability_roll():
    """Two little arrows going round: this line is rolled again."""
    im = Image.new("RGBA", (11, 11))
    d = ImageDraw.Draw(im)
    d.arc([1, 1, 9, 9], 200, 340, fill=TEAL)
    d.arc([1, 1, 9, 9], 20, 160, fill=TEAL)
    d.polygon([(7, 4), (10, 4), (10, 1)], fill=TEAL)
    d.polygon([(0, 9), (0, 6), (3, 6)], fill=TEAL)
    return big(im, 3)


# ------------------------------------------------------------------ 6: the location is cleared
def cleared():
    cv = shade(scene(*HOLLOWS), .4)
    hero(cv, 280, "idle0")
    x, y, w = 520, 130, 1100
    box(cv, "panel_9s8", x, y, w, 800)
    ribbon(cv, x + w // 2, y - 40, 700, "WEEPING HOLLOWS IV", 48)
    text(cv, x + w // 2, y + 68, "The voices fall silent.", 32, MUTED, "c")
    for i, (ic, v, n, best) in enumerate((("i_cooldown", "4:12", "time", True), ("i_skull", "63", "slain", False),
                                          ("i_crit", "3,906", "hardest blow", False))):
        bx = x + 45 + i * 343
        box(cv, "inset_9s4", bx, y + 104, 324, 132)
        put(cv, big(skin(ic), 3), bx + 56, y + 170)
        text(cv, bx + 106, y + 150, v, 48, WHITE)
        text(cv, bx + 106, y + 196, n, 32, MUTED)
        if best:
            text(cv, bx + 308, y + 126, "new best", 16, GOLD, "r")
    # experience: what was there (dark) and what this run added (bright)
    text(cv, x + 48, y + 272, "Level 18", 32, TEAL)
    text(cv, x + w - 48, y + 272, "+1,240 experience", 32, WHITE, "r")
    bar(cv, x + 45, y + 296, w - 90, 32, .62, (40, 112, 122), .86, (168, 244, 240))
    text(cv, x + 48, y + 362, "FOUND HERE", 16, TEAL)
    for i, (ic, r) in enumerate((("Items/weapon_7_0", "Unique"), ("Items/helmet_7_0", "Rare"), ("Items/amulet_5_0", "Epic"),
                                 ("Items/boots_5_0", "Rare"), ("Items/gloves_3_0", "Common"), ("Craft/mat_1-2", None),
                                 ("Gems/sapphire_2", "Rare"))):
        cx = x + 110 + i * 147
        slot(cv, cx, y + 436, ic, r, 5, "x7" if ic.startswith("Craft") else None)
        if i < 2:
            arrow(cv, cx + 46, y + 390, True, 3)
    put(cv, big(skin("i_gold"), 2), x + w // 2 - 150, y + 526)
    text(cv, x + w // 2 - 126, y + 526, "+1,284", 32, GOLD)
    put(cv, big(skin("i_crystal"), 2), x + w // 2 + 60, y + 526)
    text(cv, x + w // 2 + 84, y + 526, "+4", 32, (209, 168, 255))
    # the zone's ten locations
    divider(cv, x + w // 2, y + 564, w - 100)
    d = ImageDraw.Draw(cv)
    for i, n in enumerate("I II III IV V VI VII VIII IX B".split()):
        cx = x + 100 + i * 100
        if i < 9:
            d.rectangle([cx + 24, y + 609, cx + 76, y + 612], fill=(79, 196, 200) if i < 4 else (44, 62, 70))
        ic = "node_boss" if n == "B" else "node_stage_" + ("cleared" if i < 4 else "open" if i == 4 else "locked")
        put(cv, big(art("WorldMap/Icons/" + ic), 4 if i == 4 else 3), cx, y + 610)
        text(cv, cx, y + 652, "Lair" if n == "B" else n, 32, TEAL if i == 4 else MUTED if i < 4 else DIM, "c")
    button(cv, x + w // 2 - 190, y + 730, 440, "Onward to V", "E", "button_hover_9s5", 84)
    button(cv, x + w // 2 + 230, y + 730, 340, "World map", "M", h=84)
    return cv


SCREENS = [("1_fight_hud", fight_hud), ("2_boss_fight", boss_fight), ("3_item_compare", item_compare),
           ("4_map_card", map_card), ("5_death", death), ("6_cleared", cleared),
           ("7_town_service", service), ("8_death_boss", death_boss)]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, make in SCREENS:
        if not sys.argv[1:] or name[0] in sys.argv[1:]:
            make().convert("RGB").save(os.path.join(OUT, name + ".png"))
            print(name)
