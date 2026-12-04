"""Boss arena OPTIONS: rough 320x180 mockups, 2-3 per boss, for the user to pick from before any arena is built.

Each panel = the zone's own 0_sky + a sketch of the arena's back wall + the arena floor, with the hero and the boss
standing on it for scale. Sheets go to Art/Previews/arena_options_<zone>.png at x3 with one caption per variant.
Sketches only: shapes and story, not final art.
"""
import math
import os
import random

import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import lighting                                   # noqa: E402  the zones' own shading (pixel-backdrops skill)
from halls_rooms import crisp                      # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ART = os.path.join(ROOT, "Assets", "Resources", "Art")
BG = os.path.join(ART, "Backgrounds")
OUT = os.path.join(ROOT, "Art", "Previews")
W, H, G = 320, 180, 150          # layer size, top of the floor
S = 3


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def dk(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def A(c, a=255):
    return tuple(c[:3]) + (a,)


class Panel:
    def __init__(self, sky_zone, floor_zone=None):
        self.sky = Image.open(os.path.join(BG, sky_zone, "0_sky.png")).convert("RGBA").resize((W, H))
        # Solid shapes go on `back` (shaded and crisped like the zones' layers), see-through light on `fx`,
        # finished sprites (thrones, statues) on `props`; render() joins them and darkens them as the game does.
        self.back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.fx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.props = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.back)
        self.dfx = ImageDraw.Draw(self.fx)
        self.floor_zone = floor_zone or sky_zone
        self.boss = None
        self.rng = random.Random(7)

    def _d(self, a):
        return self.d if a >= 255 else self.dfx

    # --- basic shapes -------------------------------------------------
    def rect(self, x0, y0, x1, y1, c, a=255):
        x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
        self._d(a).rectangle([x0, y0, max(x0, x1 - 1), max(y0, y1 - 1)], fill=A(c, a))

    def poly(self, pts, c, a=255):
        self._d(a).polygon(pts, fill=A(c, a))

    def ell(self, x, y, rx, ry, c, a=255):
        self._d(a).ellipse([x - rx, y - ry, x + rx, y + ry], fill=A(c, a))

    def glow(self, x, y, r, c, a=60, rings=4, ry=None):
        ry = ry or r
        for i in range(rings, 0, -1):
            k = i / rings
            self.ell(x, y, int(r * k), int(ry * k), c, int(a / rings * 1.6))

    def shaft(self, x0, x1, xb0, xb1, c, a=40):
        """A wedge of light from the top (x0..x1) to the floor (xb0..xb1), in 3 bands."""
        for i, k in enumerate((1.0, 0.7, 0.4)):
            cx, cb = (x0 + x1) / 2, (xb0 + xb1) / 2
            hw, hb = (x1 - x0) / 2 * k, (xb1 - xb0) / 2 * k
            self.poly([(cx - hw, 0), (cx + hw, 0), (cb + hb, G), (cb - hb, G)], c, a)

    def wall(self, c, top=0, bottom=G, bricks=None, seed=1):
        self.rect(0, top, W, bottom, c)
        if bricks:
            r = random.Random(seed)
            for y in range(top + 3, bottom, bricks[1]):
                off = r.randrange(bricks[0])
                for x in range(-off, W, bricks[0]):
                    self.rect(x, y, x + bricks[0] - 2, y + 1, dk(c, 0.82))
                    self.rect(x, y - bricks[1] + 2, x + 1, y, dk(c, 0.88))

    def column(self, x, w, top, c, cap=None, bottom=G):
        self.rect(x, top, x + w, bottom, c)
        self.rect(x, top, x + 2, bottom, mix(c, (255, 255, 255), 0.18))
        self.rect(x + w - 3, top, x + w, bottom, dk(c, 0.7))
        if cap:
            self.rect(x - 3, top - 4, x + w + 3, top + 1, cap)
            self.rect(x - 3, bottom - 4, x + w + 3, bottom, cap)

    def banner(self, x, y, w, h, c, mark=None):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x + w // 2, y + h - 6), (x, y + h)], c)
        self.rect(x, y, x + 2, y + h - 2, mix(c, (255, 255, 255), 0.2))
        self.rect(x - 2, y - 2, x + w + 2, y, (90, 70, 40))
        if mark:
            self.eye(x + w // 2, y + h // 3, 3, mark)

    def eye(self, x, y, r, iris=(70, 140, 220), white=(230, 225, 210), lid=None):
        self.ell(x, y, r * 2, r, white)
        self.ell(x, y, r, r, iris)
        self.ell(x, y, max(1, r // 2), max(1, r // 2), (15, 10, 15))
        if lid:
            self.d.arc([x - r * 2, y - r, x + r * 2, y + r], 180, 360, fill=A(lid), width=1)

    def chain(self, x, y0, y1, c=(70, 66, 70)):
        for y in range(y0, y1, 4):
            self.rect(x, y, x + 2, y + 3, c)
            self.rect(x - 1, y + 2, x + 3, y + 3, dk(c, 0.8))

    def bars(self, x0, y0, x1, y1, c, gap=6):
        for x in range(x0, x1, gap):
            self.rect(x, y0, x + 2, y1, c)
            self.rect(x, y0, x + 1, y1, mix(c, (255, 255, 255), 0.15))
        for y in (y0 + (y1 - y0) // 3, y0 + 2 * (y1 - y0) // 3):
            self.rect(x0 - 1, y, x1, y + 2, dk(c, 0.85))

    def arch(self, x, w, top, c, bottom=G):
        self.rect(x, top + w // 2, x + w, bottom, c)
        self.d.pieslice([x, top, x + w, top + w], 180, 360, fill=A(c))

    def crystal(self, x, y, h, c):
        self.poly([(x - h // 4, y), (x, y - h), (x + h // 4, y)], c)
        self.poly([(x, y - h), (x + h // 4, y), (x + 1, y)], mix(c, (255, 255, 255), 0.35))
        self.glow(x, y - h // 2, h, c, 30)

    def rock_side(self, left, c, w=60, seed=3):
        r = random.Random(seed)
        pts, y = [], 0
        while y < G:
            pts.append((w + r.randrange(-12, 6), y))
            y += r.randrange(10, 22)
        pts.append((w, G))
        pts = pts + [(0, G), (0, 0)]
        if not left:
            pts = [(W - px, py) for px, py in pts]
        self.poly(pts, c)

    def stalactites(self, c, n=14, maxh=28, seed=5):
        r = random.Random(seed)
        for _ in range(n):
            x, h, w = r.randrange(W), r.randrange(8, maxh), r.randrange(4, 10)
            self.poly([(x - w, 0), (x + w, 0), (x, h)], c)

    def tree(self, x, h, c, w=10, seed=1, flames=None, lean=0):
        """Tapering trunk + forked crown of bare branches (never a bare stick)."""
        r = random.Random(seed)
        self.poly([(x - w // 2, G), (x + w // 2, G), (x + 2 + lean, G - h), (x - 1 + lean, G - h)], c)
        def branch(bx, by, ang, ln, th, depth):
            ex, ey = bx + math.cos(ang) * ln, by - math.sin(ang) * ln
            nx, ny = -math.sin(ang) * th / 2, -math.cos(ang) * th / 2
            self.poly([(bx - nx, by - ny), (bx + nx, by + ny), (ex, ey)], c)
            if depth and ln > 5:
                for da in (-0.5, 0.45):
                    branch(ex * 0.7 + bx * 0.3, ey * 0.7 + by * 0.3, ang + da + r.uniform(-0.2, 0.2), ln * 0.62, th * 0.6, depth - 1)
            elif flames:
                self.flame(int(ex), int(ey), 3, flames)
        for i in range(4):
            fy = G - h * (0.55 + i * 0.13)
            branch(x + lean * (1 - (G - fy) / h), fy, math.pi / 2 + (-0.9 if i % 2 else 0.9) * (1 - i * 0.18), h * 0.35, w * 0.45, 2)

    def flame(self, x, y, s, c=(255, 138, 58)):
        self.poly([(x - s, y), (x, y - s * 3), (x + s, y)], c)
        self.poly([(x - s // 2, y), (x, y - s * 2), (x + s // 2, y)], (255, 220, 120))
        self.glow(x, y - s, s * 4, c, 40, 3)

    def rings(self, x, y, n, c, a=60):
        for i in range(1, n + 1):
            r = i * 10
            self.dfx.arc([x - r * 2, y - r, x + r * 2, y + r], 200, 340, fill=A(c, a - i * 8), width=1)

    def smoke(self, x, y, c=(120, 112, 110), a=50):
        """A thin bent drift, never a column."""
        for i in range(16):
            self.ell(x + i * 5, y - i * 2 + int(math.sin(i * 0.6) * 3), 2, 1, c, a - i * 3)

    def bones(self, x, y, n, c=(200, 192, 168), seed=2):
        r = random.Random(seed)
        for _ in range(n):
            bx, by = x + r.randrange(-20, 20), y - r.randrange(0, 5)
            self.rect(bx, by, bx + r.randrange(5, 10), by + 2, c)
            self.ell(bx, by + 1, 2, 2, c)
        self.ell(x + 4, y - 3, 4, 3, c)
        self.rect(x + 2, y - 3, x + 4, y - 1, (30, 20, 30))

    # --- the floor and the figures ------------------------------------
    def floor(self):
        pass                                    # render() lays the floor

    def figures(self, boss):
        self.boss = boss

    def render(self, dark=1.3):
        im = self.sky.copy()
        back = crisp(lighting.shade_flat(self.back, wrap=True))
        im.alpha_composite(back)
        im.alpha_composite(self.props)
        im.alpha_composite(self.fx)
        px = im.load()                              # every backdrop layer is drawn 1.3x darker in game (ArtKit.BackDark)
        for y in range(H):
            for x in range(W):
                r_, g_, b_, a_ = px[x, y]
                px[x, y] = (int(r_ / dark), int(g_ / dark), int(b_ / dark), 255)
        g = Image.open(os.path.join(BG, self.floor_zone, "3_ground.png")).convert("RGBA").resize((W, H))
        im.alpha_composite(g)
        self.im = im
        if self.boss:
            self._figures(self.boss)
        return im.convert("RGB")

    def _figures(self, boss, flip=True):
        hero = Image.open(os.path.join(ART, "Hero", "knight_angry_idle0.png")).convert("RGBA")
        hb = hero.getbbox()
        self.im.alpha_composite(hero, (70 - (hb[0] + hb[2]) // 2, G + 3 - hb[3]))
        b = Image.open(os.path.join(ART, "Mobs", boss + ".png")).convert("RGBA")
        if flip:
            b = b.transpose(Image.FLIP_LEFT_RIGHT)
        bb = b.getbbox()
        self.im.alpha_composite(b, (205 - (bb[0] + bb[2]) // 2, G + 3 - bb[3]))

    def prop(self, name, x, y=None):
        p = Image.open(os.path.join(BG, "Props", name + ".png")).convert("RGBA")
        self.props.alpha_composite(p, (x - p.width // 2, (y if y is not None else G + 2) - p.height))


FONT = None
for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
    if os.path.exists(f):
        FONT = ImageFont.truetype(f, 19)
        break
FONT = FONT or ImageFont.load_default()


def sheet(zone, title, panels):
    cap = 56
    out = Image.new("RGBA", (W * S, 48 + (H * S + cap) * len(panels)), (18, 16, 22, 255))
    d = ImageDraw.Draw(out)
    d.text((12, 10), title, font=FONT, fill=(235, 225, 200))
    for i, (letter, text, p) in enumerate(panels):
        y = 48 + i * (H * S + cap)
        out.paste(p.render().resize((W * S, H * S), Image.NEAREST), (0, y))
        words, lines = f"{letter}. {text}".split(), [""]
        for wd in words:                            # wrap the caption to the panel's width
            if d.textlength((lines[-1] + " " + wd).strip(), font=FONT) > W * S - 24:
                lines.append("")
            lines[-1] = (lines[-1] + " " + wd).strip()
        for k, ln in enumerate(lines[:2]):
            d.text((12, y + H * S + 4 + k * 24), ln, font=FONT, fill=(220, 210, 190))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"arena_options_{zone}.png")
    out.convert("RGB").save(path)
    print(path)


# =====================================================================================
# 1-1 Grave Gnawer: a pale larva that eats whatever the kingdom throws into the pit.
# =====================================================================================
def gnawer():
    PIT, ROCK, VIO, BONE = "1-1_PitOfExiles", (40, 30, 54), (170, 90, 230), (196, 186, 166)
    a = Panel(PIT)
    a.wall(dk(ROCK, 0.8))
    a.rock_side(True, ROCK, 70); a.rock_side(False, ROCK, 60, seed=4)
    a.ell(200, 0, 26, 10, (150, 140, 170))                            # the chute's mouth far above
    a.shaft(176, 224, 150, 260, (200, 190, 230), 22)
    r = random.Random(3)                                              # the refuse heap under it
    a.poly([(120, G), (160, 112), (200, 104), (245, 116), (290, G)], (58, 46, 66))
    for _ in range(40):
        x, y = r.randrange(130, 280), r.randrange(110, G)
        a.rect(x, y, x + r.randrange(3, 9), y + 2, r.choice([BONE, (90, 70, 56), (110, 104, 120)]))
    a.d.ellipse([150, 104, 172, 126], outline=A((100, 76, 52)), width=2)  # a broken cart wheel
    a.bars(222, 100, 244, 122, (80, 76, 88), 5)                       # a crushed cage
    for x in (30, 290): a.crystal(x, G, 24, VIO)
    a.floor(); a.figures("grave_gnawer")

    b = Panel(PIT)
    b.wall(ROCK)
    r = random.Random(9)
    for x, y, rr in ((40, 60, 16), (110, 100, 22), (180, 50, 14), (250, 96, 20), (300, 40, 12), (150, 130, 10)):
        b.ell(x, y, rr + 3, rr + 2, dk(ROCK, 1.35))                   # gnawed rim
        for k in range(10):                                           # tooth marks round the rim
            t = k / 10 * math.tau
            b.rect(int(x + math.cos(t) * (rr + 3)), int(y + math.sin(t) * (rr + 2)), int(x + math.cos(t) * (rr + 3)) + 2, int(y + math.sin(t) * (rr + 2)) + 2, dk(ROCK, 0.6))
        b.ell(x, y, rr, rr - 2, (12, 8, 18))
    b.glow(110, 100, 30, VIO, 70)
    b.ell(110, 102, 6, 4, VIO, 120)
    for i in range(8):                                                # a shed skin along the back
        b.ell(40 + i * 12, G - 6, 7, 6, (186, 176, 190), 200)
        b.rect(40 + i * 12 - 1, G - 12, 40 + i * 12 + 1, G, (140, 130, 150))
    b.floor(); b.figures("grave_gnawer")

    c = Panel(PIT)
    c.wall(dk(ROCK, 0.7)); c.stalactites(dk(ROCK, 1.2))
    for x, y, h in ((40, 46, 30), (110, 30, 26), (250, 54, 30), (300, 24, 22)):
        c.chain(x + 10, 0, y)
        c.bars(x, y, x + 22, y + h, (84, 80, 92), 5)
        c.rect(x - 1, y - 2, x + 23, y + 1, (70, 66, 74)); c.rect(x - 1, y + h, x + 23, y + h + 2, (70, 66, 74))
    c.bars(150, 126, 178, G, (84, 80, 92), 6)                        # cages that fell and burst
    c.poly([(186, G), (196, 128), (214, 132), (220, G)], (60, 56, 66))
    c.bones(160, G - 2, 6); c.bones(280, G - 2, 5, seed=4)
    for x in (16, 236): c.crystal(x, G, 18, VIO)
    c.floor(); c.figures("grave_gnawer")
    sheet("1-1", "1-1 Grave Gnawer: личинка, которая жрёт всё, что королевство бросает в яму", [
        ("A", "Под жёлобом: свет из дыры в своде, куча отбросов, сломанное колесо и клетка", a),
        ("B", "Изъеденная стена: круглые норы со следами зубов, в одной светится, старая шкура вдоль стены", b),
        ("C", "Кладбище клеток: клетки изгнанных на цепях из темноты, упавшие разбиты и обглоданы", c)])


# =====================================================================================
# 1-2 Mother of Murmurs: a weeping woman on a spider's body; her tears are other people's voices.
# =====================================================================================
def murmurs():
    Z, ROCK, TEAL, PALE = "1-2_WeepingHollows", (30, 42, 52), (80, 220, 210), (176, 186, 186)
    silk = (200, 214, 214)
    a = Panel(Z)
    a.wall(dk(ROCK, 0.75)); a.rock_side(True, ROCK, 50); a.rock_side(False, ROCK, 50, seed=8)
    a.glow(160, 70, 70, TEAL, 70, 5)
    for k in range(16):                                               # a web like a rose window
        t = k / 16 * math.tau
        for s in range(6, 70, 3):
            if (s // 3 + k) % 4: a.rect(int(160 + math.cos(t) * s), int(70 + math.sin(t) * s * 0.9), int(160 + math.cos(t) * s) + 1, int(70 + math.sin(t) * s * 0.9) + 1, silk)
    for rr in range(14, 70, 12):
        for k in range(0, 64):
            if k % 5:
                t = k / 64 * math.tau
                a.rect(int(160 + math.cos(t) * rr), int(70 + math.sin(t) * rr * 0.9), int(160 + math.cos(t) * rr) + 1, int(70 + math.sin(t) * rr * 0.9) + 1, A(silk), )
    for x, y in ((118, 96), (196, 104), (140, 118), (210, 80)):        # cocooned exiles stuck to it
        a.ell(x, y, 5, 10, (190, 196, 190))
        a.ell(x, y - 6, 3, 3, (150, 140, 130))
    a.floor(); a.figures("mother_of_murmurs")

    b = Panel(Z)
    b.wall(ROCK, bricks=None)
    for i, x in enumerate(range(22, 320, 46)):                        # weeping faces in the rock
        y = 40 + (i % 2) * 26
        b.ell(x, y, 11, 14, dk(PALE, 0.8)); b.ell(x - 4, y - 2, 2, 3, (14, 16, 20)); b.ell(x + 4, y - 2, 2, 3, (14, 16, 20))
        b.ell(x, y + 7, 3, 4, (14, 16, 20))
        for yy in range(y + 2, 124, 3): b.rect(x - 4, yy, x - 3, yy + 2, TEAL, 150); b.rect(x + 4, yy + 1, x + 5, yy + 3, TEAL, 150)
    b.rect(0, 124, W, 138, (40, 120, 120), 200)                       # the pool of tears
    for x in range(4, W, 14): b.rect(x, 128 + (x // 14) % 3 * 3, x + 6, 129 + (x // 14) % 3 * 3, (150, 240, 230), 160)
    for x in (12, 300): b.crystal(x, 124, 22, TEAL)
    b.floor(); b.figures("mother_of_murmurs")

    c = Panel(Z)
    c.wall(dk(ROCK, 0.7)); c.stalactites(ROCK, 12, 22)
    c.arch(120, 120, 30, dk(ROCK, 0.45))                              # her alcove
    for x in range(126, 240, 12):                                     # silk drapes from the ceiling into the alcove
        for y in range(30, 140, 2):
            if (x + y) % 7: c.rect(x + int(math.sin(y * 0.08 + x) * 3), y, x + 1 + int(math.sin(y * 0.08 + x) * 3), y + 2, silk, 70)
    for x, y in ((140, G - 6), (156, G - 4), (226, G - 6), (240, G - 4), (212, G - 3)):   # egg sacs
        c.ell(x, y, 7, 6, (210, 214, 200)); c.ell(x - 2, y - 2, 2, 2, (250, 250, 240))
    for x in (40, 80, 270): c.ell(x, 80, 9, 12, dk(PALE, 0.75)); c.ell(x, 84, 4, 5, (14, 16, 20))
    for x in (20, 300): c.crystal(x, G, 26, TEAL)
    c.floor(); c.figures("mother_of_murmurs")
    sheet("1-2", "1-2 Mother of Murmurs: плачущая женщина на теле паука, её слёзы — чужие голоса", [
        ("A", "Паутина-витраж: сеть во всю стену светится бирюзой, в ней коконы изгнанных", a),
        ("B", "Озеро слёз: стена плачущих лиц, слёзы стекают в мелкое озеро вдоль стены", b),
        ("C", "Гнездо: её ниша под пологом шёлка, мешки с яйцами, лица с открытыми ртами", c)])


# =====================================================================================
# 1-3 Echo Wyrm: a blind chasm serpent with ear-fins that hears every step.
# =====================================================================================
def wyrm():
    Z, ROCK, BLUE = "1-3_ChasmOfEchoes", (34, 44, 64), (120, 170, 220)
    a = Panel(Z, "1-3_EchoLedge")
    a.poly([(0, 20), (40, 30), (60, 80), (30, 120), (0, G)], ROCK)    # the far cliff of the chasm
    a.poly([(W, 10), (280, 40), (262, 110), (W, G)], dk(ROCK, 1.1))
    a.rect(0, 120, W, G, (8, 10, 18))                                 # the drop just behind the ledge
    for i in range(8): a.rect(84 + i * 9, 36 + int(math.sin(i * 0.5) * 4), 90 + i * 9, 39 + int(math.sin(i * 0.5) * 4), (110, 84, 60))  # a bridge snapped mid-span
    for x in (84, 156):
        for y in range(36, 92, 3): a.rect(x + (y - 36) // 10, y, x + 1 + (y - 36) // 10, y + 2, (110, 84, 60))
    a.rings(220, 120, 5, BLUE, 90)
    a.floor(); a.figures("echo_wyrm")

    b = Panel(Z, "1-3_EchoLedge")
    b.wall(dk(ROCK, 0.7))
    for i, x in enumerate(range(10, 320, 16)):                        # stone pipes of a natural organ
        h = 40 + int(abs(math.sin(i * 0.7)) * 70)
        b.rect(x, 0, x + 12, h, mix(ROCK, BLUE, 0.15)); b.rect(x, 0, x + 2, h, mix(ROCK, BLUE, 0.35))
        b.poly([(x, h), (x + 12, h), (x + 6, h + 8)], mix(ROCK, BLUE, 0.15))
        hb = 20 + int(abs(math.cos(i * 0.9)) * 40)
        b.poly([(x + 1, G), (x + 6, G - hb), (x + 11, G)], dk(ROCK, 1.2))
    b.rings(160, 70, 6, BLUE, 100)
    b.floor(); b.figures("echo_wyrm")

    c = Panel(Z, "1-3_EchoLedge")
    c.wall(ROCK); c.stalactites(dk(ROCK, 1.3))
    for i in range(46):                                                # a shed skin coiled across the wall
        t = i / 46 * math.tau * 1.3
        x, y = 160 + math.cos(t) * (100 - i), 80 + math.sin(t) * (44 - i * 0.5)
        c.ell(int(x), int(y), 7, 6, (110, 120, 140), 180); c.rect(int(x) - 3, int(y) - 1, int(x) + 3, int(y), (150, 160, 176), 180)
    c.poly([(54, 60), (40, 46), (48, 64)], (130, 140, 160))           # the husk of an ear-fin
    for x in (30, 290):
        for y in range(0, 110, 3): c.rect(x, y, x + 1, y + 2, (110, 84, 60))  # old climbers' ropes
    c.bones(120, G - 2, 6); c.bones(250, G - 2, 4, seed=5)
    c.floor(); c.figures("echo_wyrm")
    sheet("1-3", "1-3 Echo Wyrm: слепой змей пропасти, вместо глаз уши-плавники, слышит каждый шаг", [
        ("A", "Последний уступ: за спиной обрыв в пустоту, мост оборван, змей поднимается из темноты", a),
        ("B", "Каменный орган: сталактиты как трубы органа, от каждого шага по ним идут круги звука", b),
        ("C", "Логово: сброшенная шкура змея кольцами по стене, верёвки скалолазов, кости", c)])


# =====================================================================================
# 1-4 the Jailer: Chain Rush, Shackle Quake, Release the Prisoners.
# =====================================================================================
def jailer():
    Z, ST, RUST, FIRE = "1-4_JailersDescent", (54, 46, 50), (120, 62, 44), (255, 150, 60)
    a = Panel(Z, "1-4_WardensHall")
    a.wall(ST, bricks=(16, 8))
    for tier, y in enumerate((20, 74)):                               # two tiers of cells
        a.rect(0, y + 44, W, y + 48, dk(ST, 0.6))                    # the walkway
        for x in range(8, 320, 40):
            if 120 < x < 200: continue
            a.rect(x, y, x + 28, y + 44, (14, 10, 12)); a.bars(x + 3, y + 2, x + 27, y + 44, (90, 86, 92), 5)
            if (x + tier) % 3 == 0: a.ell(x + 12, y + 16, 2, 3, (220, 200, 170)); a.ell(x + 17, y + 16, 2, 3, (220, 200, 170))
    a.arch(122, 76, 40, (10, 8, 10)); a.bars(126, 64, 196, G, (96, 92, 100), 7)   # the great gate
    for x in (112, 208): a.rect(x, 110, x + 4, G, (60, 40, 30)); a.flame(x + 2, 110, 4, FIRE)
    a.floor(); a.figures("the_jailer")

    b = Panel(Z, "1-4_WardensHall")
    b.wall(dk(ST, 0.85), bricks=(20, 10), seed=3)
    b.d.ellipse([110, 20, 210, 120], outline=A((90, 60, 40)), width=8)   # the cell winch
    for k in range(8):
        t = k / 8 * math.tau
        b.poly([(160, 70), (160 + math.cos(t) * 46, 70 + math.sin(t) * 46), (160 + math.cos(t + 0.08) * 46, 70 + math.sin(t + 0.08) * 46)], (80, 54, 36))
    b.ell(160, 70, 8, 8, (70, 66, 70))
    for x in (110, 210): b.chain(x, 0, 70)
    for x in (30, 60, 260, 290):                                     # chains from the winch to the cell doors
        b.chain(x, 0, 120)
        b.rect(x - 10, 120, x + 12, G, (14, 10, 12)); b.bars(x - 8, 122, x + 12, G, (90, 86, 92), 5)
    b.d.ellipse([140, 112, 180, 136], outline=A((170, 140, 70)), width=3)  # the great key ring
    for k in range(6): b.rect(146 + k * 5, 132, 148 + k * 5, 146, (170, 140, 70))
    for x in (96, 224): b.rect(x - 6, 128, x + 6, 132, (60, 56, 60)); b.rect(x - 2, 132, x + 2, G, (60, 56, 60)); b.flame(x, 128, 5, FIRE)
    b.floor(); b.figures("the_jailer")

    c = Panel(Z, "1-4_WardensHall")
    c.wall(dk(ST, 0.6))
    for i, y in enumerate((10, 46, 82)):                              # a round shaft of cells, ring above ring
        rx, ry = 190 - i * 10, 14 - i * 2
        c.d.ellipse([160 - rx, y - ry + 34, 160 + rx, y + ry + 34], outline=A(dk(ST, 1.3)), width=4)
        for k in range(14):
            t = k / 14 * math.pi
            x = int(160 + math.cos(t) * (rx - 10))
            c.rect(x - 6, y + 4, x + 6, y + 30 + int(math.sin(t) * 6), (14, 10, 12)); c.bars(x - 5, y + 6, x + 6, y + 30 + int(math.sin(t) * 6), (90, 86, 92), 4)
    for x0 in (60, 110, 210, 260):
        for i in range(30): c.rect(int(x0 + (160 - x0) * i / 30), int(i * 2.4), int(x0 + (160 - x0) * i / 30) + 2, int(i * 2.4) + 2, (80, 76, 84))
    c.ell(160, 74, 8, 6, (70, 66, 70))                                # shackles where the chains meet
    c.bars(100, 138, 220, G, (60, 56, 62), 6)                         # a grate in the floor
    c.floor(); c.figures("the_jailer")
    sheet("1-4", "1-4 The Jailer: Chain Rush, Shackle Quake, Release the Prisoners", [
        ("A", "Ярусы камер: два ряда камер с глазами в темноте и большие ворота; «выпустить узников» = камеры открываются", a),
        ("B", "Ворот: огромное колесо, цепи от него к дверям камер, связка ключей, жаровни", b),
        ("C", "Колодец: круглая шахта, кольца камер уходят вверх, цепи сходятся к кандалам над ареной", c)])


# =====================================================================================
# 1-5 the Eyeless Sovereign: skull king with bleeding eyes, crown and red robe; he crowned himself among exiles.
# =====================================================================================
def sovereign():
    Z, FLESH, BONE, RED, VIO = "1-5_HallOfEyes", (96, 34, 46), (206, 196, 168), (190, 40, 50), (120, 60, 160)
    a = Panel(Z)
    a.wall(FLESH)
    r = random.Random(4)
    for _ in range(60):
        a.eye(r.randrange(W), r.randrange(10, 140), r.choice((2, 2, 3)), iris=r.choice(((70, 140, 220), (90, 170, 90), (150, 110, 60), RED)))
    for x in (30, 110, 290):                                          # spine columns
        for y in range(0, G, 9): a.rect(x, y, x + 14, y + 7, BONE); a.rect(x - 3, y + 2, x + 17, y + 5, dk(BONE, 0.8))
    a.prop("bone_throne", 284); a.prop("candle_skulls", 150)
    a.floor(); a.figures("eyeless_sovereign")

    b = Panel(Z)
    b.wall((26, 18, 34))
    for x in range(14, 320, 56): b.column(x, 14, 20, (70, 60, 78), cap=BONE)
    for x in (40, 196, 236): b.banner(x, 30, 16, 40, (60, 80, 120), mark=RED)   # stolen royal banners, torn and defaced
    b.ell(126, 56, 30, 30, (40, 20, 30)); b.d.ellipse([96, 26, 156, 86], outline=A(BONE), width=3)
    b.eye(126, 56, 9, iris=RED)                                       # a rose window made of one stolen eye
    for k in range(12):
        t = k / 12 * math.tau
        b.rect(int(126 + math.cos(t) * 24), int(56 + math.sin(t) * 24), int(126 + math.cos(t) * 24) + 2, int(56 + math.sin(t) * 24) + 2, BONE)
    b.prop("bone_throne", 284)
    b.floor(); b.figures("eyeless_sovereign")

    c = Panel(Z)
    c.wall((30, 16, 26))
    for x in range(0, W, 40):                                          # robe-red drapes
        c.poly([(x, 0), (x + 30, 0), (x + 24, G), (x + 6, G)], dk(RED, 0.55))
        c.rect(x + 6, 0, x + 9, G, dk(RED, 0.75))
    for x in (130, 190): c.chain(x, 0, 30)
    c.poly([(120, 30), (200, 30), (180, 44), (140, 44)], BONE)          # a chandelier of eyes
    for k in range(9): c.eye(124 + k * 9, 46 + (k % 2) * 4, 2, iris=RED); c.flame(124 + k * 9, 30, 2, (240, 200, 120))
    c.glow(160, 40, 50, (240, 200, 120), 50)
    for x in (40, 280): c.prop("candle_skulls", x)
    c.floor(); c.figures("eyeless_sovereign")
    sheet("1-5", "1-5 Eyeless Sovereign: череп-король в короне, глаза кровоточат; Gaze of the Blind, Open Eyes", [
        ("A", "Зал плоти: стены из плоти в тысячах украденных глаз, колонны-позвоночники, костяной трон", a),
        ("B", "Пародия на двор: костяная колоннада, украденные королевские знамёна, роза-витраж из одного глаза", b),
        ("C", "Люстра глаз: багровые занавеси, как его мантия, над ареной люстра из глаз на цепях", c)])


# =====================================================================================
# 2-1 the Ashen Stag: spirit of the burnt forest; ash body, antlers that never stop burning.
# =====================================================================================
def stag():
    Z, COAL, ASH, EMB = "2-1_AshenWilds", (40, 34, 42), (185, 176, 168), (255, 138, 58)
    a = Panel(Z, "2-1_BurningGrove")
    a.glow(160, G, 170, EMB, 70, 5, ry=60)
    for i, x in enumerate((10, 50, 92, 228, 270, 308)):
        a.tree(x, 90 + (i * 17) % 40, COAL, 9, seed=i, flames=EMB)
    a.prop("burning_tree", 160)
    a.smoke(140, 60); a.smoke(250, 70)
    a.floor(); a.figures("ashen_stag")

    b = Panel(Z, "2-1_BurningGrove")
    for i, x in enumerate(range(0, W, 22)):                           # the burning edge far off
        a_ = 30 + (i * 13) % 30
        b.tree(x, a_, dk(COAL, 1.3), 4, seed=i + 20, flames=EMB)
    b.glow(160, 120, 200, EMB, 40, 4, ry=30)
    for x in range(20, 300, 26): b.rect(x - 5, G - 8, x + 5, G, dk(COAL, 1.1)); b.ell(x, G - 8, 5, 2, (120, 96, 70))   # rows of stumps
    b.rect(230, 50, 252, G, (50, 40, 40)); b.poly([(224, 50), (258, 50), (241, 34)], (60, 46, 44))   # a burnt watch post
    b.rect(234, 60, 248, 70, (20, 14, 14))
    b.rect(100, 70, 102, G, (80, 64, 50)); b.banner(103, 72, 16, 32, (106, 128, 156), mark=(200, 190, 160))  # the king's banner of the burning
    b.smoke(240, 34)
    b.floor(); b.figures("ashen_stag")

    c = Panel(Z, "2-1_BurningGrove")
    c.glow(170, 100, 120, EMB, 40, 4)
    c.tree(170, 128, dk(COAL, 0.8), 18, seed=11)                       # the old oak, dead but standing
    for x, y in ((150, 56), (194, 52), (132, 76), (212, 78)):          # antler racks hung on it as offerings
        for sd in (-1, 1):
            c.rect(x + sd * 2, y - 12, x + sd * 2 + 2, y, ASH)
            for k in range(3): c.rect(x + sd * (3 + k), y - 4 - k * 4, x + sd * (3 + k) + sd * 4 + 1, y - 3 - k * 4, ASH)
        c.rect(x - 3, y, x + 5, y + 3, (120, 112, 104))
    for x in (40, 90, 260, 300): c.rect(x - 6, G - 22, x + 6, G, (90, 86, 84)); c.rect(x - 6, G - 22, x - 4, G, (120, 116, 110))   # standing stones
    for x in range(10, W, 9): c.rect(x, G - 2, x + 4, G, ASH, 160)
    c.prop("ember_pile", 120); c.prop("ember_pile", 236)
    c.floor(); c.figures("ashen_stag")
    sheet("2-1", "2-1 Ashen Stag: дух сожжённого леса, рога горят; таран, угли с рогов, пепел с неба", [
        ("A", "Горящая роща (как сейчас, доделать): кольцо горящих деревьев, в центре большой горящий дуб", a),
        ("B", "Королевская просека: ряды пней, горелая вышка, знамя приказа сжечь лес, вдали горит край леса", b),
        ("C", "Святой дуб: мёртвый старый дуб, на нём рога-подношения, камни кругом, кучи углей", c)])


# =====================================================================================
# 2-2 the Iron Marshal: dead border commander, banner-spear with the faded Eye, calls the garrison out of the gate.
# =====================================================================================
def marshal():
    Z, ST, RUST, AZ, CRIM, GH = "2-2_ShatteredMarch", (78, 74, 86), (130, 70, 50), (106, 128, 156), (110, 46, 52), (159, 224, 232)
    a = Panel(Z, "2-2_FortCourtyard")
    a.wall(ST, top=40, bricks=(14, 8))
    for x in range(0, W, 10): a.rect(x, 34, x + 6, 40, ST)
    for x in (30, 266): a.banner(x, 50, 18, 46, AZ, mark=(200, 190, 160))
    a.arch(120, 80, 50, (14, 12, 18))
    a.prop("broken_gate", 160)
    for x in (140, 180): a.ell(x, 100, 2, 1, GH)                      # garrison eyes in the gateway
    a.floor(); a.figures("iron_marshal")

    b = Panel(Z, "2-2_FortCourtyard")
    b.wall(dk(ST, 0.9), top=60, bricks=(14, 8), seed=2)
    for x in range(0, W, 10): b.rect(x, 54, x + 6, 60, dk(ST, 0.9))
    for x in range(14, 120, 12):                                      # graves of the garrison: helmets on spears
        b.rect(x, G - 30, x + 2, G, (90, 70, 50)); b.ell(x + 1, G - 32, 4, 3, (110, 110, 120))
    for x in range(210, 310, 12): b.rect(x, G - 30, x + 2, G, (90, 70, 50)); b.ell(x + 1, G - 32, 4, 3, (110, 110, 120))
    b.rect(150, 40, 154, G, (90, 70, 50)); b.rect(140, 40, 164, 44, (90, 70, 50))   # the muster bell
    b.poly([(146, 44), (158, 44), (160, 60), (144, 60)], (150, 120, 70))
    b.rect(170, 70, 200, G, (60, 50, 44)); b.bars(172, 76, 198, G - 4, (100, 90, 80), 6)   # a spear rack
    b.floor(); b.figures("iron_marshal")

    c = Panel(Z, "2-2_FortCourtyard")
    c.rect(0, 100, W, G, (50, 44, 54))                                # the burnt border below, seen from the wall
    for i, x in enumerate(range(0, W, 30)): c.tree(x, 20 + (i * 7) % 14, (34, 30, 36), 3, seed=i)
    c.rect(0, 118, W, G, ST)
    for x in range(0, W, 16): c.rect(x, 108, x + 10, 118, ST); c.rect(x, 108, x + 2, 118, mix(ST, (255, 255, 255), 0.15))
    c.rect(250, 30, 300, G, dk(ST, 0.8)); c.rect(246, 24, 304, 32, dk(ST, 0.8))   # a corner tower
    c.rect(272, 0, 274, 24, (90, 70, 50)); c.banner(275, 4, 14, 26, CRIM, mark=(200, 190, 160))
    c.rect(40, 96, 56, 108, (60, 56, 60)); c.flame(48, 96, 5, (255, 150, 60))   # a signal brazier
    c.floor(); c.figures("iron_marshal")
    sheet("2-2", "2-2 Iron Marshal: мёртвый командир границы, копьё-знамя; трубит сбор, гарнизон выходит из ворот", [
        ("A", "Двор у ворот (как сейчас, доделать): разбитые ворота в центре, в проёме глаза гарнизона", a),
        ("B", "Плац: могилы гарнизона (шлемы на копьях), колокол сбора, стойка копий", b),
        ("C", "На стене: бой на стене форта, за зубцами выжженная граница, башня со знаменем, сигнальный огонь", c)])


# =====================================================================================
# 3-1 Ser Halvard: captain of the Kingsguard, the man who carried the infant prince to the Abyss.
# =====================================================================================
def halvard():
    Z, MAR, AZ, GOLD = "3-1_GildedGate", (216, 209, 194), (68, 114, 188), (238, 216, 120)
    a = Panel(Z)
    a.wall(dk(MAR, 0.62), bricks=(18, 9))
    a.arch(110, 100, 26, (250, 220, 170))                             # the gate passage, dawn behind it
    a.shaft(120, 200, 100, 220, (255, 230, 180), 30)
    a.bars(114, 26, 206, 60, (90, 86, 92), 7)                         # the portcullis, raised
    for x in (30, 268): a.prop("king_statue", x + 10)
    for x in (80, 224): a.banner(x, 20, 16, 50, AZ, mark=GOLD)
    a.floor(); a.figures("ser_halvard")

    b = Panel(Z)
    b.rect(0, 120, W, G, (30, 16, 40))                                # the Abyss's lip right behind the balustrade
    b.glow(180, 140, 90, (150, 80, 200), 60, 4, ry=20)
    for x in list(range(0, 130, 10)) + list(range(230, W, 10)):        # a balustrade broken in the middle
        b.rect(x + 2, 126, x + 7, G, MAR); b.ell(x + 4, 130, 3, 2, MAR)
    b.rect(0, 122, 130, 127, MAR); b.rect(230, 122, W, 127, MAR)
    b.rect(100, 40, 106, 122, dk(MAR, 0.8)); b.rect(96, 36, 110, 42, GOLD)   # the Eye on a pillar at the edge
    b.eye(103, 30, 5)
    b.rect(260, 70, 262, 122, (60, 50, 40)); b.rect(256, 66, 266, 74, GOLD); b.glow(261, 70, 16, GOLD, 60)   # a lantern
    b.floor(); b.figures("ser_halvard")

    c = Panel(Z)
    c.wall(dk(MAR, 0.7), bricks=(18, 9), seed=4)
    for x in range(20, 300, 34):                                     # shields of the Kingsguard on the wall
        c.ell(x + 8, 50, 9, 11, AZ); c.eye(x + 8, 50, 2)
    for x in (40, 250): c.prop("suit_of_armor", x)
    c.rect(110, 90, 160, G, (90, 70, 50)); c.bars(112, 96, 158, G - 4, (170, 170, 180), 6)   # a sword rack
    c.rect(190, 96, 194, G, (110, 84, 60)); c.rect(180, 104, 204, 108, (110, 84, 60)); c.ell(192, 96, 6, 6, (150, 120, 80))   # a straw dummy
    c.floor(); c.figures("ser_halvard")
    sheet("3-1", "3-1 Ser Halvard: капитан гвардии, это он отнёс младенца к Бездне; двуручник, выпад через арену", [
        ("A", "Барбакан: проход ворот, решётка поднята, за ней рассвет; статуи короля, знамёна гвардии", a),
        ("B", "Врата изгнания: балюстрада над Бездной, разломанная в центре, отсюда бросают проклятых; фонарь, Око", b),
        ("C", "Двор гвардии: щиты с Оком на стене, доспехи, стойка мечей, соломенное чучело", c)])


# =====================================================================================
# 3-2 the High Seer: painted-eye blindfold, sun staff; beams strike marked points on the floor; calls Watcher Sigils.
# =====================================================================================
def seer():
    Z, MAR, AZ, GOLD = "3-2_CathedralOfTheEye", (216, 209, 194), (68, 114, 188), (238, 216, 120)
    a = Panel(Z)
    a.wall(dk(MAR, 0.55))
    a.arch(110, 100, 10, (30, 40, 70))                                # the apse window
    for k in range(16):
        t = k / 16 * math.tau
        a.poly([(160, 66), (160 + math.cos(t) * 50, 66 + math.sin(t) * 50), (160 + math.cos(t + 0.3) * 50, 66 + math.sin(t + 0.3) * 50)], (AZ, GOLD, (180, 60, 70), (90, 160, 120))[k % 4], 200)
    a.eye(160, 66, 10)
    for x in (100, 160, 220): a.shaft(x - 6, x + 6, x - 14, x + 14, (255, 240, 190), 40)   # beams onto the floor
    a.rect(140, 120, 180, G, MAR); a.rect(136, 116, 184, 122, GOLD)                   # the altar
    for x in (40, 280): a.prop("candelabra", x)
    a.floor(); a.figures("high_seer")

    b = Panel(Z)
    b.wall(dk(MAR, 0.6), bricks=(20, 10))
    b.rect(90, 70, 230, 110, (90, 60, 40)); b.rect(90, 66, 230, 72, GOLD)   # the judges' bench
    for x in (110, 160, 210): b.rect(x - 8, 40, x + 8, 70, (110, 30, 40))    # three high seats
    b.rect(140, 112, 180, G, (90, 60, 40))                             # the lectern and the book of the cursed
    b.poly([(128, 112), (192, 112), (186, 104), (134, 104)], (230, 224, 200))
    for x in (10, 270):                                               # shelves of ledgers
        b.rect(x, 30, x + 40, G, (70, 46, 34))
        for y in range(36, G, 14): b.rect(x + 2, y, x + 38, y + 10, (120, 40, 40)); b.rect(x + 2, y + 10, x + 38, y + 12, (60, 40, 30))
    b.banner(80, 14, 16, 40, AZ, mark=GOLD); b.banner(224, 14, 16, 40, AZ, mark=GOLD)
    b.floor(); b.figures("high_seer")

    c = Panel(Z)
    c.wall(dk(MAR, 0.5))
    c.d.pieslice([20, -60, 300, 160], 180, 360, fill=A(dk(MAR, 0.7)))   # the dome
    c.ell(160, 4, 16, 8, (255, 240, 190))                             # the oculus
    c.shaft(146, 174, 120, 200, (255, 240, 190), 40)
    c.d.ellipse([110, 136, 210, 152], outline=A(GOLD), width=2)        # a sun dial set in the floor
    for k in range(12):
        t = k / 12 * math.tau
        c.rect(int(160 + math.cos(t) * 46), int(144 + math.sin(t) * 7), int(160 + math.cos(t) * 46) + 2, int(144 + math.sin(t) * 7) + 1, GOLD)
    for x in range(30, 300, 60): c.column(x, 12, 30, MAR, cap=GOLD)
    c.floor(); c.figures("high_seer")
    sheet("3-2", "3-2 High Seer: повязка с нарисованным глазом, посох-солнце; лучи бьют в пол, зовёт Око-стражей", [
        ("A", "Апсида Ока: витраж-глаз, из окон падают лучи в пол (под его приём), алтарь, канделябры", a),
        ("B", "Зал приговоров: судейская скамья, книга проклятых на аналое, полки с реестрами", b),
        ("C", "Купол солнца: в куполе окно-око, столб света, солнечные часы в полу", c)])


# =====================================================================================
# 3-3 King Aurelian, the father. Golden throne; family portrait with the child's face scratched out.
# =====================================================================================
def king():
    Z, MAR, AZ, GOLD, SUN = "3-3_ThroneRoom", (216, 209, 194), (68, 114, 188), (238, 216, 120), (255, 160, 90)
    a = Panel(Z)
    a.wall((40, 44, 70))
    for x in range(14, 320, 50): a.column(x, 14, 16, MAR, cap=GOLD)
    a.ell(130, 56, 30, 30, (30, 40, 80)); a.d.ellipse([100, 26, 160, 86], outline=A(GOLD), width=3); a.eye(130, 56, 8)
    for x in (40, 196): a.banner(x, 24, 16, 50, AZ, mark=GOLD)
    a.rect(236, 136, W, 142, MAR); a.rect(244, 142, W, G, MAR)    # steps under the throne
    a.prop("golden_throne", 278, 138)
    a.floor(); a.figures("king_aurelian")

    b = Panel(Z)
    b.wall((60, 40, 50))
    for x in (20, 90, 230, 290):                                       # tall sunset windows
        b.arch(x, 26, 20, (255, 190, 120)); b.rect(x + 12, 20, x + 14, 120, (80, 50, 50))
        b.poly([(x, 120), (x + 26, 120), (x + 60, G), (x + 20, G)], SUN, 40)
    b.rect(130, 20, 190, 70, (90, 70, 40)); b.rect(134, 24, 186, 66, (120, 90, 80))   # the family portrait
    for x, h in ((146, 26), (160, 30)): b.ell(x, 40, 5, 6, (220, 190, 160)); b.rect(x - 6, 46, x + 6, 66, (60, 70, 120))
    b.ell(174, 50, 4, 5, (40, 30, 30)); b.rect(170, 55, 178, 66, (60, 70, 120))   # the child, face scratched out
    b.prop("golden_throne", 280, 146)
    b.floor(); b.figures("king_aurelian")

    c = Panel(Z)
    c.wall((36, 40, 66))
    for x in range(14, 320, 50): c.column(x, 14, 16, MAR, cap=GOLD)
    c.rect(236, 132, W, G, MAR); c.rect(232, 130, W, 134, GOLD); c.rect(116, 136, 168, G, MAR); c.rect(112, 134, 172, 137, GOLD)
    c.prop("golden_throne", 282, 132)
    c.poly([(128, 136), (156, 136), (158, 102), (126, 102)], (30, 26, 34)); c.poly([(126, 102), (158, 102), (142, 92)], (30, 26, 34))   # a smaller seat under black cloth
    c.banner(200, 24, 16, 50, AZ, mark=GOLD); c.banner(134, 24, 16, 50, (40, 30, 40))
    c.floor(); c.figures("king_aurelian")
    sheet("3-3", "3-3 King Aurelian, отец: финальный бой в тронном зале Этерайона", [
        ("A", "Тронный зал (как сейчас, доделать): колоннада, роза-витраж с Оком, трон на ступенях", a),
        ("B", "Закат: высокие окна, косые лучи через зал, ковёр, над троном портрет с выцарапанным лицом ребёнка", b),
        ("C", "Два трона: рядом с золотым малый трон наследника под чёрным покрывалом, одно знамя траурное", c)])


if __name__ == "__main__":
    for f in (gnawer, murmurs, wyrm, jailer, sovereign, stag, marshal, halvard, seer, king):
        f()
