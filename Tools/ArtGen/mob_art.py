"""
Redrawn regular mobs, biome by biome, in the style of the redrawn bosses (mid tones, big faces, parts on a skeleton,
shaded and outlined one by one). Every mob is drawn from a pose dict, so the still sprite and each animation frame
come out of the same code: parts that do not move stay byte-identical.

Facing left, feet on the bottom row. Sizes stay those of the old sprites (the user's call, 2026-12-11).

Writes Art/Concepts/Mobs/<mob>_base.png and Art/Previews/Mobs/<mob>_base.png (x6, beside the old sprite, the knight
and the other mobs of its biome).

Run:  python Tools/ArtGen/mob_art.py
"""
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw
import lighting
from pixel import hexc, Canvas
from world import ROOT, ramp, hero, autoshade, deeper, RAMPS, OUT, BONE, WOOD, IRON
from boss_concepts import tube, along
from act1 import PALE, TEAL_HI, TEAL_MID

CONCEPTS = os.path.join(ROOT, "Art", "Concepts", "Mobs")
PREVIEWS = os.path.join(ROOT, "Art", "Previews", "Mobs")
MOBS = os.path.join(ROOT, "Assets", "Resources", "Art", "Mobs")

# ---------------------------------------------------------------- 1-1 Weeping Sentinel

# A slate-blue habit, one tone lighter than the lake's dark water so the figure reads on it; the mask bone white,
# the tears the lake's teal light (MobLights gives him a teal glow).
HABIT = ramp("#6c6a92", "#4a4868", "#302e48")
HABIT_FAR = ramp("#4a4868", "#363452", "#22203a")
SASH = ramp("#7fc4cc", "#4f8e9c", "#2f5a68")
SHOE = ramp("#7a6e84", "#564c62", "#383042")

SW, SH = 28, 42          # the still sprite (Resources/Art/Mobs/weeping_sentinel.png); body column 14
MASK_SH = hexc("#b8a888")
HOLLOW = hexc("#1c1a2c")
HABIT_HI = hexc("#6c6a92")
HABIT_SH = hexc("#302e48")
SPEAR_L = 40             # butt to tip
TEAR_GLOW = hexc("#e8fbff")

SENTINEL_IDLE = dict(
    bob=0,               # head and shoulders, px down
    lx=0,                # head and shoulders, px sideways (+ = leaning back, away from the hero)
    hem=0,               # hem sway, px (+ = trailing back)
    near_foot=(11, 41),  # sole points (heel x, floor y); toes point left
    far_foot=(18, 41),
    grip=(4, 25),        # near fist on the shaft
    elbow=None,          # None: hanging by his side under the shoulder
    ang=0,               # spear angle, degrees from upright, + = tip forward (left)
    grip_at=16,          # where the fist holds the shaft, px from the butt
    butt=None,           # a spear let go: its butt on the floor (death), the fist ignored
    tear=0,              # 0..3: the bright drop running down the tear track, 3 = dripping off the chin
    glow=0,              # 0..2: the tears lighting up (the tear cast)
    collapse=0.0,        # 0..1: the empty habit settling into a heap (death)
    crack=0,             # 0 whole, 1 cracked through, 2 split in two halves
    tears_out=False,     # the light gone from the tears
    alpha=1.0,
)


class TCanvas(Canvas):
    """A Canvas whose drawing calls pass every point through T first (offset onto a wider canvas, the death's settling)."""
    def __init__(self, w, h, T):
        super().__init__(w, h)
        self.T = T

    def _p(self, pts):
        return [self.T(x, y) for x, y in pts]

    def px(self, x, y, c):
        x, y = self.T(x, y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.img.putpixel((x, y), c)

    def rect(self, x0, y0, x1, y1, c):
        self.d.polygon(self._p([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), fill=c)

    def ell(self, x0, y0, x1, y1, c):
        if getattr(self.T, "turns", False):   # a turned outline: the ellipse as a polygon, turned point by point
            cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
            pts = [(cx + rx * math.cos(k * math.tau / 28), cy + ry * math.sin(k * math.tau / 28)) for k in range(28)]
            self.d.polygon(self._p(pts), fill=c)
            return
        (a, b), (e, f) = self.T(x0, y0), self.T(x1, y1)
        self.d.ellipse([min(a, e), min(b, f), max(a, e), max(b, f)], fill=c)

    def poly(self, pts, c):
        self.d.polygon(self._p(pts), fill=c)

    def line(self, pts, c, w=1):
        self.d.line(self._p(pts), fill=c, width=w)


def tpart(img, fn, T, shade=True, outline=True):
    """world.part on a TCanvas: one part on its own layer, shaded, outlined, casting its shadow on what is under it."""
    t = TCanvas(img.width, img.height, T)
    fn(t)
    if shade:
        autoshade(t)
    if outline:
        t.outline(OUT)
    base = np.array(img)
    lighting.cast_shadow(base, np.array(t.img)[..., 3], deeper)
    out = Image.fromarray(base)
    out.alpha_composite(t.img)
    return out


class TDraw:
    """ImageDraw marks through the same T."""
    def __init__(self, img, T):
        self.d, self.T = ImageDraw.Draw(img), T

    def point(self, xy, fill):
        self.d.point(self.T(*xy), fill=fill)

    def line(self, pts, fill):
        self.d.line([self.T(x, y) for x, y in pts], fill=fill)

    def rectangle(self, box, fill):
        (a, b), (c, d) = self.T(box[0], box[1]), self.T(box[2], box[3])
        self.d.rectangle([min(a, c), min(b, d), max(a, c), max(b, d)], fill=fill)


def rnd(v):
    return int(math.floor(v + 0.5))


def sentinel_frame(p=SENTINEL_IDLE, W=SW, ox=0):
    """Three quarters to the left like the knight (both eye holes show), the spear ahead of him.
    W, ox: canvas width and how far right the 28 px sprite sits on it (animation frames are wider than the sprite)."""
    p = {**SENTINEL_IDLE, **p}
    b, lx, hem, c = p["bob"], p["lx"], p["hem"], p["collapse"]
    floor = SH - 1

    def T(x, y):   # the habit settling: points sink to the floor and spread a little round the body column
        if c:
            x = 15 + (x - 15) * (1 + 0.5 * c)
            y = floor - (floor - y) * (1 - 0.82 * c)
        return (rnd(x + ox), rnd(y))

    def U(x, y):   # head and shoulders
        return (x + lx, y + b)

    def M(x, y):   # the waist: half of the lean
        return (x + lx // 2, y + (b + 1) // 2 if b > 0 else y + b)

    # the mask is rigid: it only moves with the point it sits on
    mcx, mcy = T(*U(13, 11))
    mdx, mdy = mcx - (13 + ox), mcy - 11
    if c > 0.6:   # fallen off onto the front of the heap
        mdx, mdy = -4, floor - 1 - 17
    TM = lambda x, y: (rnd(x + mdx + ox), rnd(y + mdy))

    def foot(x, y):
        def f(t):   # a pointed soft shoe under the hem, toe to the left
            t.poly([(x - 4, y), (x + 2, y), (x + 2, y - 3), (x - 2, y - 2)], SHOE)
        return f

    def habit_back(t):   # the hood's fall down the back, far plane
        t.poly([U(19, 8), U(23, 13), M(24 + hem, 26), (25 + hem, 37), (20, 37), M(19, 16)], HABIT_FAR)

    def habit(t):   # a long habit hanging from the shoulders, widening to a ragged hem
        t.poly([U(10, 17), U(20, 16), M(22, 24), (24 + hem, 37), (21 + hem, 38), (18, 37), (15, 38),
                (11 + hem // 2, 37), (7 + hem // 2, 37), M(9, 26)], HABIT)

    def cord(t):   # a teal cord round the waist, its end hanging in front
        x0, y0 = M(9, 27)
        t.rect(x0, y0, x0 + 12, y0, SASH)
        t.rect(x0 + 1, y0 + 1, x0 + 1, y0 + 5, SASH)

    def hood(t):   # a deep cowl framing the mask, a point at the back
        t.poly([U(8, 7), U(11, 2), U(16, 1), U(21, 3), U(23, 9), U(21, 17), U(10, 18), U(7, 13)], HABIT)

    def hollow(t):   # the dark inside the cowl round the mask
        (x0, y0), (x1, y1) = U(8, 4), U(19, 18)
        t.ell(x0, y0, x1, y1, HOLLOW)

    half = 1 if p["crack"] >= 2 else 0   # the two halves of a split mask, 1 px apart

    def mask(t):   # a bone mask, turned a little to the left: the far side narrower
        left = [(10, 6), (13, 5), (13, 17), (11, 16), (9, 13), (9, 8)]
        right = [(14, 5), (17, 6), (18, 9), (17, 14), (14, 17)]
        if half:
            t.poly([(x - 1, y) for x, y in left], BONE)
            t.poly([(x + 1, y + 1) for x, y in right], BONE)
        else:
            t.poly(left[:2] + right + left[2:], BONE)

    # the near arm: shoulder, elbow, the fist on the shaft
    sx, sy = U(14, 19)
    held = p["butt"] is None
    gx, gy = p["grip"]
    ex, ey = p["elbow"] if p["elbow"] else U(15, 25)
    if not held:   # let go: the arm hangs by his side
        gx, gy = U(11, 28)
        ex, ey = U(14, 25)
    a = math.radians(p["ang"])
    dx, dy = -math.sin(a), -math.cos(a)            # butt -> tip
    if held:
        bx, by = gx - dx * p["grip_at"], gy - dy * p["grip_at"]
    else:
        bx, by = p["butt"]
    px_, py_ = dy, -dx                              # across the shaft

    def S(s, w=0):   # a point s px up the shaft from the butt, w px across it
        return (bx + dx * s + px_ * w, by + dy * s + py_ * w)

    def upper(t):
        tube(t, [(sx, sy), (ex, ey)], 2.6, 2.2, HABIT, 16)

    def sleeve(t):   # forearm to the fist in a wide bell sleeve whose cuff droops under the wrist
        wx, wy = gx + (ex - gx) * 0.25, gy + (ey - gy) * 0.25
        tube(t, [(ex, ey), (wx, wy)], 2.0, 2.6, HABIT, 16)
        t.poly([(wx - 1, wy), (wx + 3, wy), (wx + 2, wy + 4), (wx, wy + 4)], HABIT)

    def shaft(t):
        t.line([S(0), S(SPEAR_L - 7)], WOOD)

    def head(t):   # a leaf blade on a socket
        t.poly([S(SPEAR_L - 8), S(SPEAR_L - 4, 2), S(SPEAR_L), S(SPEAR_L - 4, -2)], IRON)

    def tassel(t):   # hangs from the socket, whatever the spear's angle
        x, y = S(SPEAR_L - 9)
        t.poly([(x + 1, y), (x + 2, y), (x + 2, y + 4), (x + 1, y + 3)], SASH)

    def fist(t):
        t.ell(gx - 2, gy - 2, gx + 2, gy + 1, PALE)

    spear = [shaft, head, tassel]
    arm = [upper, sleeve, fist] if held else [upper, sleeve, fist]
    body = [(foot(*p["far_foot"]), True), habit_back, habit, cord, (foot(*p["near_foot"]), True), hood, (hollow, False)]
    img = Image.new("RGBA", (W, SH))
    spearT = lambda x, y: (rnd(x + ox), rnd(y))
    behind = held and p["ang"] >= 45   # lowered for a thrust: the shaft runs along his far side, behind the habit
    if behind:
        for f in spear:
            img = tpart(img, f, spearT)
    for q in body:
        fn, *rest = q if isinstance(q, tuple) else (q,)
        img = tpart(img, fn, T, shade=rest[0] if rest else True)
    if c > 0.6:   # the head is gone from the heap: the hood lies empty, the mask in front of it
        pass
    img = tpart(img, mask, TM, shade=False)
    # spear in the fist: shaft, then the arm over it; let go: the spear lies in front of everything
    order = ([] if behind else [(f, spearT) for f in spear]) + [(f, T) for f in arm] if held else \
            ([(f, T) for f in arm] + [(f, spearT) for f in spear])
    marks_after = len(order)
    for fn, tt in order:
        img = tpart(img, fn, tt)

    m = TDraw(img, TM)
    # the mask: shadow down its far side, sad slanted eye holes, tear tracks of light, a thin mouth, the crack
    h = half
    m.line([(17 + h, 8 + h), (16 + h, 14 + h)], MASK_SH)
    m.line([(15 + h, 15 + h), (14 + h, 16 + h)], MASK_SH)
    m.rectangle([10 - h, 9, 11 - h, 10], OUT); m.point((12 - h, 9), OUT)
    m.rectangle([15 + h, 9 + h, 15 + h, 10 + h], OUT); m.point((14 + h, 9 + h), OUT)
    track = TEAL_MID if not p["tears_out"] else MASK_SH
    m.line([(11 - h, 11), (11 - h, 16)], track)
    m.line([(15 + h, 11 + h), (15 + h, 14 + h)], track)
    m.line([(12 - h, 14), (13 - h, 14)], MASK_SH)
    if p["crack"] == 0:
        m.line([(15, 6), (14, 8)], MASK_SH)
    elif p["crack"] == 1:
        m.line([(14, 5), (13, 8), (14, 11), (13, 14), (13, 17)], OUT)
    if not p["tears_out"]:
        m.point((10 - h, 11), TEAL_HI)
        t_ = p["tear"]
        m.point((11 - h, 11 + t_ * 2) if t_ < 3 else (11 - h, 18), TEAL_HI)
        g = p["glow"]
        if g:   # the tears light up from the eyes down
            m.line([(11 - h, 11), (11 - h, 11 + 2 * g)], TEAR_GLOW)
            m.line([(15 + h, 11 + h), (15 + h, 11 + h + g)], TEAL_HI)
            m.point((10 - h, 10), TEAL_HI)
            if g >= 2:
                m.point((12 - h, 10), TEAL_HI)
                m.point((14 + h, 10 + h), TEAL_HI)
    # the lit front edge of the habit below the cord, folds from the cord to the hem's notches
    d = TDraw(img, T)
    x0, y0 = M(9, 29)
    d.line([(x0, y0), (8 + hem // 2, 36)], HABIT_HI)
    for xa, xb in ((14, 15), (19, 18 + hem)):
        xx, yy = M(xa, 29)
        d.line([(xx, yy), (xb, 36)], HABIT_SH)
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img



# ---------------------------------------------------------------- 1-1 Hollow Crawler

# The Pit's lilac ash for the empty husk, the Pit's violet light in its eye and in the crack down its back.
HUSK = ramp("#b0a8c4", "#827a9a", "#58506e")
HUSK_FAR = ramp("#827a9a", "#615a78", "#403a54")
SPINE = ramp("#fff6e0", "#e3d6b8", "#a89878")
SPINE_FAR = ramp("#d8ccb0", "#b8aa8c", "#867860")
VIOLET_HI = hexc("#f0dcff")
VIOLET_MID = hexc("#b46bff")
VIOLET_SH = hexc("#7a35c8")
HUSK_HI = hexc("#b0a8c4")
CW, CH = 28, 17          # the still sprite; body column 14

CRAWLER_IDLE = dict(
    bob=0,               # body and head, px down
    dx=0,                # body and head, px sideways (- = forward, toward the hero)
    head=(0, 0),         # head offset from the body
    jaw=0,               # 0 shut .. 2 wide open
    eye=1,               # 0 out, 1 lit, 2 flaring
    # leg tips on the floor, near legs then far legs (front, middle, rear); knees bend up between hip and tip
    near=((3, 16), (13, 16), (25, 16)),
    far=((7, 16), (18, 16), (27, 16)),
    lift=(0, 0, 0, 0, 0, 0),   # px each tip is off the floor (near f/m/r, far f/m/r)
    flip=1.0,            # rolling over about its long axis: 1 upright .. 0 edge on .. -1 on its back (y mirrored)
    lift_y=0,            # the whole husk raised off the floor, px (tossed up as it dies)
    twitch=0,            # legs in the air on its back: 0 limp .. 1 drawn in
    alpha=1.0,
)


def crawler_frame(p=CRAWLER_IDLE, W=CW, ox=0):
    """A hollow husk of the Pit on six thin legs, low to the floor, one big violet eye in a blunt head, a crack of
    violet light down its back and four bone spines along it. Profile to the left: near legs over the body, far legs
    one tone darker behind it."""
    p = {**CRAWLER_IDLE, **p}
    b, dx = p["bob"], p["dx"]
    hx, hy = p["head"]
    floor = CH - 1
    sy = p["flip"]
    cy = 9.5
    # on its back the spines' tips touch the floor: the husk rests on them
    rest = floor - (cy + (1 - cy) * sy) if sy < 0 else 0

    def T(x, y):
        if sy != 1:
            y = cy + (y - cy) * sy + (rest if sy < 0 else 0)
        return (rnd(x + ox), rnd(y - p["lift_y"]))
    T.turns = sy != 1

    def B(x, y):   # the body
        return (x + dx, y + b)

    def H(x, y):   # the head
        return (x + dx + hx, y + b + hy)

    hips_near = [B(11, 11), B(15, 12), B(20, 11)]
    hips_far = [B(13, 10), B(17, 11), B(22, 10)]

    def leg(hip, tip, lift, col, front):
        tx, ty = tip[0], tip[1] - lift
        if sy < 0 and p["twitch"]:   # dead on its back: the legs draw in toward the belly
            k = p["twitch"]
            tx, ty = hip[0] + (tx - hip[0]) * (1 - 0.6 * k), hip[1] + (ty - hip[1]) * (1 - 0.6 * k)
        # the knee: up from the middle of hip-tip and out to the leg's side
        mx, my = (hip[0] + tx) / 2, (hip[1] + ty) / 2
        out = {0: -2, 1: -1, 2: 2}[front]
        knee = (mx + out, my - 2)

        def f(t):
            t.line([hip, knee], col)
            t.line([knee, (tx, ty)], col)
        return f

    legs_far = [leg(h, t, l, HUSK_FAR, i) for i, (h, t, l) in enumerate(zip(hips_far, p["far"], p["lift"][3:]))]
    legs_near = [leg(h, t, l, HUSK, i) for i, (h, t, l) in enumerate(zip(hips_near, p["near"], p["lift"][:3]))]

    def body(t):   # the husk: a low oval, its back rising behind the head
        t.poly([B(8, 7), B(12, 4), B(18, 3), B(23, 4), B(26, 6), B(27, 9), B(25, 11), B(20, 13), B(12, 13), B(8, 11)], HUSK)

    def spines(t):
        for x, y in ((13, 4), (17, 3), (21, 3), (24, 5)):
            t.poly([B(x - 1, y + 1), B(x + 1, y + 1), B(x + 2, y - 2)], SPINE)

    def head(t):   # a blunt head, the jaw under it
        t.ell(*H(1, 5), *H(10, 12), HUSK)

    def jaw(t):    # two mandibles opening downward
        j = p["jaw"]
        t.poly([H(2, 10), H(5, 11), H(1 - j, 13 + j), H(0 - j, 12 + j)], SPINE)

    parts = [(f, True, False) for f in legs_far] + [(body, not (p.get("hand_shade", True) and sy > 0), True), (spines, True, True), (jaw, True, True),
                                                    (head, True, True)] + [(f, True, False) for f in legs_near]
    img = Image.new("RGBA", (W, CH))
    for fn, sh, ol in parts:
        img = tpart(img, fn, T, shade=sh and ol, outline=True)

    m = TDraw(img, T)
    # the crack down its back with the light inside, plates of the husk
    if p.get("hand_shade", True) and sy > 0:   # light along the back, the belly in shadow (autoshade left it mostly dark)
        m.line([B(9, 8), B(12, 5), B(18, 4), B(23, 5), B(25, 7)], HUSK_HI)
        m.line([B(10, 11), B(13, 12), B(20, 12), B(24, 10)], RAMPS_SH(HUSK))
    # the crack down its back with the Pit's light inside
    m.line([B(13, 6), B(16, 5), B(19, 6), B(22, 5)], VIOLET_SH if not p["eye"] else VIOLET_MID)
    if p["eye"]:
        m.point(B(16, 5), VIOLET_HI)
    m.line([B(16, 9), B(15, 12)], RAMPS_SH(HUSK))
    m.line([B(21, 9), B(20, 12)], RAMPS_SH(HUSK))
    # the eye: big, round, violet, a white glint top-left
    e = p["eye"]
    ex, ey = H(4, 7)
    if e:
        m.rectangle([ex, ey, ex + 2, ey + 2], VIOLET_MID)
        m.point((ex, ey), VIOLET_HI)
        m.point((ex + 2, ey + 2), VIOLET_SH)
        if e >= 2:
            m.point((ex + 1, ey), VIOLET_HI)
            m.point((ex, ey + 1), VIOLET_HI)
    else:
        m.rectangle([ex, ey, ex + 2, ey + 2], OUT)
        m.point((ex + 1, ey + 1), RAMPS_SH(HUSK))
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


def RAMPS_SH(mid):
    from world import RAMPS
    return RAMPS[mid][2]


# ---------------------------------------------------------------- 1-1 Gloomling

IMP = ramp("#8a72b4", "#634e8a", "#40325e")
IMP_FAR = ramp("#634e8a", "#4a3a6a", "#2e2444")
EYE = hexc("#ff2b4e")
EYE_HI = hexc("#ffb0bc")
MOUTH = hexc("#2a1030")
GW, GH = 26, 24           # the still sprite; body column 13

GLOOM_IDLE = dict(
    bob=-1,                # head and body, px down
    dx=0,                  # head and body sideways (- = toward the hero)
    head=(0, 0),           # the head on the body
    near_elbow=(7, 14), near_hand=(3, 16), near_claw=0,    # claw angle, degrees (+ = swung forward/up)
    far_elbow=(17, 15), far_hand=(15, 17), far_claw=0,
    near_foot=(11, 21), far_foot=(16, 21),                  # where each foot's toes touch down
    tail=0,                # tail sway, px
    mouth=0,               # 0 grin, 1 open snarl
    lift_y=0,              # the whole imp off the floor (the leap)
    tuck=0,                # 0..1 legs drawn up under it in the air
    alpha=1.0,
)


def gloomling_frame(p=GLOOM_IDLE, W=GW, ox=0):
    """A horned imp of the Pit in profile to the left (the user's call: "пускай он смотрит в бок"): a big head with
    a short snout and one red eye, bone horns swept back, a long grin, a small hunched body, long arms ending in three bone claws, short bent
    legs and a tail with a barbed tip. Far arm and leg one tone darker behind the body."""
    p = {**GLOOM_IDLE, **p}
    b, dx = p["bob"], p["dx"]
    hx, hy = p["head"]
    ly = p["lift_y"]
    top = 0 if W == GW else 10   # animation frames: room above for the pounce

    def T(x, y):   # drawn 1 px right and 2 down from the layout below: room for the snout's tip and the horns
        return (rnd(x + 1 + ox), rnd(y + 2 + top - ly))

    def Bd(x, y):
        return (x + dx, y + b)

    def Hd(x, y):
        return (x + dx + hx, y + b + hy)

    def leg(hip, foot, col):
        fx, fy = foot
        k = p["tuck"]
        if k:   # drawn up under the body
            fx, fy = fx + (hip[0] - fx) * 0.3 * k, fy - (fy - hip[1]) * 0.6 * k
        knee = ((hip[0] + fx) / 2 - 2, (hip[1] + fy) / 2 + 0.5)   # knees forward

        def f(t):
            tube(t, [hip, knee], 1.6, 1.3, col, 12)
            tube(t, [knee, (fx + 1, fy - 1)], 1.2, 1.0, col, 10)
            t.poly([(fx + 1, fy - 2), (fx - 2, fy), (fx + 2, fy)], col)   # a clawed foot, toes forward
        return f

    def arm(sh, elbow, hand, claw, col, near):
        def f(t):
            tube(t, [sh, elbow], 1.7, 1.4, col, 12)
            tube(t, [elbow, hand], 1.4, 1.6, col, 12)
        def c(t):   # three curved bone claws from the hand, fanned, pointing down and forward
            a0 = math.radians(claw)
            for k, (da, ln) in enumerate(((-40, 3), (0, 3.5), (40, 3))):
                a = math.radians(da) + a0
                sx, sy = hand[0] - math.sin(a + 0.5) * 1.5, hand[1] + math.cos(a + 0.5) * 1.5
                ex, ey = hand[0] - math.sin(a + 0.5) * (1.5 + ln), hand[1] + math.cos(a + 0.5) * (1.5 + ln)
                t.line([(sx, sy), (ex, ey)], SPINE)
        return f, c

    def tail(t):
        w = p["tail"]
        pts = [Bd(16, 16), Bd(19, 15), (21 + dx + w, 12 + b), (22 + dx + w, 9 + b)]
        tube(t, pts, 1.4, 0.8, IMP, 16)

    def barb(t):
        x, y = 22 + dx + p["tail"], 9 + b
        t.poly([(x - 2, y), (x, y - 3), (x + 2, y), (x, y + 1)], hexc("#a8324a"))

    def body(t):   # hunched: the back rising behind the head, the belly round
        t.poly([Bd(8, 12), Bd(12, 10), Bd(16, 11), Bd(18, 14), Bd(17, 17), Bd(14, 18), Bd(10, 18), Bd(8, 16)], IMP)

    def head(t):   # in profile: a round skull, a short snout jutting forward to the left
        t.ell(*Hd(3, 3), *Hd(12, 12), IMP)
        t.poly([Hd(0, 8), Hd(4, 6), Hd(5, 12), Hd(1, 12), Hd(0, 11)], IMP)

    def horn(root, mid, tip, col):
        def f(t):
            tube(t, [Hd(*root), Hd(*mid), Hd(*tip)], 0.8, 0.2, col, 16)
        return f

    nsh, fsh = Bd(10, 12), Bd(15, 12)
    near_arm, near_claws = arm(nsh, Bd(*p["near_elbow"]), Bd(*p["near_hand"]), p["near_claw"], IMP, True)
    far_arm, far_claws = arm(fsh, Bd(*p["far_elbow"]), Bd(*p["far_hand"]), p["far_claw"], IMP_FAR, False)
    hip_n, hip_f = Bd(11, 17), Bd(15, 17)
    parts = [(far_claws, False), far_arm, leg(hip_f, p["far_foot"], IMP_FAR), tail, barb, body,
             leg(hip_n, p["near_foot"], IMP), horn((10, 5), (13, 3), (16, 3), SPINE_FAR), head,
             horn((6, 4), (7, 0), (10, -2), SPINE), near_arm, (near_claws, False)]
    img = Image.new("RGBA", (W, GH + top))
    for q in parts:
        fn, sh = q if isinstance(q, tuple) else (q, True)
        img = tpart(img, fn, T, shade=sh)

    m = TDraw(img, T)
    # the face in profile: one angry red eye under a brow sloping down to the snout, a nostril, a long grin
    # with bone teeth along the snout (or a snarl, the jaw dropped)
    ex, ey = Hd(0, 0)
    m.rectangle([4 + ex, 7 + ey, 5 + ex, 8 + ey], EYE)
    m.point((4 + ex, 7 + ey), EYE_HI)
    m.line([(3 + ex, 6 + ey), (6 + ex, 6 + ey)], OUT)
    m.point((7 + ex, 5 + ey), OUT)
    m.point((1 + ex, 9 + ey), OUT)
    # the mouth in profile: a short slit from the snout's tip back to its corner under the eye, a fang hanging over
    # the lip at the front; snarling, the jaw drops in a wedge with a fang top and bottom
    if p["mouth"]:
        m.line([(0 + ex, 10 + ey), (4 + ex, 10 + ey)], MOUTH)
        m.line([(0 + ex, 11 + ey), (4 + ex, 11 + ey)], MOUTH)
        m.point((0 + ex, 12 + ey), MOUTH)
        m.point((1 + ex, 10 + ey), SPINE); m.point((1 + ex, 12 + ey), SPINE)
    else:
        m.line([(0 + ex, 10 + ey), (3 + ex, 10 + ey), (4 + ex, 11 + ey)], MOUTH)
        m.point((1 + ex, 11 + ey), SPINE)
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-1 Chainbound Ghoul

GHOUL = ramp("#b4aec0", "#868098", "#5a5470")
GHOUL_FAR = ramp("#868098", "#666078", "#443e56")
RAG = ramp("#7a6a5a", "#544638", "#352a20")
CHAIN = ramp("#c6cad6", "#8a8e9c", "#5a5d6c")
HW, HH = 28, 36           # the still sprite; body column 14

GHOUL_IDLE = dict(
    bob=0, dx=0, head=(0, 0),
    near_elbow=(13, 20), near_hand=(13, 25),      # by his side; the chain hangs from the near wrist's shackle
    far_elbow=(18, 20), far_hand=(17, 25),
    near_foot=(11, 35), far_foot=(17, 35),
    chain=None,            # chain points from the wrist to the manacle at its end; None: hanging, lying on the floor
    sway=0,                # the hanging chain's swing, px
    drag=0,                # the lying chain pulled along behind him, px
    jaw=0,                 # 0 shut, 1 hanging open
    alpha=1.0,
)


def ghoul_chain_rest(hand, sway=0, drag=0):
    """He drags it behind him (the user's call): down from the shackle by his side, then along the floor behind
    him, the manacle at its end. sway: the hanging part swinging, px; drag: the lying part pulled along, px."""
    x, y = hand
    return [(x, y + 2), (x + 1 + sway, 31), (x + 3, 35), (x + 7 + drag, 35), (x + 12 + drag, 35)]


def ghoul_frame(p=GHOUL_IDLE, W=HW, ox=0):
    """A gaunt prisoner of the Pit in profile to the left: a bare skull of a head pushed forward on a long neck, one
    violet eye in a sunken socket, a jaw hanging slack; ribs under ash-lilac skin, a rag at the hips, thin legs; iron
    shackles on both wrists, and a chain from the near one that he swings, ending in a heavy open manacle."""
    p = {**GHOUL_IDLE, **p}
    b, dx = p["bob"], p["dx"]
    hx, hy = p["head"]
    top = 0 if W == HW else 6

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def Bd(x, y):
        return (x + dx, y + b)

    def Hd(x, y):
        return (x + dx + hx, y + b + hy)

    def leg(hip, foot, col):
        fx, fy = foot
        knee = ((hip[0] + fx) / 2 - 1.5, (hip[1] + fy) / 2)

        def f(t):
            tube(t, [hip, knee], 1.5, 1.2, col, 12)
            tube(t, [knee, (fx + 1, fy - 1)], 1.2, 1.0, col, 12)
            t.poly([(fx + 2, fy - 2), (fx - 2, fy), (fx + 2, fy)], col)   # a bare foot, toes forward
        return f

    def arm(sh, elbow, hand, col):
        def f(t):
            tube(t, [sh, elbow], 1.5, 1.2, col, 12)
            tube(t, [elbow, hand], 1.2, 1.2, col, 12)
        return f

    def shackle(hand, col):
        def f(t):   # an iron cuff round the wrist, a little back from the hand
            t.ell(hand[0] - 2, hand[1] - 3, hand[0] + 1, hand[1] - 0, col)
        return f

    def torso(t):   # a hunched ribcage, the spine's knuckles along the back
        t.poly([Bd(11, 14), Bd(15, 12), Bd(19, 14), Bd(20, 20), Bd(18, 25), Bd(13, 25), Bd(11, 20)], GHOUL)

    def rag(t):
        t.poly([Bd(11, 24), Bd(20, 24), Bd(21, 29), Bd(18, 28), Bd(16, 30), Bd(14, 28), Bd(11, 29)], RAG)

    def neck(t):
        tube(t, [Bd(13, 14), Hd(10, 11)], 1.4, 1.2, GHOUL, 10)

    def head(t):   # a long bare skull, the brow over a deep socket, the cheekbone, the jaw jutting forward
        t.ell(*Hd(5, 3), *Hd(14, 11), GHOUL)
        t.poly([Hd(4, 7), Hd(8, 7), Hd(9, 12), Hd(5, 12)], GHOUL)

    def jaw(t):
        j = p["jaw"]
        t.poly([Hd(4, 11), Hd(9, 11), Hd(9, 13 + j), Hd(5, 13 + j)], GHOUL)

    def chain(t):
        pts = p["chain"] or ghoul_chain_rest(Bd(*p["near_hand"]), p["sway"], p["drag"])
        ln = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        for k, (x, y) in enumerate(along(pts, max(4, int(ln / 2.2)))):
            if k % 2:
                t.rect(rnd(x), rnd(y) - 1, rnd(x), rnd(y), CHAIN)
            else:
                t.rect(rnd(x) - 1, rnd(y), rnd(x), rnd(y), CHAIN)
        ex, ey = pts[-1]
        t.ell(ex - 2, ey - 3, ex + 1, ey, CHAIN)   # the open manacle at the end

    nsh, fsh = Bd(13, 15), Bd(17, 15)
    nh, fh = Bd(*p["near_hand"]), Bd(*p["far_hand"])
    parts = [arm(fsh, Bd(*p["far_elbow"]), fh, GHOUL_FAR), shackle(fh, IRON),
             leg(Bd(17, 27), p["far_foot"], GHOUL_FAR), leg(Bd(13, 27), p["near_foot"], GHOUL),
             torso, rag, neck, head, jaw, (chain, False), arm(nsh, Bd(*p["near_elbow"]), nh, GHOUL), shackle(nh, IRON)]
    img = Image.new("RGBA", (W, HH + top))
    for q in parts:
        fn, sh = q if isinstance(q, tuple) else (q, True)
        img = tpart(img, fn, T, shade=sh)

    m = TDraw(img, T)
    ex, ey = Hd(0, 0)
    # ribs, spine knuckles
    for y in (16, 19, 22):
        m.line([Bd(12, y), Bd(17, y - 1)], RAMPS_SH(GHOUL))
    for x, y in ((16, 12), (19, 14), (20, 18)):
        m.point(Bd(x, y), RAMPS_SH(GHOUL))
    # the face: a deep socket with the violet eye, a brow over it, the nose hole, teeth in the slack jaw
    m.rectangle([6 + ex, 6 + ey, 8 + ex, 8 + ey], OUT)
    m.point((7 + ex, 7 + ey), VIOLET_MID)
    m.point((6 + ex, 7 + ey), VIOLET_HI)
    m.line([(5 + ex, 5 + ey), (9 + ex, 5 + ey)], RAMPS_SH(GHOUL))
    m.point((4 + ex, 9 + ey), OUT)
    m.line([(5 + ex, 11 + ey + p["jaw"]), (8 + ex, 11 + ey + p["jaw"])], OUT)
    m.point((6 + ex, 11 + ey), SPINE[0] if isinstance(SPINE, tuple) else SPINE)
    m.line([(11 + ex, 8 + ey), (12 + ex, 10 + ey)], RAMPS_SH(GHOUL))   # the cheek's hollow
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-1 Despair Wisp

FLAME = ramp("#d8a8ff", "#a060f0", "#6a2cb8")
FLAME_CORE = hexc("#f0dcff")
FLAME_IN = hexc("#c890ff")
MASK = ramp("#fff6e0", "#e3d6b8", "#a89878")
WW, WH = 22, 28           # the still sprite; body column 10

WISP_IDLE = dict(
    dx=0, dy=0,            # the whole wisp
    phase=0,               # flicker of the tongues, 0..5
    lean=0,                # tongues blown back (+ = to the right, as it flies left)
    squash=0.0,            # 0..1 pressed flat (hit, death)
    swell=0.0,             # 0..1 blown up (before a volley)
    mouth=0,               # 0 shut, 1 open, 2 wide
    eye=1,                 # 0 slit, 1 open, 2 wide
    burst=0,               # death: 0 none, 1 burst into sparks, 2 sparks fading
    alpha=1.0,
)


def wisp_frame(p=WISP_IDLE, W=WW, ox=0):
    """A violet flame of the Pit in profile to the left: a round body of fire, three tongues rising up and back,
    a bone mask on its front with one hollow eye and a mouth. The tongues flicker by `phase`."""
    p = {**WISP_IDLE, **p}
    top = 0 if W == WW else 6
    sq, sw = p["squash"], p["swell"]
    cx, cy = 10 + p["dx"], 19 + p["dy"]
    k = 1 + 0.25 * sw

    def T(x, y):   # squash and swell about the body's centre
        x = cx + (x - cx) * k * (1 + 0.3 * sq)
        y = cy + (y - cy) * k * (1 - 0.45 * sq)
        return (rnd(x + ox), rnd(y + top))
    T.turns = True

    ph, ln = p["phase"], p["lean"]

    def flame(t):
        t.ell(cx - 7, cy - 6, cx + 6, cy + 7, FLAME)
        # tongues: curved, narrowing to a point, each its own height and sway (a row of equal spikes reads as bad fire)
        for i, (bx, h, r) in enumerate(((-3, 8, 3.0), (1, 11, 3.4), (5, 6, 2.4))):
            a = ph * math.tau / 6   # one full flicker over 6 frames, so the loop has no jump
            hh = h + 1.6 * math.sin(a + i * 2.1)
            s = math.sin(a + i * 1.7)
            base = (cx + bx, cy - 2)
            mid = (cx + bx + 0.5 + ln * 0.4 + s, cy - 2 - hh * 0.55)
            tip = (cx + bx + 2 + ln + i * 0.5 - s, cy - 2 - hh)
            tube(t, [base, mid, tip], r, 0.3, FLAME, 20)
        # wisps trailing under and behind it
        t.poly([(cx + 2, cy + 5), (cx + 6, cy + 4), (cx + 8 + ln, cy + 8 + (ph % 2))], FLAME)

    def mask(t):   # a bone mask in profile: brow, a small nose, the chin
        t.poly([(cx - 7, cy - 3), (cx - 3, cy - 4), (cx - 2, cy - 1), (cx - 2, cy + 3), (cx - 4, cy + 5),
                (cx - 6, cy + 4), (cx - 7, cy + 2), (cx - 8, cy + 1), (cx - 7, cy)], MASK)

    img = Image.new("RGBA", (W, WH + top))
    if p["burst"] < 1:
        img = tpart(img, flame, T)
        m = TDraw(img, T)
        # the fire's bright core and an inner tongue
        m.rectangle([cx - 2, cy - 1, cx + 3, cy + 3], FLAME_IN)
        m.line([(cx + 1, cy - 2), (cx + 2 + ln // 2, cy - 7 - (ph % 3))], FLAME_IN)
        m.point((cx + 1, cy + 1), FLAME_CORE)
        img = tpart(img, mask, T, shade=False)
        m = TDraw(img, T)
        m.line([(cx - 2, cy - 1), (cx - 2, cy + 2)], RAMPS_SH(MASK))   # shadow down the mask's back edge
        e = p["eye"]
        m.rectangle([cx - 6, cy - 1 - (e == 2), cx - 5, cy - 1 + (e > 0)], OUT)   # the hollow eye
        m.point((cx - 5, cy - 2), RAMPS_SH(MASK))                                    # the brow over it
        mo = p["mouth"]
        if mo:
            m.rectangle([cx - 7, cy + 2, cx - 6, cy + 2 + mo], OUT)
        else:
            m.line([(cx - 7, cy + 2), (cx - 5, cy + 2)], OUT)
    else:   # burst into sparks flying out from where it was, then fading
        rng = random.Random(7)
        d = ImageDraw.Draw(img)
        r = 6 if p["burst"] == 1 else 10
        for i in range(18):
            a = rng.uniform(0, math.tau)
            rr = r * rng.uniform(0.5, 1.0)
            x, y = cx + math.cos(a) * rr + ox, cy + math.sin(a) * rr + top - (0 if p["burst"] == 1 else 2)
            col = (FLAME_CORE if i % 4 == 0 else FLAME_IN if i % 2 else hexc("#a060f0"))
            d.point((rnd(x), rnd(y)), fill=col)
            if p["burst"] == 1 and i % 3 == 0:
                d.point((rnd(x) + 1, rnd(y)), fill=col)
        if p["burst"] == 1:   # the mask falls away, cracked
            d.rectangle([cx - 8 + ox, cy + 4 + top, cx - 4 + ox, cy + 7 + top], fill=MASK)
            d.line([(cx - 6 + ox, cy + 4 + top), (cx - 6 + ox, cy + 7 + top)], fill=OUT)
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-1 Abyssal Hulk

STONE_H = ramp("#a69cba", "#776e90", "#4c4562")      # the Pit's lilac stone, mid tones
STONE_FAR = ramp("#776e90", "#5a526f", "#3a344c")
PLATE = ramp("#8c84a0", "#655d7c", "#433d56")
KW, KH = 46, 40           # the still sprite; body column 24

HULK_IDLE = dict(
    bob=0, dx=0, head=(0, 0),
    near_elbow=(17, 25), near_fist=(14, 31),        # hanging by its hips (the user: arms too long on the floor)
    far_elbow=(33, 23), far_fist=(31, 30),
    near_foot=(21, 39), far_foot=(31, 39),
    glow=1,               # the light in the cracks: 0 dim, 1 lit, 2 blazing
    jaw=1,                # the maw: 0 shut .. 2 roaring
    dust=0,               # fists hitting the floor: 0 none, 1 burst of chips, 2 settling
    alpha=1.0,
)


def hulk_frame(p=HULK_IDLE, W=KW, ox=0):
    """A hulk of the Pit's stone and flesh in profile to the left: a high hump of a back with stone plates on it, a
    small head sunk low and forward between the shoulders with one violet eye and a heavy jaw, a huge near arm on its
    knuckles, short thick legs, cracks of violet light across the body. Far arm and leg one tone darker."""
    p = {**HULK_IDLE, **p}
    b, dx = p["bob"], p["dx"]
    hx, hy = p["head"]
    top = 0 if W == KW else 14

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def Bd(x, y):
        return (x + dx, y + b)

    def Hd(x, y):
        return (x + dx + hx, y + b + hy)

    def slab(t, a, b_, w0, w1, col):
        """A straight stone segment from a to b_, w0 thick at a and w1 at b_: a quad, no rounding."""
        (ax, ay), (bx, by) = a, b_
        L = math.dist(a, b_) or 1
        nx, ny = -(by - ay) / L, (bx - ax) / L
        t.poly([(ax + nx * w0, ay + ny * w0), (bx + nx * w1, by + ny * w1),
                (bx - nx * w1, by - ny * w1), (ax - nx * w0, ay - ny * w0)], col)

    def block(t, cx_, cy_, hw, hh, col, cut=2):
        """A boulder: a rectangle with its corners cut off."""
        t.poly([(cx_ - hw + cut, cy_ - hh), (cx_ + hw - cut, cy_ - hh), (cx_ + hw, cy_ - hh + cut), (cx_ + hw, cy_ + hh - cut),
                (cx_ + hw - cut, cy_ + hh), (cx_ - hw + cut, cy_ + hh), (cx_ - hw, cy_ + hh - cut), (cx_ - hw, cy_ - hh + cut)], col)

    def leg(hip, foot, col):
        def f(t):
            fx, fy = foot
            slab(t, hip, (fx + 1, fy - 3), 3.5, 3.0, col)
            t.poly([(fx - 4, fy), (fx + 4, fy), (fx + 4, fy - 4), (fx - 2, fy - 4)], col)   # a flat block of a foot
        return f

    def arm(sh, elbow, fist, col, r=3.6):
        def f(t):   # upper arm and forearm as two stone slabs, a block at the elbow, a boulder capping the shoulder
            slab(t, sh, elbow, r, r - 0.6, col)
            slab(t, elbow, fist, r - 0.6, r - 0.2, col)
            block(t, elbow[0], elbow[1], r - 0.8, r - 0.8, col, 1)
            # the shoulder: one hewn cap over the joint, turned to the arm's slope, its lower edge over the upper arm
            ax, ay = elbow[0] - sh[0], elbow[1] - sh[1]
            L = math.hypot(ax, ay) or 1
            ux, uy = ax / L, ay / L            # down the arm
            vx, vy = -uy, ux                   # across it
            c0 = (sh[0] - ux * 1.5, sh[1] - uy * 1.5)
            pts = [(-5, -2), (-3, -4), (3, -4), (5, -2), (5, 2), (3, 4), (-3, 4), (-5, 2)]   # along, across
            t.poly([(c0[0] + ux * a_ * 1.0 + vx * b_ * 1.25, c0[1] + uy * a_ * 1.0 + vy * b_ * 1.25) for a_, b_ in pts], col)
        def g(t):   # a fist like a hewn boulder
            block(t, fist[0], fist[1], 4, 4, col, 2)
        return f, g

    def body(t):   # the hump in flat faces: low in front where the head sinks, a stepped ridge over the shoulders
        t.poly([Bd(12, 16), Bd(15, 10), Bd(21, 6), Bd(30, 4), Bd(36, 6), Bd(40, 13), Bd(40, 25), Bd(35, 32),
                Bd(20, 32), Bd(14, 26)], STONE_H)

    def plates(t):   # stone plates along the hump
        for x, y, w, h in ((21, 6, 5, 5), (28, 4, 6, 6), (35, 7, 4, 4)):   # sharp shards of stone, leaning back
            t.poly([Bd(x - w // 2, y + 2), Bd(x + 1, y - h), Bd(x + w // 2 + 1, y + 2)], PLATE)

    def head(t):   # a block of a head, sunk between the shoulders, a flat brow, the jaw jutting forward under it
        # a heavy brow ridge jutting over the face, sloping down to the front
        t.poly([Hd(3, 9), Hd(7, 5), Hd(13, 5), Hd(14, 9), Hd(14, 14), Hd(11, 15), Hd(5, 13), Hd(4, 11)], STONE_H)

    def jaw(t):
        j = p["jaw"]
        t.poly([Hd(2, 14 + j), Hd(11, 14), Hd(11, 18 + j), Hd(3, 18 + j)], STONE_H)

    nf, nfist = arm(Bd(21, 17), Bd(*p["near_elbow"]), Bd(*p["near_fist"]), STONE_H, 4.0)
    ff, ffist = arm(Bd(31, 15), Bd(*p["far_elbow"]), Bd(*p["far_fist"]), STONE_FAR)
    parts = [ff, ffist, leg(Bd(31, 31), p["far_foot"], STONE_FAR), body, plates,
             leg(Bd(23, 31), p["near_foot"], STONE_H), jaw, head, nf, nfist]
    img = Image.new("RGBA", (W, KH + top))
    for fn in parts:
        img = tpart(img, fn, T)

    m = TDraw(img, T)
    g = p["glow"]
    lit = [VIOLET_SH, VIOLET_MID, VIOLET_HI][g]
    core = [VIOLET_SH, VIOLET_HI, FLAME_CORE][g]
    # cracks of the Pit's light across the hump and the chest
    for pts in ([(26, 9), (28, 14), (26, 19), (28, 24)], [(34, 12), (32, 17), (35, 22)], [(33, 25), (36, 29)]):
        m.line([Bd(x, y) for x, y in pts], lit)
        m.point(Bd(*pts[1]), core)
    m.line([Bd(16, 27), Bd(15, 29)], lit)                       # a crack on the near arm
    # the face: a deep brow, the violet eye under it, teeth in the underbite
    ex, ey = Hd(0, 0)
    # the face: a scowling brow slanting down to the snout, a narrow glaring eye under it, a maw lit from inside,
    # tusks jutting up from the jaw
    j = p["jaw"]
    m.line([(10 + ex, 7 + ey), (4 + ex, 10 + ey)], OUT)
    m.line([(10 + ex, 8 + ey), (5 + ex, 10 + ey)], OUT)
    m.line([(6 + ex, 11 + ey), (8 + ex, 11 + ey)], lit)
    m.point((6 + ex, 11 + ey), core)
    if j:
        m.rectangle([3 + ex, 13 + ey, 10 + ex, 13 + ey + j], hexc("#2a1040"))
        m.line([(5 + ex, 13 + ey + j), (9 + ex, 13 + ey + j)], VIOLET_SH)
    for tx in (3, 8):   # short tusks up from the jaw, over the lip
        m.line([(tx + ex, 13 + ey + j), (tx + ex, 12 + ey + j)], SPINE)
    if p["dust"]:   # stone chips and the Pit's sparks thrown up where a fist hit the floor
        d_ = p["dust"]
        for fist in (Bd(*p["near_fist"]), Bd(*p["far_fist"])):
            if fist[1] < 33:
                continue
            for k, (ox_, oy_) in enumerate(((-6, -3), (-4, -6), (5, -4), (3, -7), (-8, -1), (7, -1))):
                y_ = 38 + (oy_ if d_ == 1 else oy_ // 2 + 1)
                m.point((fist[0] + ox_ * (1 if d_ == 1 else 1.3), y_), PLATE if k % 3 else VIOLET_MID)
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-2 Tear Leech

LEECH = ramp("#86b4b0", "#527e84", "#304e58")
LEECH_BELLY = ramp("#b4d4c4", "#86aaa0", "#5c7c78")
LW, LH = 30, 16           # the still sprite; body column 15

LEECH_IDLE = dict(
    arch=6,               # how high the middle of the body rises, px
    reach=0,              # the head stretched forward, px
    head=(0, 0),          # the sucker's lift
    mouth=1,              # 0 shut, 1 open, 2 gaping
    tail=0,               # tail end shift, px (+ = back)
    sink=0,               # px under the floor (slipping into a puddle), cut at the floor line
    glow=1,               # the tear spots: 0 out, 1 lit, 2 bright
    alpha=1.0,
)


def leech_frame(p=LEECH_IDLE, W=LW, ox=0):
    """A leech of the lake of tears in profile to the left: a soft ringed body raised in an arch, the round sucker of a
    mouth at the front with a ring of small teeth, teal spots like tears down its back, a wet shine along the top."""
    p = {**LEECH_IDLE, **p}
    top = 0 if W == LW else 10
    floor = LH - 1
    a, r, t_ = p["arch"], p["reach"], p["tail"]
    hx, hy = p["head"]
    sk = p["sink"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top + sk))

    # tail sucker and head on the floor, the middle raised: the inchworm arch of a crawling leech
    spine = [(27 + t_, 13), (23, 12.5 - a * 0.3), (18, 12.5 - a * 0.9), (13 - r * 0.4, 12.5 - a), (8 - r * 0.8 + hx, 12.5 - a * 0.5 + hy),
             (4 - r + hx, 12 + hy)]
    radii = [2.2, 2.8, 3.0, 2.8, 2.4, 2.4]

    def body(t):   # one soft volume: discs along the spine, the girth from the profile above
        pts = along(spine, 40)
        n = len(pts)
        for i, (x, y) in enumerate(pts):
            f = i / (n - 1) * (len(radii) - 1)
            k = int(f)
            rr = radii[k] + (radii[min(k + 1, len(radii) - 1)] - radii[k]) * (f - k)
            t.ell(x - rr, y - rr, x + rr, y + rr, LEECH)

    def sucker(t):   # the round mouth at the front, a little wider than the neck
        x, y = spine[-1]
        t.ell(x - 3, y - 2.6, x + 2, y + 2.6, LEECH)

    img = Image.new("RGBA", (W, LH + top))
    img = tpart(img, body, T)
    img = tpart(img, sucker, T)
    m = TDraw(img, T)
    # ring creases across the body, the belly's paler edge, the wet shine along the top
    for x, y in along(spine[:-1], 5)[1:]:   # a few ring creases on the lower half only
        m.line([(x, y), (x + 1, y + 2)], RAMPS_SH(LEECH))
    for x, y in along(spine[1:-1], 6):
        m.point((x, y + 2), LEECH_BELLY)
    for x, y in along(spine[1:-1], 5)[:-1]:
        m.point((x, y - 3), RAMPS[LEECH][0])
    # tears of light down its back
    g = p["glow"]
    if g:
        for x, y in along(spine[1:-1], 4):
            m.point((x + 1, y - 1), TEAL_HI if g == 2 else TEAL_MID)
            if g == 2:
                m.point((x + 1, y), TEAL_MID)
    # the sucker: a dark round mouth with a ring of teeth
    x, y = spine[-1]
    mo = p["mouth"]
    if mo:
        rr = 1 if mo == 1 else 2
        m.rectangle([x - 2, y - rr, x - 1, y + rr], OUT)
        for dy in range(-rr, rr + 1, 2):
            m.point((x - 3, y + dy), SPINE)
    else:
        m.line([(x - 3, y), (x - 1, y)], OUT)
    if sk:   # slipping into a puddle: nothing shows under the floor line; a ring of water round it
        a_ = np.array(img)
        a_[top + floor + 1:, :, 3] = 0
        img = Image.fromarray(a_)
        d = ImageDraw.Draw(img)
        d.line([(ox + 2, top + floor), (ox + 28, top + floor)], fill=TEAL_MID)
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-2 Murmur Moth

MOTH = ramp("#f4f0e8", "#d4cec2", "#9a9286")        # pale fuzzy body
WING = ramp("#c4e4dc", "#8cbcb8", "#56868a")        # pale teal wings, the lake's colour
WING_FAR = ramp("#8cbcb8", "#6a9a9c", "#426a70")
FACE = hexc("#eae4d8")
MW, MH = 28, 27           # the still sprite; body column 14

MOTH_IDLE = dict(
    dx=0, dy=0,
    flap=-10,             # wing angle, degrees: about -10 raised high .. 110 swept down
    swell=0.0,            # body puffed (before the dust volley)
    curl=0,               # proboscis: 0 curled, 1 out
    eye=1,                # the eye's glow: 0 out, 1 lit, 2 bright
    alpha=1.0,
)


def moth_frame(p=MOTH_IDLE, W=MW, ox=0):
    """A pale moth of the weeping caves in profile to the left: a fuzzy body, a small head with one dark teal eye and
    feathered antennae, big pale-teal wings; on the near forewing a weeping face (two eye-spots, tears of light
    under them), turned with the wing. The wings beat by `flap`, each drawn in its own frame and turned about its root
    before it is drawn."""
    p = {**MOTH_IDLE, **p}
    top = 0 if W == MW else 8
    dx, dy = p["dx"], p["dy"]
    sw = p["swell"]

    def T(x, y):
        return (rnd(x + ox + dx), rnd(y + top + dy))

    root = (15, 14)

    def wingT(angle, off=(0, 0)):
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)

        def f(x, y):   # wing-local (x back, y up as negative) turned about the root
            xr, yr = x * ca - y * sa, x * sa + y * ca
            return (rnd(root[0] + off[0] + xr + ox + dx), rnd(root[1] + off[1] + yr + top + dy))
        f.turns = True
        return f

    # a moth's long forewing swept back from the root (local x back, -y up), a short round hindwing under it
    FORE = [(0, 0), (1, -4), (6, -8), (12, -9), (13, -6), (9, -2), (4, 1)]
    HIND = [(1, 1), (4, -2), (9, -2), (10, 1), (6, 3)]

    def wing(shape, col):
        def f(t):
            t.poly(shape, col)
        return f

    def body(t):   # thorax, a ringed abdomen hanging back and down, fuzz
        k = 1 + 0.2 * sw
        t.ell(15 - 3.5 * k, 16 - 3.5 * k, 15 + 3.5 * k, 16 + 3 * k, MOTH)
        tube(t, [(17, 17), (20, 20), (22, 23)], 2.6 * k, 1.4, MOTH, 14)

    def head(t):
        t.ell(8, 13, 12, 17, MOTH)

    def antennae(t):   # feathered: a stem with short barbs, curving up and forward
        for base, tip in (((10, 13), (6, 8)), ((11, 13), (9, 7))):
            t.line([base, tip], RAMPS[MOTH][1])
            for k in (0.5, 0.8):
                x = base[0] + (tip[0] - base[0]) * k
                y = base[1] + (tip[1] - base[1]) * k
                t.px(rnd(x) - 1, rnd(y), RAMPS[MOTH][1])

    def legs(t):
        for x in (12, 14, 16):
            t.line([(x, 18), (x - 1, 21), (x - 2, 22)], RAMPS[MOTH][2])

    a = p["flap"]
    img = Image.new("RGBA", (W, MH + top))
    img = tpart(img, wing(HIND, WING_FAR), wingT(a - 20, (1, 1)))
    img = tpart(img, wing(FORE, WING_FAR), wingT(a - 12, (1, 0)))
    img = tpart(img, legs, T, shade=False, outline=False)
    img = tpart(img, body, T)
    img = tpart(img, head, T)
    img = tpart(img, antennae, T, shade=False, outline=False)
    img = tpart(img, wing(HIND, WING), wingT(a + 8, (0, 1)))
    img = tpart(img, wing(FORE, WING), wingT(a))

    # the weeping face on the near forewing, turned with it
    wm = TDraw(img, wingT(a))
    wm.rectangle([6, -7, 10, -4], FACE)                     # a small pale mask-like pattern
    wm.point((7, -6), OUT); wm.point((9, -6), OUT)          # its eye-spots
    wm.point((7, -5), TEAL_HI); wm.point((9, -5), TEAL_MID) # tears under them
    wm.line([(1, -1), (11, -7)], RAMPS[WING][2])            # a vein
    m = TDraw(img, T)
    # the eye, fuzz on the thorax, rings on the abdomen, the proboscis
    e = p["eye"]
    m.rectangle([8, 14, 9, 15], [OUT, TEAL_MID, TEAL_HI][e])
    if e:
        m.point((8, 14), TEAL_HI if e == 1 else FLAME_CORE)
    for x, y in ((19, 19), (21, 21)):
        m.line([(x - 1, y + 1), (x + 1, y - 1)], RAMPS[MOTH][2])
    if p["curl"]:
        m.line([(8, 17), (6, 19), (5, 20)], RAMPS[MOTH][2])
    else:
        m.point((8, 17), RAMPS[MOTH][2]); m.point((7, 18), RAMPS[MOTH][2])
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-2 Drowned Mourner

DROWN = ramp("#b0d0c4", "#80a8a0", "#56787a")       # drowned skin, green-teal (not the Mother's pale)
GOWN = ramp("#5c6888", "#3e4864", "#272e44")        # the soaked mourning gown
VEIL = ramp("#9aaabd", "#74849a", "#4e5c72")
HAIR_W = ramp("#3a4a52", "#232e36", "#141c22")      # wet black hair
DW, DH = 28, 36           # the still sprite; body column 14

MOURNER_IDLE = dict(
    bob=0, lean=0,                      # head and shoulders: down, forward (- = toward the hero)
    near_elbow=(9, 20), near_hand=(5, 23),
    far_elbow=(18, 20), far_hand=(16, 24),
    hem=0,                              # hem ripple, px
    mouth=1,                            # 0 shut, 1 parted, 2 wailing
    veil=0,                             # the veil blown back, px
    wail=0,                             # 0..2: the light of the wail in her throat
    drip=0,                             # 0..3: drops running off her
    alpha=1.0,
)


def mourner_frame(p=MOURNER_IDLE, W=DW, ox=0):
    """A drowned mourner of the weeping lake in profile to the left: green-teal drowned skin, wet black hair hanging
    in strands over the face, a grey-blue mourning veil down her back, a soaked dark gown clinging to her and dragging
    a ragged hem, long thin arms reaching forward with clawed fingers. She glides: no feet show."""
    p = {**MOURNER_IDLE, **p}
    top = 0 if W == DW else 6
    b, lx, hm, vl = p["bob"], p["lean"], p["hem"], p["veil"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):   # head and shoulders
        return (x + lx, y + b)

    def arm(sh, elbow, hand, col):
        def f(t):
            tube(t, [sh, elbow], 1.4, 1.1, col, 12)
            tube(t, [elbow, hand], 1.1, 1.0, col, 12)
            hx, hy = hand   # long fingers hooked down and forward
            t.poly([(hx + 1, hy - 1), (hx - 3, hy), (hx - 3, hy + 2), (hx + 1, hy + 1)], col)
        return f

    def claws(hand):
        def f(t):
            hx, hy = hand
            for k in range(2):
                t.line([(hx - 3, hy + 1 + k), (hx - 4, hy + 2 + k)], SPINE)
        return f

    def veil_back(t):   # falling from the crown down her back to the waist, the far side
        t.poly([U(13, 4), U(19, 5), (22 + vl, 16 + b), (23 + vl, 26), (19 + vl, 24), (16, 14 + b)], RAMPS[VEIL][2])

    def gown(t):   # narrow at the shoulders, clinging, widening to a ragged hem on the floor
        t.poly([U(10, 13), U(17, 13), (18 + lx // 2, 21 + b), (21 + hm, 35), (18 + hm, 34), (15, 35), (12, 34),
                (9 - hm // 2, 35), (7 - hm // 2, 34), (9 + lx // 2, 22 + b)], GOWN)

    def neck(t):
        tube(t, [U(13, 13), U(11, 10)], 1.3, 1.2, DROWN, 8)

    def head(t):   # a narrow drowned face in profile: brow, nose, open mouth, chin
        t.poly([U(6, 4), U(9, 2), U(13, 2), U(15, 6), U(14, 11), U(11, 13), U(8, 12), U(6, 10), U(5, 8), U(6, 7)], DROWN)

    def veil(t):   # over the crown, framing the face, the near edge
        t.poly([U(9, 2), U(12, 0), U(16, 1), U(18, 5), U(19, 12), U(16, 12), U(14, 6), U(12, 3), U(10, 3)], VEIL)

    def hair(t):   # wet strands hanging forward from under the veil over the cheek and down past the chin
        t.line([U(10, 3), U(8, 5)], HAIR_W)                  # one strand over the brow
        for x0, x1, y1 in ((13, 13, 15), (14, 15, 16)):          # the rest down behind the cheek
            t.line([U(x0, 4), U(x1, y1)], HAIR_W)

    nh, fh = (p["near_hand"][0] + lx, p["near_hand"][1] + b), (p["far_hand"][0] + lx, p["far_hand"][1] + b)
    ne, fe = (p["near_elbow"][0] + lx, p["near_elbow"][1] + b), (p["far_elbow"][0] + lx, p["far_elbow"][1] + b)
    parts = [(veil_back, True), (arm(U(15, 14), fe, fh, RAMPS[DROWN][2]), True), (claws(fh), False), (gown, True), (neck, True),
             (head, True), (hair, False), (veil, True), (arm(U(12, 14), ne, nh, DROWN), True), (claws(nh), False)]
    img = Image.new("RGBA", (W, DH + top))
    for fn, sh in parts:
        img = tpart(img, fn, T, shade=sh)

    m = TDraw(img, T)
    ex, ey = U(0, 0)
    # the face: a dark sunken eye with a teal glint, a long tear track, the mouth (a wail opens it and lights the throat)
    m.rectangle([8 + ex, 6 + ey, 9 + ex, 7 + ey], OUT)
    m.point((8 + ex, 6 + ey), TEAL_HI)
    m.line([(9 + ex, 8 + ey), (9 + ex, 11 + ey)], TEAL_MID)
    mo = p["mouth"]
    if mo:
        m.rectangle([6 + ex, 9 + ey, 7 + ex, 9 + ey + mo], hexc("#14202a"))
        if p["wail"]:
            m.point((7 + ex, 9 + ey + mo // 2), TEAL_HI if p["wail"] == 2 else TEAL_MID)
    else:
        m.line([(6 + ex, 9 + ey), (7 + ex, 9 + ey)], OUT)
    # folds of the wet gown, water dripping from the hem
    for x0, x1 in ((11, 10), (15, 16 + hm)):
        m.line([(x0 + lx // 2, 22 + b), (x1, 34)], RAMPS[GOWN][2])
    m.line([(9 + lx // 2, 23 + b), (8 - hm // 2, 33)], RAMPS[GOWN][0])
    d_ = p["drip"]
    for k, x in enumerate((8, 13, 19)):
        y = 33 - ((d_ + k) % 4)
        m.point((x, y), TEAL_MID)
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-2 Brood of the Mother (heavy)

CHITIN = ramp("#7ea6a8", "#4e7278", "#2e4a52")      # teal-grey chitin (not the Mother's violet)
CHITIN_FAR = ramp("#4e7278", "#3a5860", "#22383e")
ABDO = ramp("#a8c8bc", "#7aa09a", "#4e7270")        # a paler sea-green abdomen, apart from the legs
BW_, BH_ = 50, 34          # the still sprite; body column 24

# legs: (hip, knee, tip) near and far, front to back. Femur up to a high knee, tibia down and out, the last segment
# nearly upright into the floor.
BROOD_NEAR = [((15, 25), (6, 9), (1, 33)), ((18, 26), (13, 8), (11, 33)), ((23, 26), (31, 8), (33, 33)), ((26, 25), (40, 10), (47, 33))]
BROOD_FAR = [((17, 24), (9, 11), (5, 33)), ((20, 24), (16, 10), (16, 33)), ((25, 24), (35, 10), (39, 33)), ((28, 24), (44, 12), (49, 33))]

BROOD_IDLE = dict(
    bob=0, dx=0,
    near=None, far=None,          # leg overrides: {index: (knee, tip)} for near / far legs
    fangs=0,                      # 0 shut, 1 open
    glow=1,                       # the abdomen's chevrons: 0 dim, 1 lit, 2 bright
    pulse=0,                      # the abdomen swelling, px
    lift_y=0,                     # the whole spider off the floor (the leap)
    tuck=0.0,                     # legs drawn in (in the air)
    limp=False,                   # dead: legs splayed along the floor
    alpha=1.0,
)


def brood_frame(p=BROOD_IDLE, W=BW_, ox=0):
    """A grown spider of the Mother's brood in profile to the left: a round sea-green abdomen with teal chevrons like
    tears, a teal-grey cephalothorax with a cluster of glowing eyes and bone fangs, eight legs (four near over the
    body, four far darker behind) rising to high knees and dropping nearly upright to the floor."""
    p = {**BROOD_IDLE, **p}
    top = 0 if W == BW_ else 14
    b, dx, ly = p["bob"], p["dx"], p["lift_y"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top - ly))

    def B(x, y):
        return (x + dx, y + b)

    def leg(hip, knee, tip, col, r):
        hip = B(*hip)
        k = p["tuck"]
        if p["limp"]:   # dead: knee low, the leg flat along the floor
            knee = ((hip[0] + tip[0]) / 2, 30)
            tip = (tip[0] + (tip[0] - hip[0]) * 0.2, 33)
        elif k:
            knee = (knee[0] + (hip[0] - knee[0]) * 0.3 * k, knee[1] + 3 * k)
            tip = (tip[0] + (hip[0] - tip[0]) * 0.45 * k, tip[1] - 9 * k)
        ankle = (knee[0] + (tip[0] - knee[0]) * 0.8, knee[1] + (tip[1] - knee[1]) * 0.55)

        def f(t):   # thin lines, not capsules: eight capsule legs fill the whole outline at this size
            w = 2 if r >= 1 else 1
            t.line([hip, knee], col, w)
            t.line([knee, ankle], col, w)
            t.line([ankle, tip], col, 1)
        return f, knee, ankle

    def legs(base, over, col, r):
        out = []
        for i, (hip, knee, tip) in enumerate(base):
            if over and i in over:
                knee, tip = over[i]
            out.append(leg(hip, knee, tip, col, r))
        return out

    far = legs(BROOD_FAR, p["far"], CHITIN_FAR, 0.8)
    near = legs(BROOD_NEAR, p["near"], CHITIN, 1.1)

    def abdomen(t):
        s = p["pulse"]
        t.ell(*B(23 - s, 10 - s), *B(43 + s, 29 + s), ABDO)

    def ceph(t):
        t.ell(*B(11, 16), *B(27, 28), CHITIN)

    def fangs(t):
        o = p["fangs"]
        for x in (11, 14):
            t.poly([B(x, 24), B(x + 2, 24), B(x + 1 - o, 30 + o), B(x - o, 29 + o)], SPINE)

    img = Image.new("RGBA", (W, BH_ + top))
    for f, _, _ in far:
        img = tpart(img, f, T)
    img = tpart(img, abdomen, T)
    img = tpart(img, fangs, T)
    img = tpart(img, ceph, T)
    for f, _, _ in near:
        img = tpart(img, f, T)

    m = TDraw(img, T)
    # pale joint rings at the near knees and ankles
    for _, knee, ankle in near:
        m.point(knee, RAMPS[CHITIN][0]); m.point(ankle, RAMPS[CHITIN][0])
    # chevrons of tears down the abdomen, lit
    g = p["glow"]
    lit = [TEAL_MID, TEAL_HI, hexc("#e8fbff")][g] if g else hexc("#2f5a68")
    for k, (cx, cy) in enumerate(((30, 15), (33, 19), (36, 23))):
        m.line([B(cx - 2, cy - 1), B(cx, cy + 1), B(cx + 2, cy - 1)], lit)
    m.line([B(27, 12), B(39, 13)], RAMPS[ABDO][0])    # a shine across its top
    # the eyes: a cluster at the front of the head
    for (x, y), c in (((13, 19), TEAL_HI), ((15, 18), TEAL_MID), ((14, 21), TEAL_MID), ((16, 20), TEAL_HI)):
        m.point(B(x, y), c if g else hexc("#2f5a68"))
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-3 Shrieker

ECHO_SKIN = ramp("#cdd2de", "#9ca3b8", "#6a7090")   # pale blue-grey: the chasm's blind things
ECHO_FAR = ramp("#9ca3b8", "#7a8098", "#4e5470")
MAW = hexc("#1a1424")
KW2, KH2 = 30, 37          # the still sprite; body column 15

SHRIEKER_IDLE = dict(
    bob=0, lean=0,
    jaw=0,                 # 0 shut .. 2 split wide (the scream)
    near_elbow=(16, 22), near_hand=(7, 29),     # elbow back and out past the body, forearm forward to the claws
    far_elbow=(24, 21), far_hand=(17, 29),
    near_foot=(12, 36), far_foot=(19, 36),
    glow=0,                # 0..2: the light of the scream in its throat
    alpha=1.0,
)


def shrieker_frame(p=SHRIEKER_IDLE, W=KW2, ox=0):
    """A blind hunched thing of the chasm in profile to the left: a huge eyeless head hung low and forward, a maw
    running down the front of it to the chest (a slit with teeth, splitting open to scream), long arms with claws
    near the floor, thin bent legs. Pale blue-grey; the far limbs one tone darker."""
    p = {**SHRIEKER_IDLE, **p}
    top = 0 if W == KW2 else 8
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + 1 + ox), rnd(y + top))

    def U(x, y):
        return (x + lx, y + b)

    def leg(hip, foot, col):
        fx, fy = foot
        knee = (hip[0] - 3, (hip[1] + fy) / 2)
        ankle = (fx + 3, fy - 2)

        def f(t):
            tube(t, [hip, knee], 1.5, 1.2, col, 10)
            tube(t, [knee, ankle], 1.1, 0.9, col, 10)
            t.poly([(ankle[0], ankle[1] - 1), (fx - 2, fy), (fx + 3, fy), (ankle[0] + 1, ankle[1])], col)
        return f

    def arm(sh, elbow, hand, col):
        def f(t):
            tube(t, [sh, elbow], 1.6, 1.4, col, 12)
            tube(t, [elbow, hand], 1.3, 1.1, col, 12)
            t.ell(elbow[0] - 1.8, elbow[1] - 1.8, elbow[0] + 1.8, elbow[1] + 1.8, col)   # a bony elbow knob
        def c(t):   # long claws hooked down
            hx, hy = hand
            for k in (-1, 1):
                t.line([(hx + k, hy + 1), (hx + k - 1, hy + 4)], SPINE)
        return f, c

    def body(t):   # hunched: a hump of a back behind and above the shoulders, a narrow chest
        t.poly([U(10, 14), U(14, 10), U(20, 10), U(23, 15), U(22, 22), (19, 27 + b), (12, 27 + b), (10, 21 + b)], ECHO_SKIN)

    # the lower jaw hinges at the back of the head: a scream swings it down and forward
    HINGE = (13, 14)
    JAW = [(3, 10), (12, 14), (13, 20), (9, 22), (5, 18), (3, 13)]
    th = math.radians(-16 * p["jaw"])

    def J(x, y):
        dx_, dy_ = x - HINGE[0], y - HINGE[1]
        return U(HINGE[0] + dx_ * math.cos(th) - dy_ * math.sin(th), HINGE[1] + dx_ * math.sin(th) + dy_ * math.cos(th))

    def head(t):   # big and eyeless, hung low and forward on the hunch
        t.poly([U(3, 10), U(5, 4), U(12, 3), U(15, 7), U(15, 12), U(12, 14)], ECHO_SKIN)

    def jaw(t):
        t.poly([J(x, y) for x, y in JAW], ECHO_SKIN)

    def maw(t):   # the dark wedge between the skull's edge and the opened jaw
        if p["jaw"]:
            t.poly([U(3, 10), U(12, 14), J(12, 14), J(3, 10)], MAW)

    nf, nc = arm(U(13, 13), U(*p["near_elbow"]), U(*p["near_hand"]), ECHO_SKIN)
    ff, fc = arm(U(18, 13), U(*p["far_elbow"]), U(*p["far_hand"]), ECHO_FAR)
    parts = [(ff, True), (fc, False), (leg((18, 26 + b), p["far_foot"], ECHO_FAR), True), (body, True),
             (leg((14, 26 + b), p["near_foot"], ECHO_SKIN), True), (jaw, True), (head, True), (maw, False), (nf, True), (nc, False)]
    img = Image.new("RGBA", (W, KH2 + top))
    for fn, sh in parts:
        img = tpart(img, fn, T, shade=sh)

    m = TDraw(img, T)
    j = p["jaw"]
    # the maw: teeth along the skull's edge and along the jaw's, the scream's light in the throat
    for x in (5, 7, 9, 11):
        y = 10 + (x - 3) * 4 / 9
        m.point(U(x, y + 1), SPINE)
        if j:
            m.point(J(x, y - 0.5), SPINE)
    if j and p["glow"]:
        g = p["glow"]
        m.point(U(10, 13 + j), TEAL_HI if g == 2 else TEAL_MID)
        m.point(U(9, 13 + j), TEAL_MID)
    # blind pits where eyes would be, the ridge of the brow, the spine's knobs
    m.point(U(7, 6), RAMPS[ECHO_SKIN][2]); m.point(U(10, 5), RAMPS[ECHO_SKIN][2])
    for x, y in ((17, 10), (21, 13), (22, 17)):
        m.point(U(x, y), RAMPS[ECHO_SKIN][2])
    if p["alpha"] < 1:
        a_ = np.array(img)
        a_[..., 3] = (a_[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a_)
    return img


# ---------------------------------------------------------------- 1-3 Echo Bat

BAT = ramp("#7c86a6", "#525c7c", "#343c56")        # slate-blue fur, the chasm's dark
BAT_FAR = ramp("#525c7c", "#3e4664", "#282e44")
MEMBRANE = ramp("#6a6488", "#4a4466", "#302c48")
EAR_IN = hexc("#4fa6b8")
EW, EH = 30, 24           # the still sprite; body column 15

BAT_IDLE = dict(
    dx=0, dy=0,
    flap=0,               # wing angle: about -30 up .. 70 down
    ears=0,               # ears pricked forward (px)
    mouth=0,              # 0 shut, 1 open, 2 screeching
    glow=1,               # the ears' inner light
    tuck=0.0,             # wings folded back (a swoop)
    alpha=1.0,
)


def bat_frame(p=BAT_IDLE, W=EW, ox=0):
    """A blind bat of the chasm in profile to the left: a small furred body, a blunt snout with a milky blind eye,
    two great ears taller than the wings, glowing teal inside (it hunts by sound), webbed wings with finger bones and
    a scalloped trailing edge, beating by `flap` (each wing turned about its root before it is drawn)."""
    p = {**BAT_IDLE, **p}
    top = 0 if W == EW else 8
    dx, dy = p["dx"], p["dy"]

    def T(x, y):
        return (rnd(x + ox + dx), rnd(y + top + dy))

    root = (15, 12)

    def wingT(angle, off=(0, 0)):
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)

        def f(x, y):
            xr, yr = x * ca - y * sa, x * sa + y * ca
            return (rnd(root[0] + off[0] + xr + ox + dx), rnd(root[1] + off[1] + yr + top + dy))
        f.turns = True
        return f

    k = p["tuck"]
    span = 1 - 0.45 * k
    # a bat's wing: a straight leading edge to the wrist, the fingers fanned from it, the trailing edge scalloped
    # between the finger tips back to the body
    s_ = span
    WRIST = (5 * s_, -9)
    TIPS = [(12 * s_, -12), (15 * s_, -7), (13 * s_, -2)]
    WING = [(0, 0), (2, -5), WRIST, TIPS[0], (10 * s_, -8), TIPS[1], (11 * s_, -4), TIPS[2], (8 * s_, -1), (4, 2)]
    FINGERS = [(WRIST, t_) for t_ in TIPS] + [((0, 0), WRIST)]

    def wing(col):
        def f(t):
            t.poly(WING, col)
        return f

    def body(t):
        t.ell(10, 9, 20, 16, BAT)

    def head(t):   # a blunt head with a short snout
        t.ell(5, 9, 12, 15, BAT)
        t.poly([(4, 12), (6, 11), (6, 14), (4, 14)], BAT)

    def ears(t):   # two great pointed ears, the near one in front, leaning back
        e = p["ears"]   # wide, pointed, leaning back
        t.poly([(6 - e, 10), (5 - e, 3), (8 - e, 0), (11 - e, 4), (11, 9)], BAT)
        t.poly([(9, 10), (10, 2), (13, 1), (14, 6), (13, 9)], BAT)

    def feet(t):
        t.line([(15, 16), (16, 18)], RAMPS[BAT][2])
        t.line([(17, 16), (18, 18)], RAMPS[BAT][2])

    a = p["flap"]
    img = Image.new("RGBA", (W, EH + top))
    img = tpart(img, wing(RAMPS[MEMBRANE][2]), wingT(a - 15, (1, 0)))
    img = tpart(img, feet, T, shade=False, outline=False)
    img = tpart(img, body, T)
    img = tpart(img, ears, T)
    img = tpart(img, head, T)
    img = tpart(img, wing(MEMBRANE), wingT(a))
    wm = TDraw(img, wingT(a))
    for a_, b_ in FINGERS:   # the finger bones through the membrane
        wm.line([a_, b_], RAMPS[BAT][0])
    m = TDraw(img, T)
    e = p["ears"]
    g = p["glow"]
    if g:   # the inside of the ears lit with the chasm's teal
        m.line([(7 - e, 8), (8 - e, 3)], EAR_IN if g == 1 else TEAL_HI)   # the ear's ridges glowing
        m.line([(9 - e, 7), (9 - e, 4)], EAR_IN)
    m.point((7, 11), hexc("#c8d0dc"))                 # a milky blind eye
    mo = p["mouth"]
    if mo:
        m.rectangle([4, 13, 5, 13 + mo], OUT)
        m.point((5, 13), SPINE)
    else:
        m.line([(4, 13), (6, 13)], OUT)
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-3 Echo (Отзвук)

SHADE = ramp("#6a78a0", "#4a5a82", "#30405f")       # the chasm's dark blue: what is left of a man who fell
SHADE_FAR = ramp("#4a5a82", "#3a4868", "#1f2a44")
VOID = hexc("#141a2c")                              # the dark under the hood
SLEEVE = ramp("#6e7ca4", "#52628a", "#36446a")      # the near sleeve, a step lighter than the cloak behind it
GHOST = ramp("#d6e2ea", "#a4b6cc", "#6e809e")       # its bare forearms and hands, paler than the cloak
GHOST_FAR = ramp("#a4b6cc", "#8294b0", "#56667f")
OW, OH = 28, 38           # the still sprite; body column 14

ECHO_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(6, 23), near_hand=(2, 18),      # elbow out past the robe, forearm forward and down to the claws
    far_elbow=(22, 21), far_hand=(17, 27),
    trail=0,              # the tail's wisps drifting back (phase, px)
    ghost=2,              # the faint echo of its outline lagging behind it (px; 0 = none)
    eyes=1,               # 0 out, 1 lit, 2 flaring
    alpha=1.0,
)


def echo_frame(p=ECHO_IDLE, W=OW, ox=0):
    """An echo of a pilgrim who fell into the chasm, in profile to the left: a ragged hood over a dark void with two
    teal points for eyes, gaunt shoulders, long arms with bent elbows and claws, the body below the waist thinning
    into a tail of wisps that sweeps the floor with arcs of sound in it. Half seen through: the body's alpha drops
    toward the tail, and a faint teal copy of its outline lags behind it (it is always echoing)."""
    p = {**ECHO_IDLE, **p}
    top = 0 if W == OW else 8
    b, lx, tr = p["bob"], p["lean"], p["trail"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):   # the upper body leans and bobs; the tail stays on the floor
        return (x + lx, y + b)

    def arm(sh, elbow, hand, col, skin):
        # one limb, one shape: sleeve, forearm and hand drawn and outlined together, then the bare skin laid
        # inside it with no outline of its own (separate outlines left seams across the arm)
        def f(t):
            tube(t, [sh, elbow], 1.5, 1.4, col, 12)
            t.ell(elbow[0] - 1.6, elbow[1] - 1.6, elbow[0] + 1.6, elbow[1] + 1.6, col)
            tube(t, [elbow, hand], 1.0, 0.8, col, 12)
            t.ell(hand[0] - 1.1, hand[1] - 1.0, hand[0] + 1.1, hand[1] + 1.1, col)

        def g(t):   # the skin from just past the sleeve's cuff
            ex, ey = elbow
            cx, cy = ex + (hand[0] - ex) * 0.3, ey + (hand[1] - ey) * 0.3
            tube(t, [(cx, cy), hand], 1.0, 0.8, skin, 12)
            t.ell(hand[0] - 1.1, hand[1] - 1.0, hand[0] + 1.1, hand[1] + 1.1, skin)
        return f, g

    def body(t):   # gaunt chest and back under the cloak, narrowing at the waist into the tail
        t.poly([U(10, 13), U(13, 11), U(19, 12), U(21, 16), U(20, 23), U(18, 27), (17 + tr * 0.3, 31), (11, 31),
                U(10, 26), U(9, 19)], SHADE)

    def tail(t):   # the cloak's hem gone to wisps: three ragged tongues sweeping back along the floor
        w = tr
        t.poly([(11, 29), (18, 29), (21 + w, 33), (24 + w, 37), (19 + w, 35), (17 + w, 37), (14, 34), (12 + w * 0.5, 37),
                (9, 33)], SHADE)

    def hood(t):   # a ragged hood, its point hanging back, the opening forward and down
        t.poly([U(6, 9), U(8, 3), U(13, 1), U(18, 3), U(21, 8), U(20, 12), U(16, 14), U(10, 14), U(7, 13)], SHADE)

    def void(t):   # the dark inside the hood, open toward the front
        t.poly([U(6, 9), U(8, 5), U(12, 5), U(13, 10), U(11, 13), U(7, 13)], VOID)

    nh, ne = U(*p["near_hand"]), U(*p["near_elbow"])
    fh, fe = U(*p["far_hand"]), U(*p["far_elbow"])
    nf, ng = arm(U(12, 14), ne, nh, SLEEVE, GHOST)
    ff, fg = arm(U(18, 14), fe, fh, SHADE_FAR, GHOST_FAR)
    parts = [(ff, True, True), (fg, True, False), (tail, True, True), (body, True, True), (hood, True, True),
             (void, False, True), (nf, True, True), (ng, True, False)]
    img = Image.new("RGBA", (W, OH + top))
    cloak = None
    for i, (fn, sh, ol) in enumerate(parts):
        img = tpart(img, fn, T, shade=sh, outline=ol)
        if i == 5:
            cloak = np.array(img)[..., 3] > 0   # the echo copies the cloaked body, not the arms

    m = TDraw(img, T)
    for (hx, hy), (ex, ey) in ((nh, ne),):   # three long pale claws, hooked on along the forearm's line
        dx_, dy_ = hx - ex, hy - ey
        L = math.hypot(dx_, dy_) or 1
        ux, uy = dx_ / L, dy_ / L
        for k in (-1, 1):   # two long claws with a gap, growing from the hand's edge, curling down at the tips
            a0 = (hx + ux * 0.6 - uy * k * 0.8, hy + uy * 0.6 + ux * k * 0.8)
            a1 = (a0[0] + ux * 2, a0[1] + uy * 2)
            m.line([a0, a1, (a1[0] - 1, a1[1] + 1)], SPINE)
    # the eyes: two teal points in the void, the near one brighter
    e = p["eyes"]
    if e:
        m.point(U(8, 8), TEAL_HI if e == 2 else hexc("#4fa6b8"))
        m.point(U(10, 8), hexc("#4fa6b8") if e == 2 else TEAL_MID)
    # tatters on the hood's rim and the cloak's edge, arcs of sound in the tail
    for x, y in ((14, 2), (19, 5)):
        m.point(U(x, y), RAMPS[SHADE][0])
    for k, (x0, y0) in enumerate(((13, 32), (15, 34))):
        m.line([(x0 + tr * 0.5, y0), (x0 + 2 + tr * 0.5, y0 - 1), (x0 + 4 + tr * 0.5, y0)], hexc("#4fa6b8") if k == 0 else TEAL_MID)

    a_ = np.array(img).astype(np.float32)
    # half seen through: full at the shoulders, fading down the tail
    ys = np.arange(a_.shape[0])[:, None]
    fade = np.clip(1.0 - (ys - (24 + top)) / 22.0, 0.45, 1.0) * 0.92
    a_[..., 3] *= fade
    g = p["ghost"]
    if g:   # the lagging echo: its silhouette, one step back, a faint teal behind the body
        sil = (np.array(img)[..., 3] > 0)
        sh_ = np.zeros_like(sil)
        sh_[:, g:] = cloak[:, :-g]
        sh_ &= ~sil
        sh_[:, :-1] &= ~sil[:, 1:]   # never in a gap between the arm and the body
        teal = np.array(hexc("#4fa6b8") + (0,), np.float32) if len(hexc("#4fa6b8")) == 3 else np.array(hexc("#4fa6b8"), np.float32)
        a_[sh_, :3] = teal[:3]
        a_[sh_, 3] = 70
    a_[..., 3] *= p["alpha"]
    return Image.fromarray(a_.astype(np.uint8))


# ---------------------------------------------------------------- 1-3 Bridge Hanged (Мостовой повешенник)

DEAD = ramp("#a4b0bc", "#7a8698", "#525c72")        # drowned-grey dead skin, cooler than the Shrieker's
DEAD_FAR = ramp("#7a8698", "#5e6a7e", "#3e4658")
TUNIC = ramp("#52628a", "#3a4868", "#242e48")       # a rotted tunic in the chasm's blue
TUNIC_FAR = ramp("#3a4868", "#2c3854", "#1a2236")
HEMP = ramp("#c4a878", "#947a50", "#5e4a30")        # the old bridges' hemp rope
HW3, HH3 = 28, 40         # the still sprite; body column 14

HANGED_IDLE = dict(
    bob=0, lean=0,
    tilt=0,               # the broken neck: the head hangs further over (px)
    near_elbow=(10, 23), near_hand=(5, 21),     # elbow out past the chest, forearm forward to the coil
    far_elbow=(20, 22), far_hand=(18, 28),
    near_foot=(11, 39), far_foot=(18, 39),
    coil=True,            # the coil of rope in the near hand
    rope=None,            # a rope thrown out of the hand: a list of points (lash, lasso), drawn over everything
    loop=0,               # a noose at the rope's end, its radius (px)
    noose_sway=0,         # the cut rope from the neck swinging back (px)
    alpha=1.0,
)


def hanged_frame(p=HANGED_IDLE, W=HW3, ox=0):
    """A dead man hanged from the old rope bridges over the chasm, in profile to the left: gaunt, stooped, the head
    fallen to the front on a broken neck, a noose still round it with its cut end hanging back, scraps of bridge rope
    lashed round his chest and a rope belt, a rotted tunic in rags, bare thin limbs; a coil of rope in the near hand
    (he lashes with it and throws it as a lasso)."""
    p = {**HANGED_IDLE, **p}
    top = 0 if W == HW3 else 8
    b, lx, tl = p["bob"], p["lean"], p["tilt"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):   # the upper body leans and bobs; the feet stay on the floor
        return (x + lx, y + b)

    def leg(hip, foot, col):
        fx, fy = foot
        knee = ((hip[0] + fx) / 2 - 1.5, (hip[1] + fy) / 2)
        ankle = (fx + 1, fy - 2)

        def f(t):   # thigh, shin and a bare bony foot as one shape
            tube(t, [hip, knee], 1.6, 1.3, col, 10)
            tube(t, [knee, ankle], 1.2, 1.0, col, 10)
            t.poly([(ankle[0] + 1, ankle[1] - 1), (fx - 3, fy - 1), (fx - 3, fy), (fx + 2, fy), (ankle[0] + 1, ankle[1] + 1)], col)
        return f

    def arm(sh, elbow, hand, col):
        def f(t):   # one limb, one shape
            tube(t, [sh, elbow], 1.2, 1.0, col, 12)
            t.ell(elbow[0] - 1.3, elbow[1] - 1.3, elbow[0] + 1.3, elbow[1] + 1.3, col)
            tube(t, [elbow, hand], 1.0, 0.9, col, 12)
            t.ell(hand[0] - 1.2, hand[1] - 1.1, hand[0] + 1.2, hand[1] + 1.2, col)
        return f

    def torso(t):   # a stoop: the back rounded high, the chest sunk, the rags of the tunic to mid thigh
        t.poly([U(11, 14), U(14, 12), U(19, 12), U(22, 16), U(21, 23), U(20, 26), (21, 29), (18, 28), (16, 30),
                (13, 28), (11, 29), U(11, 25), U(10, 19)], TUNIC)

    hx, hy = 9 - tl, 8 + tl    # the skull's centre: bowed forward and down on the broken neck

    def H(x, y):   # head points relative to the skull's centre
        return U(hx + x, hy + y)

    def head(t):   # in profile, bowed: brow, a long nose, the jaw hanging open, the chin dropped
        t.poly([H(-2, -5), H(2, -6), H(5, -4), H(6, 0), H(4, 3), H(1, 5), H(-2, 6), H(-4, 4), H(-4, 2), H(-6, 1),
                H(-5, -1), H(-4, -3)], DEAD)

    def hair(t):   # lank wet hair over the skull, hanging down the back of the head
        t.poly([H(-3, -5), H(2, -7), H(6, -4), H(7, 1), H(6, 6), H(4, 3), H(3, 6), H(2, 1), H(1, -3), H(-2, -3)], HAIR_W)

    def neck(t):
        tube(t, [U(15, 13), U(hx + 2, hy + 2)], 1.1, 1.0, DEAD, 8)

    def noose_end(t):   # the cut end of the noose hanging back from the knot behind the neck
        s = p["noose_sway"]
        t.line([U(16, 12), U(19 + s * 0.3, 11), U(21 + s * 0.7, 14), U(22 + s, 20)], HEMP, 2)

    def coil(t):   # a coil of rope hanging from the near hand
        hx_, hy_ = U(*p["near_hand"])
        t.ell(hx_ - 2.5, hy_, hx_ + 2.5, hy_ + 7, HEMP)

    def coil_hole(t):
        hx_, hy_ = U(*p["near_hand"])
        t.ell(hx_ - 1, hy_ + 2, hx_ + 1, hy_ + 5, (0, 0, 0, 0))

    nh, ne = U(*p["near_hand"]), U(*p["near_elbow"])
    parts = [(noose_end, True), (arm(U(18, 14), U(*p["far_elbow"]), U(*p["far_hand"]), DEAD_FAR), True),
             (leg((18, 29), p["far_foot"], DEAD_FAR), True), (leg((14, 29), p["near_foot"], DEAD), True),
             (torso, True), (neck, True), (head, True), (hair, True)]
    img = Image.new("RGBA", (W, HH3 + top))
    for fn, sh in parts:
        img = tpart(img, fn, T, shade=sh)
    m = TDraw(img, T)
    # bridge rope lashed round the chest and a rope belt, the noose round the neck, rags on the tunic's hem
    for a0, a1 in ((U(11, 17), U(21, 21)), (U(10, 21), U(20, 18)), (U(11, 25), U(20, 25))):
        m.line([a0, a1], RAMPS[HEMP][1])
    for x in (13, 16, 19):
        m.point(U(x, 25), RAMPS[HEMP][0])
    # the noose round the neck, its knot behind
    m.line([U(hx + 1, hy + 3), U(16, 12)], RAMPS[HEMP][1])
    m.point(U(16, 12), RAMPS[HEMP][0])
    # the face, turned down: a dark socket under the brow, the hanging mouth with a tooth
    m.point(H(-3, -1), OUT); m.point(H(-2, -1), RAMPS[DEAD][2])
    m.line([H(-4, 3), H(-2, 3)], OUT)
    if p["coil"]:
        img = tpart(img, coil, T)
        img = tpart(img, coil_hole, T, shade=False, outline=False)
        # tpart composites; cut the coil's hole out by hand
        a_ = np.array(img)
        cx, cy = T(*U(*p["near_hand"]))
        for yy in range(cy + 2, cy + 6):
            for xx in range(cx - 1, cx + 2):
                if 0 <= yy < a_.shape[0] and abs(xx - cx) + (0 if cy + 3 <= yy <= cy + 4 else 1) <= 1:
                    a_[yy, xx, 3] = 0
        img = Image.fromarray(a_)
        m = TDraw(img, T)
        for k in (2, 4):
            m.point((nh[0] - 2, nh[1] + k), RAMPS[HEMP][2])
    img = tpart(img, arm(U(13, 14), ne, nh, DEAD), T)
    if p["rope"]:
        img = tpart(img, lambda t: t.line([U(*q) for q in p["rope"]], HEMP, 1), T, shade=False)
        if p["loop"]:
            ex, ey = U(*p["rope"][-1])
            r = p["loop"]
            img = tpart(img, lambda t: (t.ell(ex - r - 1, ey - r - 1, ex + r + 1, ey + r + 1, HEMP),
                                        t.ell(ex - r, ey - r, ex + r, ey + r, (0, 0, 0, 0))), T, shade=False)
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-3 Abyss Bellringer (Звонарь бездны), heavy

GIANT = ramp("#a2aabe", "#747e98", "#4c5470")       # ashen blue-grey hide
GIANT_FAR = ramp("#747e98", "#5a6480", "#3a4058")
BELL = ramp("#8aa09c", "#5c706e", "#3a4a4c")        # green-grey bell stone, apart from his hide
RAG = ramp("#52628a", "#3a4868", "#242e48")         # loincloth and blindfold in the chasm's blue
RW, RH = 46, 44           # the still sprite; body column 23

RINGER_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(18, 28), near_fist=(11, 22),    # elbow out past the chest, forearm forward and down to the chain
    far_elbow=(38, 24), far_fist=(35, 32),
    near_foot=(22, 43), far_foot=(33, 43),
    bell=(9, 38),         # the bell's mouth centre: it hangs on the chain clear of the floor
    bell_turn=0,          # degrees, the bell swinging about its crown
    ring=0,               # 0..2: the runes lit (the toll)
    jaw=0,
    alpha=1.0,
)


def ringer_frame(p=RINGER_IDLE, W=RW, ox=0):
    """A blind giant of the chasm in profile to the left: a huge stooped hump of a back, a small bald head sunk low
    and forward between the shoulders, a rag tied over his eyes, big ears (he hears his way), thick arms and short
    bowed legs, a blue loincloth; in the near fist a chain down to a bell of dark stone with a band of teal runes
    round it, resting on its lip on the floor. The far forearm wrapped in chain."""
    p = {**RINGER_IDLE, **p}
    top = 0 if W == RW else 14
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):
        return (x + lx, y + b)

    def leg(hip, foot, col):
        fx, fy = foot
        knee = ((hip[0] + fx) / 2 - 2.5, (hip[1] + fy) / 2)

        def f(t):   # a short bowed leg and a broad flat foot, one shape
            tube(t, [hip, knee], 3.2, 2.8, col, 12)
            tube(t, [knee, (fx + 1, fy - 2)], 2.8, 2.4, col, 12)
            t.poly([(fx - 4, fy), (fx + 4, fy), (fx + 4, fy - 4), (fx - 3, fy - 3)], col)
        return f

    def arm(sh, elbow, fist, col):
        def f(t):   # one limb, one shape: upper arm, a knob of an elbow, forearm, a fist
            tube(t, [sh, elbow], 3.2, 2.8, col, 14)
            t.ell(elbow[0] - 2.8, elbow[1] - 2.8, elbow[0] + 2.8, elbow[1] + 2.8, col)
            tube(t, [elbow, fist], 2.6, 2.4, col, 14)
            t.ell(fist[0] - 3, fist[1] - 2.8, fist[0] + 3, fist[1] + 2.8, col)
        return f

    def body(t):   # the hump: low in front where the head sinks, high over the shoulders, down to the hips
        t.poly([U(13, 15), U(18, 8), U(25, 4), U(33, 4), U(39, 9), U(41, 17), U(40, 26), U(36, 32), (33, 34), (21, 34),
                U(17, 28), U(15, 21)], GIANT)

    def cloth(t):   # the loincloth: a wrap round the hips, a ragged flap hanging in front
        t.poly([(19, 29 + b), (37, 29 + b), (36, 35), (32, 37), (29, 35), (26, 38), (22, 35), (19, 34)], RAG)

    hx, hy = U(11, 12)

    def H(x, y):
        return (hx + x, hy + y)

    def head(t):   # bald, sunk forward and low before the hump, in profile: brow, a broad nose, a heavy jaw
        j = p["jaw"]
        t.poly([H(-1, -7), H(4, -6), H(6, -2), H(5, 3), H(3, 6 + j), H(-4, 7 + j), H(-6, 5 + j), H(-6, 3), H(-8, 1),
                H(-7, -1), H(-6, -2), H(-6, -4), H(-4, -6)], GIANT)

    def ear(t):
        t.poly([H(1, -2), H(4, -3), H(5, 2), H(2, 3)], GIANT)

    def blindfold(t):   # a rag knotted over the eyes, eye-high only, its ends hanging behind
        t.poly([H(-6, -3), H(5, -4), H(5, -2), H(-6, -1)], RAG)
        t.poly([H(5, -4), H(9, 0), H(7, 1), H(4, -2)], RAG)

    # the bell: drawn upright about its mouth centre, turned about its crown with the chain
    bx, by = p["bell"]
    th = math.radians(p["bell_turn"])
    crown = (bx, by - 8)

    def B(x, y):   # bell points relative to its mouth centre (scaled down 0.75), turned about the crown
        x, y = x * 0.75, y * 0.75
        X, Y = bx + x - crown[0], by + y - crown[1]
        return (crown[0] + X * math.cos(th) - Y * math.sin(th), crown[1] + X * math.sin(th) + Y * math.cos(th))

    def bell(t):
        t.poly([B(-1, -12), B(1, -12), B(1, -10), B(4, -9), B(5, -6), B(6, -3), B(8, -1), B(8, 0), B(-8, 0), B(-8, -1),
                B(-6, -3), B(-5, -6), B(-4, -9), B(-1, -10)], BELL)

    def chain(t):   # from the fist down to the bell's crown, links as alternating dots
        fx, fy = U(*p["near_fist"])
        c = B(0, -12)
        n = max(2, int(math.dist((fx, fy), c)))
        for k in range(n + 1):
            x = fx + (c[0] - fx) * k / n
            y = fy + (c[1] - fy) * k / n
            t.px(rnd(x), rnd(y), RAMPS[CHAIN][0] if k % 2 else RAMPS[CHAIN][2])

    ne, nfist = U(*p["near_elbow"]), U(*p["near_fist"])
    parts = [(arm(U(33, 14), U(*p["far_elbow"]), U(*p["far_fist"]), GIANT_FAR), True),
             (leg(U(33, 31), p["far_foot"], GIANT_FAR), True), (body, True), (cloth, True),
             (leg(U(25, 31), p["near_foot"], GIANT), True), (ear, True), (head, True), (blindfold, True),
             (bell, True), (chain, False), (arm(U(22, 15), ne, nfist, GIANT), True)]
    img = Image.new("RGBA", (W, RH + top))
    for fn, sh in parts:
        img = tpart(img, fn, T, shade=sh, outline=fn is not chain)
    m = TDraw(img, T)
    # the bell: a lit lip, a band of runes (teal, lit by the toll), a crack
    g = p["ring"]
    rune = [RAMPS[BELL][2], hexc("#4fa6b8"), TEAL_HI][g]
    for x in (-4, -1, 2):
        m.point(B(x, -5), rune)
        m.point(B(x + 1, -5), rune if g else RAMPS[BELL][2])
    m.line([B(-7, -1), B(7, -1)], RAMPS[BELL][0])
    m.line([B(2, -9), B(3, -7), B(2, -6)], RAMPS[BELL][2])
    # chain wrapped round the far forearm, the near fist's knuckles over the chain
    fe, ff_ = U(*p["far_elbow"]), U(*p["far_fist"])
    for k in (0.35, 0.55, 0.75):
        x, y = fe[0] + (ff_[0] - fe[0]) * k, fe[1] + (ff_[1] - fe[1]) * k
        m.line([(x - 2, y - 1), (x + 2, y + 1)], RAMPS[CHAIN][1])
    m.point((nfist[0] - 2, nfist[1] - 1), RAMPS[GIANT][2]); m.point((nfist[0] - 2, nfist[1] + 1), RAMPS[GIANT][2])
    # the mouth, a nostril, the spine's knobs on the hump
    j = p["jaw"]
    m.line([H(-6, 4 + j), H(-2, 4 + j)], OUT)   # the mouth
    m.point(H(-5, 4 + j), SPINE)                # a tooth
    m.point(H(-7, 1), RAMPS[GIANT][2])           # a nostril
    for x, y in ((25, 5), (31, 4), (37, 8)):
        m.point(U(x, y), RAMPS[GIANT][2])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-4 Turnkey (Ключник), redrawn in profile

JSKIN = ramp("#c8aca4", "#9c8280", "#6c5658")       # a jailer's dusky skin, never in the sun
SHIRT = ramp("#7c7690", "#5a546c", "#3a3548")       # grey-violet wool
SHIRT_FAR = ramp("#5a546c", "#46405a", "#2c2838")
APRON = ramp("#a4744c", "#764e32", "#4c3220")       # the leather apron
BOOT = ramp("#5c4c4c", "#3e3234", "#262022")
RUST = ramp("#f0d488", "#c49c4c", "#7c5c2c")        # the keys' old brass, bright against the apron
CLUB = ramp("#8c7c6c", "#5e5248", "#3a322c")        # dark grey-brown oak, apart from the apron's leather
TW, TH = 28, 40           # the still sprite; body column 14

TURNKEY_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(15, 27), near_fist=(9, 27),     # the elbow down at his side, the forearm forward, the club held up
    club=65,              # the club's angle from the floor, degrees (90 upright forward-up, below 0 down and forward)
    far_elbow=(22, 23), far_fist=(21, 29),
    near_foot=(11, 40), far_foot=(18, 40),
    keys=0,               # the key ring's swing (degrees)
    far_keys=False,       # a bundle of keys in the far fist (the throw)
    alpha=1.0,
)


def turnkey_frame(p=TURNKEY_IDLE, W=TW, ox=0):
    """The turnkey of the Abyss's prison in profile to the left: squat and thick-necked, an iron skullcap, small red
    eyes, a stubbled heavy jaw, a grey wool shirt under a leather apron to the knees, short legs in boots; a cudgel in
    the near fist and a big ring of rusty keys hanging at his hip."""
    p = {**TURNKEY_IDLE, **p}
    top = 0 if W == TW else 10
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):
        return (x + lx, y + b)

    def leg(hip, foot, col):
        fx, fy = foot
        knee = ((hip[0] + fx) / 2 - 1, (hip[1] + fy) / 2)

        def f(t):   # a short thick leg into a boot with a blunt toe
            tube(t, [hip, knee], 2.2, 2.0, col, 10)
            tube(t, [knee, (fx + 1, fy - 3)], 2.0, 1.9, col, 10)
            t.poly([(fx - 3, fy), (fx + 3, fy), (fx + 3, fy - 6), (fx - 1, fy - 6), (fx - 1, fy - 3), (fx - 3, fy - 2)], BOOT)
        return f

    def arm(sh, elbow, fist, col):
        def f(t):   # one limb, one shape: sleeve, forearm and fist outlined together
            tube(t, [sh, elbow], 2.0, 1.8, col, 12)
            t.ell(elbow[0] - 1.8, elbow[1] - 1.8, elbow[0] + 1.8, elbow[1] + 1.8, col)
            tube(t, [elbow, fist], 1.6, 1.5, col, 12)
            t.ell(fist[0] - 2, fist[1] - 2, fist[0] + 2, fist[1] + 2, col)

        def g(t):   # the sleeve rolled up to the elbow: bare forearm and fist laid inside the outline
            cx, cy = elbow[0] + (fist[0] - elbow[0]) * 0.3, elbow[1] + (fist[1] - elbow[1]) * 0.3
            tube(t, [(cx, cy), fist], 1.6, 1.5, JSKIN, 12)
            t.ell(fist[0] - 2, fist[1] - 2, fist[0] + 2, fist[1] + 2, JSKIN)
        return f, g

    def torso(t):   # a barrel of a body, the belly forward
        t.poly([U(10, 16), U(14, 14), U(19, 14), U(22, 18), U(22, 27), U(20, 31), U(11, 31), U(9, 26), U(9, 20)], SHIRT)

    def apron(t):   # from the chest to below the knees, its bib on the chest
        t.poly([U(8, 18), U(13, 17), U(16, 21), (22, 26 + b), (22, 32), (18, 34), (13, 33), (8, 33), U(7, 26)], APRON)

    hx, hy = U(11, 9)

    def H(x, y):
        return (hx + x, hy + y)

    def head(t):   # a big square head on a thick neck: brow, a broken nose, the heavy jaw
        t.poly([H(-3, -4), H(3, -4), H(5, -1), H(5, 3), H(3, 6), H(-2, 7), H(-4, 5), H(-4, 3), H(-6, 2), H(-5, 0),
                H(-4, -1)], JSKIN)
        tube(t, [H(2, 5), U(15, 15)], 2.0, 2.0, JSKIN, 6)

    def cap(t):   # the iron skullcap, its rim over the brow
        t.poly([H(-5, -2), H(-3, -6), H(2, -7), H(6, -4), H(6, -1), H(-5, -1)], IRON)

    def club(t):   # a cudgel: thin at the grip, thick and knotted at the head, leaning forward
        fx, fy = U(*p["near_fist"])
        a = math.radians(p["club"])
        ux, uy = -math.cos(a), -math.sin(a)
        L = 11
        base = (fx - ux * 2, fy - uy * 2)
        tip = (fx + ux * L, fy + uy * L)
        nx, ny = -uy, ux
        t.poly([(base[0] + nx * 1, base[1] + ny * 1), (tip[0] + nx * 1.8, tip[1] + ny * 1.8),
                (tip[0] - nx * 1.8, tip[1] - ny * 1.8), (base[0] - nx * 1, base[1] - ny * 1)], CLUB)
        t.ell(tip[0] - 2.2, tip[1] - 2.2, tip[0] + 2.2, tip[1] + 2.2, CLUB)   # a rounded knotted head

    def keys(t):   # the ring on his belt over the apron, the keys hanging off it, swinging
        cx, cy = U(16, 31)
        t.ell(cx - 3, cy - 3, cx + 3, cy + 3, RUST)
        th = math.radians(p["keys"])
        for k in (-1, 0, 1):
            ang = th + k * 0.35
            x1, y1 = cx + math.sin(ang) * 6, cy + math.cos(ang) * 6
            t.line([(cx + k, cy + 3), (x1, y1)], RUST, 1)
            t.px(rnd(x1), rnd(y1), RAMPS[RUST][0])

    def ring_hole(t):
        pass

    def bundle(t):   # a second bundle of keys in the far fist, to throw
        fx_, fy_ = U(*p["far_fist"])
        fx_ += 3
        t.ell(fx_ - 2, fy_ - 1, fx_ + 2, fy_ + 3, RUST)
        t.line([(fx_ - 1, fy_ + 3), (fx_ - 1, fy_ + 6)], RUST)
        t.line([(fx_ + 1, fy_ + 3), (fx_ + 2, fy_ + 6)], RUST)

    nf, ng = arm(U(13, 17), U(*p["near_elbow"]), U(*p["near_fist"]), SHIRT)
    ff, fg = arm(U(15, 16), U(*p["far_elbow"]), U(*p["far_fist"]), SHIRT_FAR)   # just behind the near shoulder
    parts = [(ff, True), (fg, False)] + ([(bundle, True)] if p["far_keys"] else []) + [ (leg(U(18, 30), p["far_foot"], SHIRT_FAR), True), (torso, True),
             (leg(U(13, 30), p["near_foot"], SHIRT), True), (apron, True), (keys, True), (head, True), (cap, True),
             (club, True), (nf, True), (ng, False)]
    img = Image.new("RGBA", (W, TH + top))
    for fn, ol in parts:
        img = tpart(img, fn, T, outline=ol)
    # the key ring's hole
    a_ = np.array(img)
    cx, cy = T(*U(16, 31))
    for yy in range(cy - 1, cy + 2):
        for xx in range(cx - 1, cx + 2):
            if abs(xx - cx) + abs(yy - cy) <= 1 and 0 <= yy < a_.shape[0] and 0 <= xx < a_.shape[1]:
                a_[yy, xx, 3] = 0
    img = Image.fromarray(a_)
    m = TDraw(img, T)
    m.point(H(-3, 1), EYE); m.point(H(-2, 1), OUT)                   # a small red eye under the cap's rim
    m.line([H(-4, 4), H(-2, 4)], OUT)                                # the mouth
    for x, y in ((-3, 6), (-1, 6), (1, 5), (0, 4)):                  # stubble
        m.point(H(x, y), RAMPS[JSKIN][2])
    m.line([U(8, 28), U(16, 28)], RAMPS[APRON][2])                   # the belt
    fx, fy = U(*p["near_fist"])
    m.point((fx - 2, fy - 1), RAMPS[JSKIN][2]); m.point((fx - 2, fy + 1), RAMPS[JSKIN][2])   # the knuckles
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-4 Brander (Клеймовщик)

ASHSKIN = ramp("#b8aeb4", "#8a8088", "#5c545e")     # ashen skin, soot in the creases
ASHSKIN_FAR = ramp("#8a8088", "#6c646e", "#4a4450")
HOOD = ramp("#76604e", "#523e34", "#30241e")        # the executioner's leather hood and bracers
PANTS = ramp("#605a72", "#443e56", "#2a2638")
HOT = ramp("#fff0b0", "#ffa040", "#d0502a")         # the brand, white-hot to red
BW, BH = 28, 40           # the still sprite; body column 14

BRANDER_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(14, 26), near_fist=(8, 24),     # the elbow at his side, the forearm forward, the iron held up
    iron=82,              # the iron's angle from the floor (degrees; 90 upright, 0 level ahead, below 0 down)
    reach=18, butt=14,    # px of the iron ahead of the near fist and behind it: held like a spear, its butt down
    two_hand=False,       # the far fist on the shaft too (thrusts)
    heat=1,               # 0 dull, 1 glowing, 2 white-hot (more sparks)
    sparks=0,             # the sparks' phase: give each frame of an animation its own
    far_elbow=(20, 25), far_fist=(18, 31),
    near_foot=(11, 40), far_foot=(18, 40),
    alpha=1.0,
)


def brander_frame(p=BRANDER_IDLE, W=BW, ox=0):
    """The prison's brander in profile to the left: tall and lean, a pointed leather executioner's hood with two eye
    slits glinting with the brazier's light, a bare ashen chest scarred with old brands, leather bracers, a belt with
    tongs, dark breeches and boots; a long iron rod in the near fist, its brand glowing at the end."""
    p = {**BRANDER_IDLE, **p}
    top = 0 if W == BW else 10
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):
        return (x + lx, y + b)

    def leg(hip, foot, col):
        fx, fy = foot
        knee = ((hip[0] + fx) / 2 - 1, (hip[1] + fy) / 2)

        def f(t):
            tube(t, [hip, knee], 1.9, 1.7, col, 10)
            tube(t, [knee, (fx + 1, fy - 3)], 1.7, 1.6, col, 10)
            t.poly([(fx - 3, fy), (fx + 3, fy), (fx + 3, fy - 5), (fx - 1, fy - 5), (fx - 1, fy - 3), (fx - 3, fy - 2)], BOOT)
        return f

    def arm(sh, elbow, fist, col):
        def f(t):   # one limb, one shape: a bare arm, a knob of an elbow, the fist
            tube(t, [sh, elbow], 1.6, 1.4, col, 12)
            t.ell(elbow[0] - 1.5, elbow[1] - 1.5, elbow[0] + 1.5, elbow[1] + 1.5, col)
            tube(t, [elbow, fist], 1.4, 1.3, col, 12)
            t.ell(fist[0] - 1.8, fist[1] - 1.8, fist[0] + 1.8, fist[1] + 1.8, col)

        def g(t):   # the leather bracer on the forearm, inside the arm's outline
            ex, ey = elbow
            a0 = (ex + (fist[0] - ex) * 0.35, ey + (fist[1] - ey) * 0.35)
            a1 = (ex + (fist[0] - ex) * 0.75, ey + (fist[1] - ey) * 0.75)
            tube(t, [a0, a1], 1.4, 1.3, HOOD, 8)
        return f, g

    def torso(t):   # lean, the chest bare, a slight stoop
        t.poly([U(10, 16), U(14, 14), U(18, 14), U(20, 18), U(20, 26), U(18, 29), U(11, 29), U(10, 24), U(9, 19)], ASHSKIN)

    def breeches(t):
        t.poly([U(10, 27), U(19, 27), U(20, 31), (19, 33), (10, 33), U(9, 30)], PANTS)

    hx, hy = U(11, 9)

    def H(x, y):
        return (hx + x, hy + y)

    def hood(t):   # a pointed hood over the whole head down to the shoulders, its point bent back
        t.poly([H(-5, 1), H(-4, -3), H(-2, -5), H(0, -8), H(1, -9), H(3, -5), H(5, -2), H(5, 2), H(6, 6), H(3, 6), H(-2, 6),
                H(-5, 4), H(-6, 2)], HOOD)

    # the iron held like a spear: `reach` px of it ahead of the near fist, `butt` px behind; two-handed, the far fist
    # grips it 7 px further back along the shaft
    ang = math.radians(p["iron"])
    ux, uy = -math.cos(ang), -math.sin(ang)
    nfl = p["near_fist"]
    far_fist = (nfl[0] - ux * 7, nfl[1] - uy * 7) if p["two_hand"] else p["far_fist"]
    far_elbow = ((15 + far_fist[0]) / 2 + 2, (16 + far_fist[1]) / 2 + 4) if p["two_hand"] else p["far_elbow"]
    fx, fy = U(*nfl)
    bcx, bcy = fx + ux * (p["reach"] + 1.5), fy + uy * (p["reach"] + 1.5)   # the brand's centre

    def iron(t):   # a long iron rod, the brand at its end: a small square glyph
        base = (fx - ux * p["butt"], fy - uy * p["butt"])
        tip = (fx + ux * p["reach"], fy + uy * p["reach"])
        t.line([base, tip], RAMPS[IRON][2], 1)
        t.line([(base[0] + 0.5, base[1]), (tip[0] + 0.5, tip[1])], IRON, 1)

    def brand(t):
        t.rect(bcx - 1.5, bcy - 1.5, bcx + 1.5, bcy + 1.5, HOT if p["heat"] else IRON)
        if p["heat"]:
            t.px(rnd(bcx), rnd(bcy), RAMPS[HOT][0])

    def far_grip(t):   # the far fist over the shaft
        gx, gy = U(*far_fist)
        t.ell(gx - 1.8, gy - 1.8, gx + 1.8, gy + 1.8, ASHSKIN_FAR)

    nf, ng = arm(U(13, 17), U(*p["near_elbow"]), U(*p["near_fist"]), ASHSKIN)
    ff, fg = arm(U(15, 16), U(*far_elbow), U(*far_fist), ASHSKIN_FAR)
    parts = [(ff, True, True), (fg, True, False), (leg(U(17, 31), p["far_foot"], PANTS), True, True), (torso, True, True),
             (leg(U(12, 31), p["near_foot"], PANTS), True, True), (breeches, True, True), (hood, True, True),
             (iron, False, True), (brand, False, True)] + ([(far_grip, True, True)] if p["two_hand"] and far_fist[0] < 13 else []) + [
             (nf, True, True), (ng, True, False)]
    img = Image.new("RGBA", (W, BH + top))
    for fn, sh, ol in parts:
        img = tpart(img, fn, T, shade=sh, outline=ol)
    m = TDraw(img, T)
    # the eye slits glinting with the fire's light
    m.line([H(-4, 0), H(-2, 0)], OUT); m.point(H(-3, 0), HOT if p["heat"] else RAMPS[HOT][2])
    m.line([H(0, 0), H(1, 0)], OUT)
    # old brands on the chest, the ribs, the belt and the tongs hanging off it
    for x, y in ((11, 20), (13, 22), (12, 18)):
        m.point(U(x, y), RAMPS[HOT][2])
    m.line([U(14, 21), U(18, 21)], RAMPS[ASHSKIN][2]); m.line([U(14, 23), U(18, 23)], RAMPS[ASHSKIN][2])
    m.line([U(10, 27), U(19, 27)], RAMPS[HOOD][0])
    m.line([U(18, 28), U(19, 32)], RAMPS[IRON][1]); m.line([U(19, 28), U(21, 32)], RAMPS[IRON][2])
    if p["heat"] == 2:   # white-hot: a ring of light round the brand
        for dx_, dy_ in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            m.point((bcx + dx_, bcy + dy_), RAMPS[HOT][1])
    fx, fy = U(*p["near_fist"])
    m.point((fx - 1, fy - 1), RAMPS[ASHSKIN][2]); m.point((fx - 1, fy + 1), RAMPS[ASHSKIN][2])   # the knuckles
    if p["heat"]:   # sparks flying up off the hot brand: yellow at the brand, orange, then red as they die
        cx, cy = bcx, bcy
        seeds = [(-1, 0), (1, 2), (0, 4), (2, 1), (-2, 3)][:3 if p["heat"] == 1 else 5]
        for j, (dx_, ph) in enumerate(seeds):
            age = (p["sparks"] + ph) % 5
            if age == 4 and p["heat"] == 1:
                continue
            sx = cx + dx_ + (1 if (age + j) % 3 == 0 else 0) - age * 0.3
            sy = cy - 3 - age * 1.6
            col = [RAMPS[HOT][0], RAMPS[HOT][0], HOT, HOT, RAMPS[HOT][2]][age]
            m.point((sx, sy), col)
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-4 Escaped Prisoner (Беглый узник)

SALLOW = ramp("#c8c2b0", "#989282", "#666256")      # sallow skin, starved, never in the sun
SALLOW_FAR = ramp("#989282", "#7a7568", "#504c44")
RAGS = ramp("#8a8a88", "#62605e", "#3e3c3c")        # what is left of his prison smock
MATTED = ramp("#4a4038", "#2e2824", "#1a1614")      # matted hair and beard
PW, PH = 28, 38           # the still sprite; body column 14

PRISONER_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(13, 25), near_hand=(5, 23),     # both wrists before him, shackled together
    far_elbow=(18, 25), far_hand=(11, 26),
    near_foot=(9, 38), far_foot=(19, 38),       # a crouch: feet wide, knees bent
    sag=0,                # the chain between the wrists: how far it hangs (px)
    alpha=1.0,
)


def prisoner_frame(p=PRISONER_IDLE, W=PW, ox=0):
    """An escaped prisoner of the Abyss's gaol in profile to the left: starved and stooped into a crouch, matted hair
    and beard, one wild eye, a torn smock; his wrists still in iron cuffs before him with the chain between them
    hanging in a loop (his weapon), a broken cuff with a few links on one ankle."""
    p = {**PRISONER_IDLE, **p}
    top = 0 if W == PW else 10
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):
        return (x + lx, y + b)

    def leg(hip, foot, col):
        fx, fy = foot
        knee = ((hip[0] + fx) / 2 - 3, (hip[1] + fy) / 2 - 1)   # bent deep, the knee forward

        def f(t):   # a thin leg and a bare foot, one shape
            tube(t, [hip, knee], 1.5, 1.3, col, 10)
            tube(t, [knee, (fx + 1, fy - 2)], 1.2, 1.0, col, 10)
            t.poly([(fx + 2, fy - 2), (fx - 3, fy - 1), (fx - 3, fy), (fx + 3, fy), (fx + 3, fy - 2)], col)
        return f

    def arm(sh, elbow, hand, col):
        def f(t):   # one limb, one shape: thin bare arm, a bony elbow, the hand
            tube(t, [sh, elbow], 1.3, 1.1, col, 12)
            t.ell(elbow[0] - 1.3, elbow[1] - 1.3, elbow[0] + 1.3, elbow[1] + 1.3, col)
            tube(t, [elbow, hand], 1.1, 1.0, col, 12)
            t.ell(hand[0] - 1.3, hand[1] - 1.2, hand[0] + 1.3, hand[1] + 1.2, col)
        return f


    def smock(t):   # a torn smock hanging off the stooped back, ragged at the hem
        t.poly([U(11, 15), U(14, 13), U(18, 13), U(20, 17), U(20, 24), U(19, 29), (19, 31 + b), (17, 29 + b),
                (15, 31 + b), (13, 29 + b), (11, 30 + b), U(10, 25), U(9, 19)], RAGS)

    hx, hy = U(10, 9)

    def H(x, y):
        return (hx + x, hy + y)

    def head(t):   # gaunt, the face forward: brow, a thin nose, sunken cheek
        t.poly([H(-3, -4), H(2, -5), H(5, -2), H(5, 2), H(3, 5), H(-2, 5), H(-4, 3), H(-4, 1), H(-6, 0), H(-4, -1)], SALLOW)

    def hair(t):   # matted hair over the skull and down the back, a beard on the jaw
        t.poly([H(-3, -4), H(0, -6), H(4, -5), H(6, -2), H(7, 3), H(5, 5), H(4, 2), H(2, -2), H(-3, -3)], MATTED)
        t.poly([H(-4, 3), H(-1, 3), H(1, 4), H(0, 6), H(-2, 7), H(-4, 5)], MATTED)

    nh, ne = U(*p["near_hand"]), U(*p["near_elbow"])
    fh, fe = U(*p["far_hand"]), U(*p["far_elbow"])

    def chain(t):   # the links between the cuffs, hanging in a loop by gravity
        a, c = nh, fh
        sag = 3 + p["sag"]
        n = 9
        for k in range(n + 1):
            u = k / n
            x = a[0] + (c[0] - a[0]) * u
            y = a[1] + (c[1] - a[1]) * u + sag * 4 * u * (1 - u) + 1
            t.px(rnd(x), rnd(y), RAMPS[CHAIN][0] if k % 2 else RAMPS[CHAIN][2])

    parts = [(arm(U(15, 16), fe, fh, SALLOW_FAR), True, True),
             (leg(U(18, 28), p["far_foot"], SALLOW_FAR), True, True), (smock, True, True),
             (leg(U(13, 28), p["near_foot"], SALLOW), True, True), (head, True, True), (hair, True, True),
             (chain, False, False), (arm(U(13, 16), ne, nh, SALLOW), True, True)]
    img = Image.new("RGBA", (W, PH + top))
    for fn, sh, ol in parts:
        img = tpart(img, fn, T, shade=sh, outline=ol)
    m = TDraw(img, T)
    for hand, elbow in ((nh, ne), (fh, fe)):   # an iron cuff across each wrist, just behind the hand
        dx_, dy_ = elbow[0] - hand[0], elbow[1] - hand[1]
        L = math.hypot(dx_, dy_) or 1
        ux, uy = dx_ / L, dy_ / L
        cx, cy = hand[0] + ux * 2, hand[1] + uy * 2
        m.line([(cx - uy * 1.2, cy + ux * 1.2), (cx + uy * 1.2, cy - ux * 1.2)], IRON)
        m.line([(cx + ux - uy * 1.2, cy + uy + ux * 1.2), (cx + ux + uy * 1.2, cy + uy - ux * 1.2)], RAMPS[IRON][2])
    m.point(H(-3, 0), hexc("#e8e0c8")); m.point(H(-2, 0), OUT)        # one wild pale eye under the brow
    m.line([H(-4, -1), H(-2, -1)], RAMPS[SALLOW][2])
    m.point(H(-1, 2), RAMPS[SALLOW][2])                               # the sunken cheek
    for x, y in ((13, 18), (12, 21), (17, 22), (20, 26)):            # tears in the smock
        m.point(U(x, y), RAMPS[RAGS][2])
    # the broken cuff on the near ankle and a few links trailing back on the floor
    fx, fy = p["near_foot"]
    m.line([(fx, fy - 3), (fx + 2, fy - 3)], IRON)
    for k in range(3):
        m.point((fx + 3 + k, fy - (1 if k % 2 else 0)), RAMPS[CHAIN][0] if k % 2 else RAMPS[CHAIN][2])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-4 Brazier Imp (Жаровенный бес)

CINDER = ramp("#c47a5a", "#94503e", "#62322c")      # soot-brick skin, hot from the fires
CINDER_FAR = ramp("#94503e", "#74403a", "#4c2a28")
SOOT_WING = ramp("#8c8496", "#655e72", "#433e50")   # leathery wings, smoked grey
IMP_HORN = ramp("#e8dcc0", "#b8a88a", "#7c6e58")
IW, IH = 30, 28           # the still sprite (9 px of room above); body column 15

BRAZIER_IDLE = dict(
    dx=0, dy=0,
    flap=-25,             # wing angle: about -40 up .. 60 down
    swing=0,              # the brazier's swing on its chains (px, + back)
    tip=0,                # the brazier tipped forward to spill (degrees)
    coals=3,              # coals left glowing in the bowl
    sparks=0,             # the sparks' phase
    mouth=0,              # 0 grin, 1 cackle open
    alpha=1.0,
)


def brazier_frame(p=BRAZIER_IDLE, W=IW, ox=0):
    """A brazier imp of the Abyss's gaol in profile to the left: a small pot-bellied imp with soot-brick skin, two
    swept-back horns, a yellow eye and a wide grin, smoked leather wings and a spade-tipped tail; both fists hold the
    chains of a little iron brazier hanging under it, full of glowing coals that it spills on the hero."""
    p = {**BRAZIER_IDLE, **p}
    top = 9 if W == IW else 16
    dx, dy = p["dx"], p["dy"]

    def T(x, y):
        return (rnd(x + ox + dx), rnd(y + top + dy))

    root = (17, 8)

    def wingT(angle, off=(0, 0)):
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)

        def f(x, y):
            xr, yr = x * ca - y * sa, x * sa + y * ca
            return (rnd(root[0] + off[0] + xr + ox + dx), rnd(root[1] + off[1] + yr + top + dy))
        f.turns = True
        return f

    WRIST = (4, -7)
    TIPS = [(10, -10), (12, -5), (10, -1)]
    WING = [(0, 0), (2, -4), WRIST, TIPS[0], (8, -6), TIPS[1], (8.5, -2.5), TIPS[2], (5, 0), (2, 1)]
    FINGERS = [(WRIST, t_) for t_ in TIPS] + [((0, 0), WRIST)]

    def wing(col):
        def f(t):
            t.poly(WING, col)
        return f

    def tail(t):   # a thin tail curling back and down, a spade at its tip
        tube(t, [(19, 14), (23, 15), (25, 12), (24, 9)], 1.0, 0.8, CINDER_FAR, 12)
        t.poly([(24, 9), (22, 7), (24, 5), (26, 7)], CINDER_FAR)

    def body(t):   # pot belly, hunched shoulders
        t.ell(10, 8, 20, 17, CINDER)
        t.ell(13, 15, 17, 18, CINDER)   # the haunch
        t.poly([(14, 17), (13, 20), (15, 20), (16, 17)], CINDER)   # a short leg tucked under

    def head(t):   # a round head pushed forward, a long pointed ear back, the jaw wide
        t.ell(3, 2, 13, 11, CINDER)
        t.poly([(2, 6), (4, 5), (5, 9), (3, 9)], CINDER)   # the snout's tip
        t.poly([(11, 4), (16, 2), (13, 7)], CINDER)        # a long pointed ear laid back

    def horns(t):   # two swept-back horns
        t.poly([(6, 3), (7, -1), (10, -3), (9, 0), (8, 3)], IMP_HORN)

    sw = p["swing"]
    bx, by = 10 + sw, 23   # the brazier bowl's centre
    ang = math.radians(p["tip"])

    def B(x, y):   # a point of the brazier, turned about its rim's centre by `tip` (+ forward = left)
        xr, yr = x * math.cos(ang) + y * math.sin(ang), -x * math.sin(ang) + y * math.cos(ang)
        return (bx + xr, by + yr)

    def chains(t):   # two short chains from the fists to the rim
        for hx_, (rx, ry) in ((9, B(-3, -1)), (11, B(3, -1))):
            for k in range(5):
                u = k / 4
                x = hx_ + (rx - hx_) * u
                y = 15 + (ry - 15) * u
                t.px(rnd(x), rnd(y), RAMPS[CHAIN][0] if k % 2 else RAMPS[CHAIN][2])

    def bowl(t):   # a little iron bowl with three legs
        t.poly([B(-4, -1), B(4, -1), B(3, 2), B(1, 3), B(-1, 3), B(-3, 2)], IRON)
        t.poly([B(-1, 3), B(1, 3), B(0, 5)], IRON)

    def arm(sh, hand, col):
        def f(t):
            el = ((sh[0] + hand[0]) / 2 + 1.5, (sh[1] + hand[1]) / 2)
            tube(t, [sh, el, hand], 1.1, 0.9, col, 12)
            t.ell(hand[0] - 1.2, hand[1] - 1.2, hand[0] + 1.2, hand[1] + 1.2, col)
        return f

    a = p["flap"]
    img = Image.new("RGBA", (W, IH + top))
    img = tpart(img, wing(RAMPS[SOOT_WING][2]), wingT(a - 15, (1, 0)))
    img = tpart(img, arm((15, 11), (11, 15), CINDER_FAR), T)
    img = tpart(img, tail, T)
    img = tpart(img, body, T)
    img = tpart(img, head, T)
    img = tpart(img, horns, T)
    img = tpart(img, chains, T, shade=False, outline=False)
    img = tpart(img, bowl, T)
    img = tpart(img, arm((13, 10), (9, 15), CINDER), T)
    img = tpart(img, wing(SOOT_WING), wingT(a))
    wm = TDraw(img, wingT(a))
    for a_, b_ in FINGERS:
        wm.line([a_, b_], RAMPS[SOOT_WING][0])
    m = TDraw(img, T)
    for y in range(11, 16):   # the lighter pot belly
        m.line([(11, y), (12 + (1 if 12 <= y <= 14 else 0), y)], RAMPS[CINDER][0])
    m.point((6, 5), hexc("#ffd860")); m.point((7, 5), hexc("#ffd860")); m.point((6, 4), OUT)   # the yellow eye, a brow
    if p["mouth"]:
        m.line([(3, 8), (9, 8)], OUT); m.line([(4, 9), (8, 9)], OUT); m.line([(5, 10), (7, 10)], OUT)
        m.point((5, 8), SPINE); m.point((7, 8), SPINE)
    else:
        m.line([(3, 8), (9, 9)], OUT); m.point((5, 9), SPINE)   # the grin, a fang
    # the coals heaped in the bowl, the sparks rising off them
    cl = [(-2, -2), (0, -3), (2, -2), (-1, -2), (1, -2)][:p["coals"] + (2 if p["coals"] >= 3 else 0)]
    for k, (cx, cy) in enumerate(cl):
        m.point(B(cx, cy), RAMPS[HOT][0] if k % 2 else HOT)
    if p["coals"]:
        for j, (dx_, ph) in enumerate([(-1, 0), (1, 2), (0, 4)][:p["coals"]]):
            age = (p["sparks"] + ph) % 4
            sx, sy = B(dx_, -4)
            m.point((sx + (1 if (age + j) % 3 == 0 else 0), sy - age * 1.6),
                    [RAMPS[HOT][0], HOT, HOT, RAMPS[HOT][2]][age])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-4 Living Cage (Живая клетка), heavy

GAOL = ramp("#a8949a", "#7a6670", "#504048")        # bruised grey-mauve hide of the gaol's grown thing
GAOL_FAR = ramp("#7a6670", "#5e4e58", "#3c3038")
BARS = ramp("#c4a890", "#8c7460", "#5a4a3e")        # rusted iron bars, warm against the hide
CELL = hexc("#3e3446")                              # the dark inside the cage (mid-dark, not black)
CAPTIVE = ramp("#c4c0b0", "#94907e", "#66625a")     # the pale prisoner inside
CW4, CH4 = 54, 50         # the still sprite; body column 18

CAGE_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(9, 27), near_fist=(7, 36),      # the free arm hanging forward, long, knuckles low
    far_elbow=(20, 27), far_fist=(17, 34),      # the far arm hangs behind the body, hidden in the stance
    near_foot=(13, 50), far_foot=(22, 50),
    cage=(39, 19), cage_turn=0,                 # the cage's centre and its turn (degrees, + leans it forward)
    tilt=0,               # the body leaning forward about the hips (degrees)
    arm_back=False,       # the leap: the near arm behind the head (when the hands are up by the face)
    free=False,           # arms and cage given in the frame's coordinates (the leap), not the body's
    straps=True,          # the chains holding the cage on his back
    captive=0,            # 0 slumped, 1 hands on the bars, 2 screaming
    alpha=1.0,
)


def cage_frame(p=CAGE_IDLE, W=CW4, ox=0):
    """The cage-bearer of the Abyss's gaol in profile to the left: a gaunt stooped giant of bruised hide with a big
    head pushed forward, its jaw shut in an iron muzzle, one pale eye; on his back, strapped on with chains, an iron
    cage taller than he is, rusted bars between two bright iron posts, a pale prisoner standing inside. He swings the
    cage off his back onto the hero and drops cages on him."""
    p = {**CAGE_IDLE, **p}
    top = 0 if W == CW4 else 42
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    tl = math.radians(p["tilt"])
    tc, ts = math.cos(tl), math.sin(tl)

    def U(x, y):   # a point of the body: tilted forward about the hips by `tilt`, then shifted
        dx_, dy_ = x - 18, y - 36
        return (18 + dx_ * tc + dy_ * ts + lx, 36 - dx_ * ts + dy_ * tc + b)

    def A(pt):   # arms and the cage: in the frame's own coordinates when `free` (the leap), else the body's
        return pt if p["free"] else U(*pt)

    ccx, ccy = A(p["cage"])
    ca, sa = math.cos(math.radians(p["cage_turn"])), math.sin(math.radians(p["cage_turn"]))

    def CT(x, y):   # the cage's own coordinates (centre 0,0), turned and set in place
        return (rnd(ccx + x * ca + y * sa + ox), rnd(ccy - x * sa + y * ca + top))
    CT.turns = True

    def limb(pts, r0, r1, col, end=None):
        def f(t):
            for q, r in zip(pts, pts[1:]):
                tube(t, [q, r], r0, r1, col, 12)
            for j in pts[1:-1]:   # the joints, a knob each
                t.ell(j[0] - r0 - 0.4, j[1] - r0 - 0.4, j[0] + r0 + 0.4, j[1] + r0 + 0.4, col)
            if end:
                x, y, rx, ry = end
                t.ell(x - rx, y - ry, x + rx, y + ry, col)
        return f

    def leg(hip, foot, col):
        fx, fy = foot
        knee = ((hip[0] + fx) / 2 - 2.5, (hip[1] + fy) / 2)

        def f(t):   # a long thin leg, a bony knee, a big flat foot
            tube(t, [hip, knee], 2.0, 1.7, col, 12)
            t.ell(knee[0] - 2, knee[1] - 2, knee[0] + 2, knee[1] + 2, col)
            tube(t, [knee, (fx + 1, fy - 2)], 1.7, 1.5, col, 12)
            t.poly([(fx - 4, fy), (fx + 3, fy), (fx + 3, fy - 3), (fx - 3, fy - 2)], col)
        return f

    # the cage
    def cell(t):
        t.poly([(-10, 14), (-10, -10), (-6, -14), (6, -14), (10, -10), (10, 14)], CELL)

    def captive(t):
        c = p["captive"]
        hx_, hy_ = (-2 - (1 if c else 0), -7 - (1 if c == 2 else 0))
        t.ell(hx_ - 2.3, hy_ - 2.3, hx_ + 2.3, hy_ + 2.3, CAPTIVE)
        t.poly([(-3, -4), (1, -3), (2, 4), (1, 12), (-3, 12), (-4, 3)], CAPTIVE)
        if c:   # hands up on the bars
            t.poly([(-4, -3), (-2, -3), (-6, -9), (-8, -9)], CAPTIVE)

    def frame_(t):   # two iron posts, the roof and the floor plates
        t.rect(-12, -11, -10, 15, BARS)
        t.rect(10, -11, 12, 15, BARS)
        t.poly([(-13, 14), (13, 14), (12, 17), (-12, 17)], BARS)
        t.poly([(-7, -16), (7, -16), (11, -11), (-11, -11)], BARS)

    def body(t):   # a gaunt stooped torso, the back bent under the load
        t.poly([U(11, 20), U(15, 15), U(21, 14), U(25, 20), U(25, 31), U(22, 37), U(15, 37), U(13, 30)], GAOL)

    hx, hy = U(10, 15)

    def head(t):   # big, pushed forward of the shoulders
        t.ell(hx - 7, hy - 7, hx + 6, hy + 6, GAOL)

    def muzzle(t):
        t.poly([(hx - 8, hy + 1), (hx, hy), (hx + 1, hy + 6), (hx - 7, hy + 6)], BARS)

    ne, nf = A(p["near_elbow"]), A(p["near_fist"])
    fe, ff = A(p["far_elbow"]), A(p["far_fist"])
    near_arm = (limb([U(15, 19), ne, nf], 2.0, 1.7, GAOL, (nf[0], nf[1], 2.8, 2.5)), True, True, T)
    far_arm = (limb([U(22, 18), fe, ff], 1.8, 1.6, GAOL_FAR, (ff[0], ff[1], 2.4, 2.2)), True, True, T)
    far_leg = (leg(U(20, 36), p["far_foot"], GAOL_FAR), True, True, T)
    near_leg = (leg(U(16, 36), p["near_foot"], GAOL), True, True, T)
    cage = [(cell, False, True, CT), (captive, True, True, CT), (frame_, True, True, CT)]
    if p["straps"]:   # on his back: the cage behind everything, the arms over the head
        order = cage + [far_leg, far_arm, (body, True, True, T), near_leg, (head, True, True, T), (muzzle, True, True, T), near_arm]
    elif p["free"] and not p["arm_back"]:   # the leap: arms down to the cage under the head, the near one over it all
        order = [far_leg, far_arm] + cage + [(body, True, True, T), near_leg, (head, True, True, T), (muzzle, True, True, T), near_arm]
    else:             # off his back: the far arm behind the cage, the near arm behind the head
        order = [far_leg, far_arm] + cage + [(body, True, True, T), near_leg, near_arm, (head, True, True, T), (muzzle, True, True, T)]
    img = Image.new("RGBA", (W, CH4 + top))
    for part in order:
        fn, sh, ol, TT = part
        if fn is head and p["straps"]:   # the chains run from the cage over his shoulder and round his waist
            m0 = TDraw(img, T)
            for (x0, y0), (x1, y1) in ((U(17, 16), CT_inv(ccx, ccy, ca, sa, -11, -7)), (U(20, 29), CT_inv(ccx, ccy, ca, sa, -11, 9))):
                n = max(2, int(math.hypot(x1 - x0, y1 - y0)))
                for k in range(n + 1):
                    u = k / n
                    m0.point((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + 1.5 * math.sin(math.pi * u)),
                             RAMPS[CHAIN][0] if k % 2 else RAMPS[CHAIN][2])
        img = tpart(img, fn, TT, shade=sh, outline=ol)
        if fn is frame_:   # the bars and a band across them, the lit edge of the near post
            cm = TDraw(img, CT)
            for bx in (-7, -4, -1, 2, 5, 8):
                cm.line([(bx, -10), (bx, 13)], RAMPS[BARS][1])
                cm.point((bx, -10), RAMPS[BARS][0])
            cm.line([(-10, 1), (10, 1)], RAMPS[BARS][1])
            cm.line([(-11, -11), (-11, 14)], RAMPS[BARS][0])
            if p["captive"] == 2:
                cm.point((-4, -6), OUT); cm.point((-4, -5), OUT)
    m = TDraw(img, T)
    m.point((hx - 5, hy - 2), hexc("#f0ecd8")); m.point((hx - 4, hy - 2), OUT)
    m.line([(hx - 6, hy - 3), (hx - 3, hy - 3)], RAMPS[GAOL][2])
    m.line([(hx - 7, hy + 4), (hx, hy + 4)], RAMPS[BARS][2])
    m.point((hx - 1, hy + 2), RAMPS[BARS][0]); m.point((hx - 6, hy + 2), RAMPS[BARS][0])
    m.line([(hx + 1, hy - 3), (hx + 3, hy + 1)], RAMPS[GAOL][2])   # the ear
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-5 Eye Courtier (Придворный Глаз)

LIVERY = ramp("#b47a88", "#86525f", "#5a3440")      # dusky flesh-rose court livery, the hall's walls of flesh
SLEEVE_R = ramp("#d4a0ac", "#a8707e", "#764654")    # the near sleeve, a step lighter than the robe behind it
RUFF = ramp("#f2eadc", "#cfc4b0", "#948870")        # a starched ruff, bone white
TRAY = ramp("#d4d2dc", "#a09eae", "#6a6878")        # a tarnished silver platter
GLOVE = ramp("#e4dcd8", "#b8acac", "#7c7072")       # pale kid gloves
COURT_SHOE = ramp("#6a4a52", "#4a3038", "#2e1e24")
SOCKET = hexc("#5a2e3a")                            # a socket's dark (mid-dark rose, not black)
EYE_W = hexc("#f6f0e6")
IRISES = [hexc("#e0a030"), hexc("#4fa6b8"), hexc("#e0405a"), hexc("#7ab050"), hexc("#9a7ad8"), hexc("#c07840")]
ECW, ECH = 28, 43        # the still sprite; body column 15

COURTIER_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(18, 27), near_hand=(9, 22),     # the elbow back at his side, the forearm forward and up, palm up
    tray=(7, 20), tray_turn=0,                  # the platter's centre and its tilt (degrees, + tips the front down)
    tray_eyes=3,          # eyes still lying on the platter
    stare=0,              # 0 calm, 1 every eye wide (the telegraph)
    blink=(),             # indices of MASK_EYES shut this frame (they blink out of step)
    hem=0,                # the robe's hem swinging (walk)
    near_foot=(7, 43), far_foot=(18, 43),
    alpha=1.0,
)

# the stolen eyes set in the mask, relative to its centre: x, y of the white's left pixel, width, height, iris colour
MASK_EYES = [(-4, -3, 3, 2, 0), (1, -5, 2, 1, 1), (1, -1, 3, 2, 2), (-4, 2, 2, 1, 4), (0, 4, 2, 1, 3)]


def courtier_frame(p=COURTIER_IDLE, W=ECW, ox=0):
    """A courtier of the Eyeless Sovereign in profile to the left: tall and thin in a long flesh-rose livery to the
    floor, a starched bone-white ruff, his face a bone mask studded with five stolen eyes of different colours under a
    livery cap; he carries a silver platter on his gloved palm with more eyes on it, offering them. The far arm hides
    behind him."""
    p = {**COURTIER_IDLE, **p}
    top = 0 if W == ECW else 14
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):   # a point of the upper body: down to the waist it leans and bobs as one piece (whole pixels, so
        # mask, ruff and arm never slip against each other); the hem stays on the floor
        k = 1.0 if y <= 31 else 0.0
        return (x + rnd(lx * k), y + rnd(b * k))

    mx, my = U(13, 8)     # the mask's centre

    def cap(t):   # a close livery cap over the back of his head, behind the mask
        t.ell(mx - 2, my - 7.5, mx + 8, my + 5, LIVERY)

    def mask(t):   # an oval of bone, flat-faced, a blunt chin
        t.poly([(mx - 5, my - 4), (mx - 3, my - 6.5), (mx + 1, my - 7), (mx + 4, my - 5), (mx + 5, my - 1),
                (mx + 4, my + 4), (mx + 2, my + 6.5), (mx - 3, my + 6.5), (mx - 5.5, my + 3), (mx - 6, my)], MASK)

    def robe(t):   # narrow shoulders, widening to the floor; the hem swings with the walk
        h = p["hem"]
        t.poly([U(12, 17), U(16, 16), U(20, 17), U(22, 22), U(23, 31), (25 + h, 42), (19, 42.5), (11, 42.5),
                (6 + h, 42), U(8, 31), U(10, 22)], LIVERY)

    def far_foot(t):
        fx, fy = p["far_foot"]
        t.poly([(fx - 3, fy - 1), (fx + 2, fy - 1), (fx + 2, fy - 2.5), (fx - 1, fy - 2.5)], COURT_SHOE)

    def near_foot(t):   # a pointed court shoe peeking under the hem
        fx, fy = p["near_foot"]
        t.poly([(fx - 4, fy - 1), (fx + 3, fy - 1), (fx + 3, fy - 3), (fx - 1, fy - 3)], COURT_SHOE)

    def ruff(t):   # a starched ring round the neck under the chin
        cx, cy = U(15, 16.5)
        t.ell(cx - 6, cy - 2, cx + 6, cy + 2, RUFF)

    sh = U(16, 20)
    el, hd = U(*p["near_elbow"]), U(*p["near_hand"])

    def arm(t):   # sleeve and forearm one shape, the elbow a knob sticking out at his side
        tube(t, [sh, el], 2.0, 1.9, SLEEVE_R, 12)
        t.ell(el[0] - 2.1, el[1] - 2.1, el[0] + 2.1, el[1] + 2.1, SLEEVE_R)
        tube(t, [el, hd], 1.9, 1.6, SLEEVE_R, 12)

    def hand(t):   # the gloved hand, palm up under the platter
        t.ell(hd[0] - 2.2, hd[1] - 1.5, hd[0] + 1.6, hd[1] + 1.5, GLOVE)

    def cuff(t):   # a lace cuff at the wrist, the ruff's white
        u = 0.78
        x, y = el[0] + (hd[0] - el[0]) * u, el[1] + (hd[1] - el[1]) * u
        t.ell(x - 1.3, y - 2.2, x + 1.3, y + 2.2, RUFF)

    tx, ty = U(*p["tray"])
    ta = math.radians(p["tray_turn"])

    def TR(x, y):   # the platter's own coordinates (centre 0,0), tipped about its centre
        return (tx + x * math.cos(ta) + y * math.sin(ta), ty - x * math.sin(ta) + y * math.cos(ta))

    def tray(t):   # an oval platter seen a little from above
        t.poly([TR(-5.5, 0), TR(-4, -1.2), TR(4, -1.2), TR(5.5, 0), TR(4, 1.2), TR(-4, 1.2)], TRAY)

    tray_eyes = [(-3, -2), (0.5, -2.4), (3.5, -2)][:p["tray_eyes"]]

    def eyeballs(t):   # loose eyes lying on the platter
        for ex, ey in tray_eyes:
            x, y = TR(ex, ey)
            t.ell(x - 1.5, y - 1.5, x + 1.5, y + 1.3, RUFF)

    img = Image.new("RGBA", (W, ECH + top))
    for fn, ol in ((far_foot, True), (cap, True), (robe, True), (near_foot, True), (mask, True), (ruff, True),
                   (arm, True), (cuff, True), (tray, True), (eyeballs, True), (hand, True)):
        img = tpart(img, fn, T, outline=ol)
    m = TDraw(img, T)
    # a bone-white placket down the robe's front with eye buttons, a fold down the back
    for y in (23, 28, 33, 38):
        x = U(11, min(y, 31))[0] - (y - 22) * 0.12
        m.point((x, U(0, y)[1] if y <= 31 else y), SOCKET); m.point((x, (U(0, y)[1] if y <= 31 else y) - 1), RAMPS[RUFF][1])
    m.line([U(19, 22), U(21, 31), (21.5, 41)], RAMPS[LIVERY][2])
    cx, cy = U(15, 16.5)   # the ruff's pleats
    for k in range(-4, 6, 2):
        m.point((cx + k, cy + 1), RAMPS[RUFF][2])
    # the stolen eyes: the lid's shadow over the white, the iris with its pupil; in the stare every eye opens a row
    for ex, ey, w, h, ci in MASK_EYES:
        x0, y0 = rnd(mx + ex), rnd(my + ey)
        hh = h + p["stare"]
        ya = y0 - p["stare"]
        if MASK_EYES.index((ex, ey, w, h, ci)) in p["blink"]:   # shut: the lid down over it, a dark lash line
            for yy in range(ya, ya + hh):
                m.line([(x0, yy), (x0 + w - 1, yy)], RAMPS[MASK][1])
            m.line([(x0, ya + hh - 1), (x0 + w - 1, ya + hh - 1)], SOCKET)
            continue
        m.line([(x0, ya - 1), (x0 + w - 1, ya - 1)], SOCKET)            # the socket round it
        m.line([(x0, ya + hh), (x0 + w - 1, ya + hh)], RAMPS[MASK][2])
        for yy in range(ya, ya + hh):
            m.point((x0 - 1, yy), SOCKET); m.point((x0 + w, yy), RAMPS[MASK][2])
            m.line([(x0, yy), (x0 + w - 1, yy)], EYE_W)
        ix = x0 + (1 if w == 3 else 0)
        m.line([(ix, ya + hh - min(h, 2)), (ix, ya + hh - 1)], IRISES[ci])
        if h == 2:
            m.point((ix, ya + hh - 1), SOCKET)   # the pupil
    for ex, ey in tray_eyes:   # an iris on each loose eye, looking every way
        x, y = TR(ex, ey)
        m.point((x - 1, y), IRISES[(int(ex) + 3) % 6])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-5 Lidless Eye (Безвекий глаз), flyer

SCLERA = ramp("#f4ece2", "#d8cabc", "#a89488")      # the eye's white, a little bloodshot
SKIN_W = ramp("#d49aa0", "#a86c78", "#784652")      # the skin wings it grew, raw flesh-pink
SKIN_WF = ramp("#a86c78", "#865460", "#5a3440")
NERVE = ramp("#e0a0a4", "#b8707a", "#844854")       # the torn optic nerve trailing behind
VEIN = hexc("#d0606e")
LIRIS = ramp("#f07070", "#c83848", "#8a2034")       # a red iris
PUPIL = hexc("#2a1424")
LEW, LEH = 24, 20        # the still sprite; body column 12

LIDLESS_IDLE = dict(
    dx=0, dy=0,
    flap=0,               # wing angle (degrees): + up, - down
    look=(-2, 0),         # the iris's offset from the ball's centre (it looks ahead, to the left)
    pupil=1,              # 1 normal, 2 dilated (the stare), 0 a pinprick
    nerve=0,              # the nerve's sway
    squash=0,             # the ball squashed along x (the ram's hit)
    alpha=1.0,
)


def lidless_frame(p=LIDLESS_IDLE, W=LEW, ox=0):
    """A stolen eye that grew wings: a bloodshot ball with no lids, a red iris looking ahead (left), two wings of raw
    skin on thin finger-bones growing from its top, the torn optic nerve trailing behind it like a tail."""
    p = {**LIDLESS_IDLE, **p}
    top = 0 if W == LEW else 8
    cx, cy = 12 + p["dx"], 13 + p["dy"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    # a bat's wing of raw skin: the arm bone up to a wrist, three finger-bones out to the tips, the membrane between
    # them scalloped; side -1 spreads left, +1 right. `flap` turns the whole wing about its root.
    WING = [(3, -5), (9, -6), (10, -1), (7, 1), (4, 1)]   # wrist, tips (relative to the root, spreading right)

    def wing_pts(root, side, ang):
        a = math.radians(ang)
        ca, sa = math.cos(a), math.sin(a)
        return [(root[0] + side * (x * ca + y * sa), root[1] + (-x * sa + y * ca)) for x, y in WING]

    def wing(root, side, col, ang):
        def f(t):
            wr, t1, t2, t3, back = wing_pts(root, side, ang)
            def notch(q, r):   # the membrane's edge sags in between two tips
                return ((q[0] + r[0]) / 2 + (wr[0] - (q[0] + r[0]) / 2) * 0.3, (q[1] + r[1]) / 2 + (wr[1] - (q[1] + r[1]) / 2) * 0.3)
            t.poly([root, wr, t1, notch(t1, t2), t2, notch(t2, t3), t3, back], col)
        return f

    def bones(img, root, side, ang, col):
        wr, t1, t2, t3, back = wing_pts(root, side, ang)
        m0 = TDraw(img, T)
        m0.line([root, wr], col)
        for q in (t1, t2, t3):
            m0.line([wr, q], col)

    def nerve(t):   # from the back of the ball, curling down behind it, thinning to a torn end
        sw = p["nerve"]
        pts = [(cx + 4, cy + 2), (cx + 7, cy + 4 + sw * 0.5), (cx + 9 + sw, cy + 6), (cx + 9 + sw * 1.5, cy + 7)]
        tube(t, pts, 1.5, 0.8, NERVE, 14)

    def ball(t):
        sq = p["squash"]
        t.ell(cx - 5.5 + sq, cy - 5.5 - sq * 0.5, cx + 5.5 - sq * 0.3, cy + 5.5 + sq * 0.5, SCLERA)

    fl = p["flap"]
    rf, rn = (cx - 2, cy - 4), (cx + 2, cy - 4)
    img = Image.new("RGBA", (W, LEH + top))
    img = tpart(img, wing(rf, -1, SKIN_WF, fl), T)
    bones(img, rf, -1, fl, RAMPS[SKIN_WF][2])
    img = tpart(img, nerve, T)
    img = tpart(img, ball, T)
    img = tpart(img, wing(rn, 1, SKIN_W, fl), T)
    bones(img, rn, 1, fl, RAMPS[SKIN_W][2])
    m = TDraw(img, T)
    lx_, ly_ = cx + p["look"][0], cy + p["look"][1]
    # the veins on the white, running in from the back
    for pts in (((cx + 5, cy - 1), (cx + 3, cy - 2), (cx + 2, cy - 4)), ((cx + 4, cy + 3), (cx + 2, cy + 3), (cx + 1, cy + 4))):
        m.line(pts, VEIN)
    # the iris: a disc of red with a lit rim top left, the pupil in its middle, a glint
    ir = 2.4
    t2 = TCanvas(img.width, img.height, T)
    t2.ell(lx_ - ir, ly_ - ir, lx_ + ir, ly_ + ir, LIRIS)
    autoshade(t2)
    img.alpha_composite(t2.img)
    m = TDraw(img, T)
    pr = p["pupil"]
    if pr == 0:
        m.point((lx_, ly_), PUPIL)
    elif pr == 1:
        m.rectangle((lx_ - 0.5, ly_ - 0.5, lx_ + 0.5, ly_ + 0.5), PUPIL)
    else:
        t3 = TCanvas(img.width, img.height, T)
        t3.ell(lx_ - 1.9, ly_ - 1.9, lx_ + 1.9, ly_ + 1.9, PUPIL)
        img.alpha_composite(t3.img)
        m = TDraw(img, T)
    m.point((lx_ - 1, ly_ - 2), hexc("#ffffff"))
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-5 Spine Crawler (Позвонковый ползун)

VERT = ramp("#ece0c6", "#bfae90", "#857660")        # old yellowed bone, apart from the courtier's white ruff
VERT_FAR = ramp("#bfae90", "#9a8a70", "#66594a")
SINEW = ramp("#c88088", "#985460", "#66343e")       # raw sinew between the bones, the hall's flesh
SPW, SPH = 44, 26        # the still sprite; body column 22, floor row 25

SPINE_IDLE = dict(
    # the body from the skull back, low along the floor; the long tail from the body's end, coiled up over the back
    body=[(6, 19), (13, 18.5), (20, 18), (27, 18.5), (33, 18.5)],
    tail=[(39, 14), (41, 8), (38, 3), (32, 2), (28, 5), (29, 9)],
    nb=7, nt=8,           # vertebrae along the body (the skull first) and along the tail
    legs=0,               # the walk's phase (0..5)
    jaw=0,                # the skull's jaw open (pixels)
    tuck=0,               # legs folded up against the body (0..1), for the roll
    ring=None,            # (cx, cy, spin degrees): curled into a wheel instead
    sink=0,               # the dead body settling onto the floor
    alpha=1.0,
)


def spine_points(p):
    """The vertebrae's centres and radii, skull first, then the body, then the tail to its tip."""
    nb, nt = p["nb"], p["nt"]
    n = nb + nt
    if p["ring"]:
        cx, cy, spin = p["ring"]
        out = []
        for k in range(n):   # round the wheel, the skull tucked against the tail's tip
            a = math.radians(spin) + k * math.tau / (n + 0.8)
            out.append((cx + 6.5 * math.cos(a), cy + 6.5 * math.sin(a)))
    else:
        body = along(p["body"], nb - 1)
        body = [p["body"][0]] + [(x, y) for x, y in body]
        tail = along([p["body"][-1]] + p["tail"], nt)
        out = [(x, y + p["sink"] * (0.3 if k < nb else 1.0)) for k, (x, y) in enumerate(body + tail)]
    rad = [2.3 - 0.9 * k / (nb - 1) for k in range(nb)] + [1.3 - 0.7 * k / (nt - 1) for k in range(nt)]
    return out, rad


def spine_frame(p=SPINE_IDLE, W=SPW, ox=0):
    """A centipede of vertebrae crawling to the left, out of the hall's columns: a small human skull for a head, a
    long chain of yellowed vertebrae strung on raw sinew, each with a spike on top and a pair of rib-legs under it,
    the tail of small bones curled up over its back like a scorpion's, ready to lash out far ahead of it."""
    p = {**SPINE_IDLE, **p}
    top = 0 if W == SPW else 12
    floor = SPH - 1

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    pts, rad = spine_points(p)
    n = len(pts)
    nb = p["nb"]

    def tangent(k):
        a, b = pts[max(0, k - 1)], pts[min(n - 1, k + 1)]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)

    def leg(k, side):
        x, y = pts[k]
        tx, ty = tangent(k)
        ph = (p["legs"] + k * 2 + (3 if side else 0)) % 6
        swing = [0, 1, 2, 1.5, 0.5, -0.5][ph] * 1.2 - 0.8
        lift = [0, 0, 0, 1, 1.5, 1][ph]
        fx = x - 1.5 + swing + (1 if side else 0)
        fy = floor - lift
        tk = p["tuck"]
        knee = (x - 2.2 + (1 if side else 0), y + rad[k] + 1.2)
        fx, fy = fx + (x - fx) * tk, fy + (y + rad[k] - fy) * tk
        knee = (knee[0] + (x + 1 - knee[0]) * tk, knee[1] + (y + 1 - knee[1]) * tk)
        col = RAMPS[VERT_FAR][2] if side else RAMPS[VERT][1]

        def f(t):   # a thin rib bent at a low knee, its tip on the floor
            t.line([(x, y + rad[k] * 0.5), knee], col, 1)
            t.line([knee, (fx, fy)], col, 1)
        return f

    def sinew(t):   # one strand of raw sinew threading every bone
        tube(t, pts, rad[0] * 0.7, max(0.6, rad[-1] * 0.6), SINEW, 60)

    def vertebra(k):
        x, y = pts[k]
        r = rad[k]
        tx, ty = tangent(k)
        nx, ny = ty, -tx   # the side of the spine away from the floor (up when it crawls left)
        if nx * 0 + ny > 0:
            nx, ny = -nx, -ny

        def f(t):   # the round body of the bone and its spike, raked back (the tail's small bones have none)
            t.ell(x - r, y - r * 0.9, x + r, y + r * 0.9, VERT)
            if k >= nb:
                return
            sx, sy = x + nx * (r + 1.6) + tx * 1.0, y + ny * (r + 1.6) + ty * 1.0
            t.poly([(x - tx * r * 0.5 + nx * r * 0.5, y - ty * r * 0.5 + ny * r * 0.5),
                    (x + tx * r * 0.5 + nx * r * 0.5, y + ty * r * 0.5 + ny * r * 0.5), (sx, sy)], VERT)
        return f

    sx_, sy_ = pts[0]
    jw = p["jaw"]

    def skull(t):   # a small human skull facing left: the round cranium, the brow, the cheek, a jaw under it
        t.ell(sx_ - 3, sy_ - 4.5, sx_ + 3.5, sy_ + 1.5, VERT)
        t.poly([(sx_ - 4.5, sy_ - 1), (sx_ - 1, sy_ - 1.5), (sx_ + 1, sy_ + 2.5), (sx_ - 4, sy_ + 2.5)], VERT)

    def jaw(t):
        t.poly([(sx_ - 4.5, sy_ + 2.5 + jw), (sx_ + 1, sy_ + 2.5), (sx_ + 1.5, sy_ + 4 + jw * 0.5), (sx_ - 4, sy_ + 4 + jw)], VERT)

    img = Image.new("RGBA", (W, SPH + top))
    legs_on = not p["ring"] or p["tuck"] < 1
    if legs_on:
        for k in range(1, nb):
            img = tpart(img, leg(k, True), T, shade=False, outline=False)
    img = tpart(img, sinew, T)
    for k in range(n - 1, 0, -1):
        img = tpart(img, vertebra(k), T)
    if legs_on:
        for k in range(1, nb):
            img = tpart(img, leg(k, False), T, shade=False, outline=False)
    def barb(t):   # the tail's tip: a hooked barb of bone pointing on the way the tail curls
        (ax, ay), (bx, by) = pts[-2], pts[-1]
        d = math.hypot(bx - ax, by - ay) or 1
        ux, uy = (bx - ax) / d, (by - ay) / d
        t.poly([(bx - uy * 1.6, by + ux * 1.6), (bx + uy * 1.6, by - ux * 1.6), (bx + ux * 3.5 - uy * 1.2, by + uy * 3.5 + ux * 1.2)], VERT)

    img = tpart(img, barb, T)
    img = tpart(img, jaw, T)
    img = tpart(img, skull, T)
    m = TDraw(img, T)
    m.rectangle((sx_ - 2.5, sy_ - 2, sx_ - 1.5, sy_ - 1), SOCKET)      # the eye socket, a red spark in it
    m.point((sx_ - 2.5, sy_ - 1), EYE)
    m.point((sx_ - 4, sy_ + 0.5), SOCKET)                                # the nose hole
    for x in range(-4, 1, 2):                                           # teeth
        m.point((sx_ + x, sy_ + 2.5), RAMPS[VERT][0])
        m.point((sx_ + x + 1, sy_ + 2.5), SOCKET)
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-5 Tear Bearer (Слёзный подносчик)

GREYSKIN = ramp("#d4ccd0", "#a49aa4", "#726874")    # a servant's grey skin, never in the sun
SMOCK = ramp("#b49a62", "#86703e", "#5a4828")       # a sackcloth smock, dull ochre
SMOCK_FAR = ramp("#86703e", "#6a5832", "#46381e")
BASIN = ramp("#d8a070", "#a8704a", "#70462c")       # a beaten copper basin
ACID = ramp("#eef8a8", "#bcd860", "#7c9a38")        # the tears gone acid: sickly yellow-green
TBW, TBH = 28, 30        # the still sprite; body column 15, floor row 29

TEAR_IDLE = dict(
    bob=0, lean=0,
    near_elbow=(18, 20), near_hand=(12, 19),    # the elbow back at his side, the hand on the basin's near rim
    bowl=(6, 17), bowl_turn=0,                  # the basin's centre and its tip (degrees, + tips the front down)
    level=1,              # the tears in the basin: 0 empty, 1 full
    slosh=0,              # the surface tilting with the walk (-1, 0, 1)
    head=0,               # the head bowed further (pixels)
    near_foot=(11, 29), far_foot=(18, 29),
    alpha=1.0,
)


def tear_frame(p=TEAR_IDLE, W=TBW, ox=0):
    """A small servant of the hall in profile to the left: hunched, in a sackcloth smock to the knees, a big bald
    grey head bowed over the copper basin he carries in front of him; his eyes are gone and the empty sockets weep
    into the basin, the tears turned to acid, yellow-green. The far arm is hidden behind the basin."""
    p = {**TEAR_IDLE, **p}
    top = 0 if W == TBW else 14
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):   # the upper body bobs and leans as one piece, in whole pixels; the feet stay put
        return (x + 2 + rnd(lx), y + rnd(b))

    def leg(hip, foot, col):
        fx, fy = foot

        def f(t):   # a short thin shin under the smock, a bare flat foot
            tube(t, [hip, (fx + 1, fy - 2)], 1.3, 1.2, col, 10)
            t.poly([(fx - 2.5, fy), (fx + 2, fy), (fx + 2, fy - 2), (fx - 1, fy - 2)], col)
        return f

    def torso(t):   # hunched: the back rounded high behind the head
        t.poly([U(10, 13), U(14, 11), U(18, 12), U(20, 16), U(20, 21), U(18, 24), U(10, 24), U(9, 18)], SMOCK)

    hem = 24 if b < 4 else 28   # sunk onto the floor the skirt lies round him

    def smock(t):   # the skirt of the smock to the knees, flaring
        t.poly([U(9, 20), U(20, 20), (23 + lx * 0.5, hem), (21, hem + 1), (18, hem), (15, hem + 1), (12, hem), (10 + lx * 0.5, hem)], SMOCK)

    hx, hy = U(9, 8 + p["head"])

    def head(t):   # big and bald, bowed forward over the basin: the skull, a heavy brow, a long nose, the chin
        t.ell(hx - 4, hy - 5, hx + 5, hy + 4, GREYSKIN)
        t.poly([(hx - 5, hy - 2), (hx - 2, hy - 2), (hx - 1, hy + 5), (hx - 4, hy + 5), (hx - 4, hy + 3),
                (hx - 6, hy + 2), (hx - 4.5, hy)], GREYSKIN)

    tx, ty = U(*p["bowl"])
    ta = math.radians(p["bowl_turn"])

    def BT(x, y):   # the basin's own coordinates, tipped about its centre
        return (tx + x * math.cos(ta) + y * math.sin(ta), ty - x * math.sin(ta) + y * math.cos(ta))

    def basin(t):   # a wide shallow basin seen a little from above: the rim's oval, the bowl under it
        t.poly([BT(-6.5, 0), BT(-6, -1.5), BT(6, -1.5), BT(6.5, 0), BT(4.5, 3.5), BT(-4.5, 3.5)], BASIN)

    def tears(t):   # the surface inside the rim, level with it when full
        if p["level"] <= 0 or abs(p["bowl_turn"]) > 35:
            return
        sl = p["slosh"] * 0.6
        t.poly([BT(-5, -0.3 - sl), BT(-4, -1), BT(4, -1), BT(5, -0.3 + sl), BT(4, 0.4), BT(-4, 0.4)], ACID)

    sh = U(14, 14)
    el, hd = U(*p["near_elbow"]), U(*p["near_hand"])

    def arm(t):   # a thin bare arm: upper arm down his side, the elbow a knob behind, the forearm forward
        tube(t, [sh, el], 1.4, 1.3, SMOCK, 12)
        t.ell(el[0] - 1.4, el[1] - 1.4, el[0] + 1.4, el[1] + 1.4, GREYSKIN)
        tube(t, [el, hd], 1.1, 1.0, GREYSKIN, 12)
        t.ell(hd[0] - 1.5, hd[1] - 1.3, hd[0] + 1.3, hd[1] + 1.5, GREYSKIN)

    img = Image.new("RGBA", (W, TBH + top))
    for fn, sh_ in ((leg(U(16, 24), p["far_foot"], SMOCK_FAR), True), (torso, True), (leg(U(11, 24), p["near_foot"], GREYSKIN), True),
                    (smock, True), (head, True), (basin, True), (tears, True), (arm, True)):
        img = tpart(img, fn, T, shade=sh_)
    m = TDraw(img, T)
    # the face: an empty socket, the tear streak running down the cheek, a downturned mouth, the ear
    m.line([(hx - 4, hy - 2), (hx - 2, hy - 2)], RAMPS[GREYSKIN][2])   # the brow's shadow
    m.point((hx - 3, hy - 1), SOCKET); m.point((hx - 2, hy - 1), SOCKET)   # the empty socket
    m.line([(hx - 3, hy), (hx - 3, hy + 2)], ACID)                        # the tear running down the cheek
    m.point((hx - 3, hy + 3), RAMPS[ACID][0])
    m.point((hx - 5, hy + 3), RAMPS[GREYSKIN][2]); m.point((hx - 4, hy + 4), RAMPS[GREYSKIN][2])   # a sad mouth
    m.line([(hx + 2, hy - 1), (hx + 3, hy + 1)], RAMPS[GREYSKIN][2])   # the ear
    if abs(p["bowl_turn"]) <= 35:   # the basin's beaten rim, lit, round the tears
        m.line([BT(-6, 1), BT(3, 1)], RAMPS[BASIN][0])
    if p["level"] > 0 and abs(p["bowl_turn"]) <= 35:   # a lit glint on the tears
        x, y = BT(-2, -0.6)
        m.point((x, y), RAMPS[ACID][0])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 1-5 Eye Hoarder (Глазной Скупщик), heavy

LARD = ramp("#e0bca4", "#b48c7e", "#7c5c5a")        # waxy lard skin
LARD_ARM = ramp("#ecccb4", "#c49c8a", "#8a6862")    # the near arm, a step lighter than the belly behind it
LARD_FAR = ramp("#b48c7e", "#8e6c64", "#5e4446")
SASH_H = ramp("#7c8aa0", "#546078", "#363e52")      # a merchant's slate sash
BRASS = ramp("#f0d488", "#b8924c", "#74582c")       # the loupe, old brass
PURSE = ramp("#a07854", "#744f36", "#4a3022")       # the leather purse of eyes
LID = hexc("#6a4448")                               # a shut lid's crease
HDW, HDH = 58, 52        # the still sprite; body column 31, floor row 51

# the stolen eyes grown into his hide: x, y of the centre (on the resting body), size (1 small, 2 big), iris, and
# whether it stays open at rest
HIDE_EYES = [(29, 23, 2, 0, 1), (20, 24, 1, 1, 0), (48, 21, 1, 3, 1), (38, 14, 2, 4, 0), (35, 19, 1, 5, 1),
             (33, 46, 2, 1, 0), (20, 45, 1, 4, 1), (30, 13, 1, 2, 0), (47, 45, 1, 0, 0), (45, 14, 1, 1, 0)]

HOARDER_IDLE = dict(
    bob=0, lean=0,        # the whole mass sinking on its legs / shifted
    swell=0,              # the belly breathing out (pixels)
    shoulder=(42, 21),    # it rolls forward for the slam
    near_elbow=(48, 31), near_palm=(36, 33),    # the short thick arm: the elbow back, the huge palm resting on his belly
    palm=0,               # 0 the palm laid flat on the belly, 1 open and raised, 2 slammed flat on the floor
    maw=0,                # the mouth: 0 a greedy grin, 1 open, 2 slack (dead)
    eyes=0,               # 0 a few open, 1 every one wide (the gaze), -1 all shut
    great=0,              # the great eye in the front of his belly: 0 shut, 1 half open, 2 wide
    flat=0,               # dead: the mass settled onto the floor (0..1)
    near_foot=(26, 51), far_foot=(41, 51),
    alpha=1.0,
)


def hoarder_frame(p=HOARDER_IDLE, W=HDW, ox=0):
    """The hall's buyer of eyes in profile to the left: a bloated ball of waxy lard on two stump legs, no neck, a small
    bald head sunk into the top of it with three chins and a greedy grin, a brass loupe screwed into his eye; stolen
    eyes of every colour have grown into his hide, most of them dozing, and one great eye in the front of his belly
    is shut. A short thick arm with a huge palm lies on the belly; a sash and a purse of eyes at his side. The far arm
    is behind him."""
    p = {**HOARDER_IDLE, **p}
    top = 0 if W == HDW else 22
    b, lx, sw = rnd(p["bob"]), rnd(p["lean"]), p["swell"]

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    fl = p["flat"]

    def U(x, y):   # the mass moves as one piece; dead, it settles onto the floor and spreads
        if fl:
            return (31 + (x - 31) * (1 + fl * 0.3) + lx, 51 - (51 - y) * (1 - fl) + b)
        return (x + lx, y + b)

    def leg(foot, col):
        fx, fy = foot

        def f(t):   # a stump of a leg with a broad foot, its thigh lost in the belly
            t.poly([(fx - 4, fy - 9), (fx + 5, fy - 9), (fx + 4, fy), (fx - 4, fy)], col)
            t.ell(fx - 7, fy - 4, fx + 4, fy + 3, col)
        return f

    def body(t):   # an uneven ball, heavier low and in front
        pts = [(14 - sw, 30), (12 - sw, 36), (14 - sw, 42), (19, 47), (27, 49), (38, 49), (46, 46), (51, 40), (53, 32),
               (51, 23), (46, 15), (39, 10), (31, 9), (23, 12), (17, 19), (15 - sw, 25)]
        t.poly([U(*q) for q in pts], LARD)

    hx, hy = U(22, 10)

    def chins(t):   # the chins spilling over the chest
        t.ell(hx - 7, hy + 2, hx + 7, hy + 9, LARD)

    def head(t):   # small for him: a bald skull, a snub nose, heavy cheeks
        t.ell(hx - 5, hy - 7, hx + 6, hy + 4, LARD)
        t.ell(hx - 7, hy - 1, hx + 5, hy + 6, LARD)
        t.poly([(hx - 5, hy - 3), (hx - 8, hy + 0.5), (hx - 4, hy + 1)], LARD)

    def loupe(t):   # a brass loupe standing out of his eye
        t.poly([(hx - 9, hy - 5), (hx - 4, hy - 4), (hx - 4, hy - 1), (hx - 9, hy - 1)], BRASS)

    def sash(t):   # round the belly under its widest, behind the arm
        t.poly([U(13 - sw, 38), U(26, 41), U(40, 40), U(52, 35), U(51, 40), U(40, 44), U(26, 45), U(14 - sw, 42)], SASH_H)

    def purse(t):   # full of eyes, hanging from the sash
        x, y = U(39, 44)
        t.poly([(x - 2, y - 2), (x + 2, y - 2), (x + 4, y + 3), (x + 2, y + 6), (x - 3, y + 6), (x - 4, y + 3)], PURSE)

    sh = U(*p["shoulder"])
    el, hd = U(*p["near_elbow"]), U(*p["near_palm"])

    def arm(t):   # short and thick, one shape, the elbow a knob; each bone about 12 px in every pose
        tube(t, [sh, el], 3.2, 2.6, LARD_ARM, 16)
        t.ell(el[0] - 2.9, el[1] - 2.9, el[0] + 2.9, el[1] + 2.9, LARD_ARM)
        tube(t, [el, hd], 2.6, 2.2, LARD_ARM, 16)

    def palm(t):   # a huge flat palm with thick fingers
        x, y = hd
        if p["palm"] == 0:      # laid on the belly, the fingers forward
            t.ell(x - 4, y - 4, x + 4, y + 4, LARD_ARM)
            for k, yy in enumerate((-3, 0, 3)):
                tube(t, [(x - 2, y + yy), (x - 8 + abs(yy) * 0.4, y + yy * 1.2 + 1)], 1.6, 1.2, LARD_ARM, 8)
        elif p["palm"] == 1:    # raised, the fingers up and spread
            t.ell(x - 4.5, y - 4, x + 4.5, y + 4, LARD_ARM)
            for dx, l in ((-5, 8), (-1.5, 11), (2, 11), (5.5, 9)):
                tube(t, [(x + dx * 0.6, y - 2), (x + dx * 1.2, y - l)], 1.6, 1.3, LARD_ARM, 8)
        else:                   # flat on the floor, the fingers ahead
            t.poly([(x - 10, y + 2), (x - 9, y), (x - 2, y - 3), (x + 4, y - 2), (x + 5, y + 2)], LARD_ARM)

    img = Image.new("RGBA", (W, HDH + top))
    for fn in (leg(p["far_foot"], LARD_FAR), body, leg(p["near_foot"], LARD), sash, purse, chins, head, loupe):
        img = tpart(img, fn, T)
    m = TDraw(img, T)

    def eye(x, y, size, iris, is_open):
        x, y = rnd(x), rnd(y)
        w = 2 if size == 1 else 3
        if not is_open:
            m.line([(x - w + 1, y), (x - w + 2, y + 1), (x + w - 2, y + 1), (x + w - 1, y)], LID)
            return
        h = 1 if size == 1 else 2
        m.line([(x - w + 1, y - h), (x + w - 1, y - h)], LID)
        for yy in range(y - h + 1, y + h):
            m.line([(x - w + 1, yy), (x + w - 1, yy)], EYE_W)
            m.point((x - w, yy), LID); m.point((x + w, yy), LID)
        m.line([(x - w + 1, y + h), (x + w - 1, y + h)], RAMPS[LARD][2])
        m.rectangle((x - 1, y - h + 1, x - 1 + (1 if size == 2 else 0), y + h - 1), IRISES[iris])
        if size == 2:
            m.point((x - 1, y), SOCKET)

    for x, y, size, iris, rest in HIDE_EYES:
        x, y = U(x, y)
        eye(x, y, size, iris, p["eyes"] == 1 or (p["eyes"] == 0 and rest))
    # the great eye in the front of the belly, seen from the side
    gx, gy = U(18 - sw, 33)
    if p["great"] == 0:
        m.line([(gx - 4, gy - 1), (gx - 2, gy + 1), (gx + 2, gy + 1), (gx + 5, gy - 1)], LID)
        for dx in (-3, 0, 3):   # the lashes of its shut lid
            m.line([(gx + dx, gy + 2), (gx + dx - (1 if dx < 0 else -1 if dx > 0 else 0), gy + 3)], LID)
    else:
        ry = 2.2 if p["great"] == 1 else 4.2
        img = tpart(img, lambda t: t.ell(gx - 5, gy - ry, gx + 5, gy + ry, SCLERA), T)
        r = min(ry, 2.8)
        img = tpart(img, lambda t: t.ell(gx - 2 - r, gy - r, gx - 2 + r, gy + r, LIRIS), T, outline=False)
        m = TDraw(img, T)
        m.rectangle((gx - 3, gy - 1, gx - 2, gy), PUPIL)
        m.point((gx - 4, gy - 2), hexc("#ffffff"))
    # the face: the loupe's lens, the mouth, the chins' folds, the ear
    m.line([(hx - 9, hy - 5), (hx - 9, hy - 1)], hexc("#bfe6ee") if p["maw"] != 2 else RAMPS[SASH_H][1])
    m.line([(hx - 4, hy - 5), (hx - 1, hy - 5)], RAMPS[LARD][2])
    if p["maw"] == 2:   # dead: gone slack, the corners down, no teeth
        m.line([(hx - 5, hy + 3), (hx - 3, hy + 3)], SOCKET)
        m.point((hx - 6, hy + 4), SOCKET); m.point((hx - 2, hy + 4), SOCKET); m.point((hx - 1, hy + 5), SOCKET)
    elif p["maw"]:
        m.rectangle((hx - 6, hy + 2, hx - 2, hy + 4), SOCKET)
        m.line([(hx - 6, hy + 2), (hx - 3, hy + 2)], RAMPS[RUFF][0])
    else:
        m.line([(hx - 6, hy + 3), (hx - 1, hy + 3), (hx + 1, hy + 1)], SOCKET)
        m.point((hx - 5, hy + 3), RAMPS[RUFF][0]); m.point((hx - 3, hy + 3), RAMPS[RUFF][0])
    m.line([(hx + 3, hy - 2), (hx + 4, hy)], RAMPS[LARD][2])
    # two eyes peeping out of the purse
    x, y = U(39, 44)
    m.point((x - 1, y - 2), EYE_W); m.point((x + 1, y - 2), EYE_W); m.line([(x - 2, y), (x + 2, y)], RAMPS[PURSE][2])
    img = tpart(img, arm, T)
    img = tpart(img, palm, T)
    m = TDraw(img, T)
    if p["palm"] == 0:   # the gaps between the thick fingers
        for yy in (-1.5, 1.5):
            m.line([(hd[0] - 7, hd[1] + yy * 1.2 + 1), (hd[0] - 3, hd[1] + yy)], RAMPS[LARD_ARM][2])
    elif p["palm"] == 2:
        for dx in (-7, -4):
            m.line([(hd[0] + dx, hd[1] - 1), (hd[0] + dx - 1, hd[1] + 1)], RAMPS[LARD_ARM][2])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 2-1 Cinder Wolf (Угольный волк)

SINGED = ramp("#a08878", "#6e5a52", "#453838")      # scorched brown hide (warm, not the Stag's cold charcoal)
SINGED_FAR = ramp("#6e5a52", "#544440", "#352b2c")
ASHFUR = ramp("#e6dcd0", "#b9b0a8", "#80766e")      # pale ash caked on the mane and the back
WFW, WFH = 46, 25        # the still sprite; body column 23, floor row 24

WOLF_IDLE = dict(
    dx=0, bob=0,
    pitch=0,              # the body turned about its middle (degrees, + the head down)
    head=(0, 0),          # the head's offset
    jaw=0,                # the jaw open (pixels)
    ears=0,               # 0 up, 1 laid back
    near_front=(13, 25), far_front=(19, 25), near_hind=(28, 25), far_hind=(34, 25),
    fire=0,               # the burning tail's phase (0..3)
    tail=0,               # 0 carried low behind, 1 streaming straight back (the run)
    glow=1,               # the cracks in the hide alight, the ember in the eye
    blaze=1.0,            # the tail's flame: 1 burning, above swelling, 0 gone out
    alpha=1.0,
)


def wolf_frame(p=WOLF_IDLE, W=WFW, ox=0):
    """A wolf that burned as it ran, in profile to the left: lean, deep in the chest and tucked in the belly, the hide
    scorched brown with a few cracks still glowing, pale ash caked on its mane and along the back, its tail a flame."""
    p = {**WOLF_IDLE, **p}
    top = 0 if W == WFW else 14
    pa = math.radians(p["pitch"])
    ca, sa = math.cos(pa), math.sin(pa)

    def T(x, y):
        return (rnd(x + 3 + ox), rnd(y + top))   # 3: room for the nose

    def U(x, y):   # the body: turned about its middle, then moved, in whole pixels
        x0, y0 = x - 22, y - 13
        return (22 + x0 * ca + y0 * sa + rnd(p["dx"]), 13 - x0 * sa + y0 * ca + rnd(p["bob"]))

    def front(paw, sh, col):
        x, y = paw

        def f(t):   # shoulder, elbow back, a straight forearm, the paw
            s0 = U(*sh)
            el = ((s0[0] + x) / 2 + 1.6, s0[1] + (y - s0[1]) * 0.42)
            tube(t, [s0, el], 2.3, 1.2, col, 10)
            tube(t, [el, (x + 0.5, y - 2)], 1.1, 0.8, col, 10)
            t.poly([(x - 2.5, y), (x + 1.5, y), (x + 1.5, y - 2), (x - 1.5, y - 2)], col)
        return f

    def hind(paw, hp, col):
        x, y = paw

        def f(t):   # a strong thigh, the knee forward, the hock back, the paw
            h0 = U(*hp)
            kn = (h0[0] - 2 + (x - h0[0]) * 0.25, h0[1] + (y - h0[1]) * 0.42)
            hk = (x + 2.2, y - 5)
            tube(t, [h0, kn], 3.0, 1.6, col, 10)
            tube(t, [kn, hk], 1.3, 0.9, col, 10)
            tube(t, [hk, (x + 0.5, y - 1.5)], 0.9, 0.8, col, 8)
            t.poly([(x - 2.5, y), (x + 1.5, y), (x + 1.5, y - 2), (x - 1.5, y - 2)], col)
        return f

    def body(t):   # deep chest, tucked belly, a level back
        t.poly([U(11, 9), U(15, 7), U(22, 8), U(29, 7), U(34, 9), U(34, 13), U(30, 14.5), U(25, 13.5), U(20, 15.5),
                U(15, 15.5), U(12, 13)], SINGED)

    hx, hy = U(8, 8)
    hx, hy = hx + p["head"][0], hy + p["head"][1]

    def neck(t):
        tube(t, [U(15, 11), (hx + 2, hy + 0.5)], 4.2, 3.2, SINGED, 10)

    def ear(dx, col):
        def f(t):
            if p["ears"]:
                t.poly([(hx + dx, hy - 2), (hx + dx + 2, hy - 1), (hx + dx + 5, hy - 4)], col)
            else:
                t.poly([(hx + dx - 1.5, hy - 2), (hx + dx + 2, hy - 2), (hx + dx + 1, hy - 6.5)], col)
        return f

    jw = p["jaw"]

    def jaw(t):
        t.poly([(hx + 1, hy + 2), (hx - 5, hy + 2.5 + jw), (hx - 5, hy + 4 + jw), (hx + 1, hy + 4)], SINGED_FAR)

    def head(t):   # a wedge: the broad skull, the brow's step, a long muzzle
        t.ell(hx - 2.5, hy - 3.5, hx + 4, hy + 3.5, SINGED)
        t.poly([(hx - 1.5, hy - 2), (hx - 4, hy - 0.4), (hx - 8, hy + 0.6), (hx - 8, hy + 1.6), (hx - 5, hy + 2.4), (hx + 1, hy + 3)], SINGED)

    def mane(t):   # tufts of caked ash: round the neck, over the shoulders, thinning along the back
        t.poly([(hx + 3, hy - 3), (hx + 6, hy - 5), U(15.5, 5), U(18, 3.5), U(19, 6), U(22, 5.5), U(23, 7.5), U(27, 8),
                U(20, 8.5), U(19.5, 11), U(17, 10), U(16, 13.5), U(14, 11), U(12, 14), U(11.5, 11), (hx + 3, hy + 3)], ASHFUR)

    def stump(t):   # what is left of the tail under the flame
        tube(t, tail_pts[:2], 1.6, 1.2, SINGED, 6)

    r0 = U(33, 10)
    if p["tail"]:
        tail_pts = [r0, (r0[0] + 3, r0[1] + 0.5), (r0[0] + 7, r0[1] - 0.5), (r0[0] + 12, r0[1] - 1)]
    else:
        tail_pts = [r0, (r0[0] + 2, r0[1] + 1.5), (r0[0] + 4.5, r0[1] + 1), (r0[0] + 6, r0[1] - 2)]

    def flames(img):   # the flame along the tail: tongues rising off its line, yellow at the root, red at the tip
        a_ = np.array(img)
        pts = along(tail_pts[1:], 9 if p["tail"] else 7)
        for k, (x, y) in enumerate(pts):
            u = k / (len(pts) - 1)
            h = p["blaze"] * (3.2 + 4.2 * math.sin(math.pi * (0.25 + 0.6 * u))) * (0.75 + 0.45 * math.sin(k * 2.1 + p["fire"] * math.pi / 2))
            lean = 0.5 if p["tail"] else 0.25
            for q in range(int(h) + 1):
                v = q / max(h, 1)
                X, Y = T(x + q * lean, y - q + 1)
                col = RAMPS[HOT][0] if v < 0.3 else HOT if v < 0.68 else RAMPS[HOT][2]
                if 0 <= X < a_.shape[1] and 0 <= Y < a_.shape[0]:
                    a_[Y, X] = tuple(col[:3]) + (255,)
        return Image.fromarray(a_)

    img = Image.new("RGBA", (W, WFH + top))
    for fn in (hind(p["far_hind"], (30, 11), SINGED_FAR), front(p["far_front"], (17, 13), SINGED_FAR), stump):
        img = tpart(img, fn, T)
    if p["blaze"]:
        img = flames(img)
    for fn in (body, hind(p["near_hind"], (29, 11.5), SINGED), front(p["near_front"], (15, 13), SINGED), neck,
               ear(2.5, SINGED_FAR), jaw, head, ear(0, SINGED), mane):
        img = tpart(img, fn, T)
    m = TDraw(img, T)
    if p["glow"]:   # the cracks: short, broken, along the ribs and the thigh
        for pts in ((U(21, 11), U(22, 13)), (U(24, 10), U(24, 12)), (U(30, 10), U(29, 12))):
            m.line(pts, HOT)
            m.point(pts[0], RAMPS[HOT][0])
    if p["glow"]:
        m.point((hx - 2, hy - 1), RAMPS[HOT][0]); m.point((hx - 1, hy - 1), HOT)   # an ember of an eye
    else:
        m.line([(hx - 2, hy - 1), (hx - 1, hy - 1)], OUT)
    m.line([(hx - 2, hy - 2), (hx, hy - 2)], RAMPS[SINGED][2])
    m.point((hx - 8, hy + 1), OUT); m.point((hx - 8, hy + 0.4), OUT)           # the nose
    m.line([(hx + 1, hy + 2), (hx + 2, hy + 1)], RAMPS[ASHFUR][1])              # ash on the cheek
    m.point((hx, hy + 2), RAMPS[ASHFUR][2])
    if jw:
        m.line([(hx - 6, hy + 3), (hx - 1, hy + 3)], RAMPS[HOT][2])            # embers in the throat
        for x in (-6, -4):
            m.point((hx + x, hy + 3), RAMPS[ASHFUR][0])
        m.point((hx - 5, hy + 2 + jw), RAMPS[ASHFUR][0])
    else:
        m.line([(hx - 6, hy + 2.6), (hx - 1, hy + 2.6)], OUT)
        m.point((hx - 5, hy + 3), RAMPS[ASHFUR][0])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 2-1 Ash Wraith (Пепельный призрак)

SMOKE_FAR = ramp("#9a918a", "#7a716e", "#5a5254")
CHARRED = ramp("#6a5650", "#463a3a", "#2c2428")     # the burnt face
AWW, AWH = 38, 34        # the still sprite; body column 19, it hangs over the floor (a flyer)

ASHW_IDLE = dict(
    dx=0, bob=0,
    head=(0, 0),
    tail=(0, 0, 0),       # sideways shift of the trail at its middle, lower part and tip
    near_hand=(3, 21), far_hand=(0, 16),
    near_elbow=(10, 22), far_elbow=(7, 19),
    eyes=1,               # 1 embers, 2 flared, 0 out
    maw=1,                # 0 shut, 1 a moan, 2 wide open
    burn=0,               # the smouldering hem's phase, None = gone out
    flare=0,              # tongues of fire standing this high along the hem and the back
    lean=0,               # 1 the body laid out flat behind the head (the pass)
    alpha=1.0,
)


def ashw_frame(p=ASHW_IDLE, W=AWW, ox=0):
    """Smoke with a face: a billow of pale ash bowed forward, its burnt face a dark mask with ember eyes and a long
    moaning mouth, two thin arms of smoke reaching ahead, the body trailing off behind into rags whose ends smoulder."""
    p = {**ASHW_IDLE, **p}
    top = 0 if W == AWW else 5

    def T(x, y):
        return (rnd(x + 4 + ox + p["dx"]), rnd(y + top + p["bob"]))

    t1, t2, t3 = p["tail"]
    hx, hy = 11 + p["head"][0], 10 + p["head"][1]

    def arm(sh, el, hd, col):
        def f(t):   # a sleeve of smoke thinning to the wrist, three long fingers hanging
            tube(t, [sh, el, hd], 2.6, 1.0, col, 14)
            for k, (fx, fy) in enumerate(((-3.5, 0.5), (-3, 2.5), (-1, 3.5))):
                t.line([hd, (hd[0] + fx, hd[1] + fy)], col)
        return f

    def trail(t):   # the body: from under the hood back and down into three rags
        if p["lean"]:   # streaming: the rags straight out behind
            t.poly([(8, 14), (8, 21), (14, 25), (19, 24), (25, 27), (25, 24), (33, 25), (28, 21), (35, 18), (27, 17), (20, 13), (14, 12)], ASHFUR)
            return
        t.poly([(8, 13), (6.5, 18), (9, 23), (12 + t1, 27), (13 + t2, 32), (16 + t1, 28), (19 + t3, 33), (21 + t2, 28),
                (27 + t3, 30), (24 + t2, 25), (22 + t1, 20), (20, 14), (16, 10)], ASHFUR)

    def hood(t):   # the billow over the head: three lobes of smoke, blown back
        t.poly([(hx - 7, hy - 4), (hx - 4, hy - 7.5), (hx + 1, hy - 8.5), (hx + 5, hy - 7), (hx + 12, hy - 8), (hx + 8, hy - 4), (hx + 12, hy - 1),
                (hx + 7, hy + 1), (hx + 7, hy + 6), (hx + 1, hy + 9), (hx - 4, hy + 8), (hx - 7, hy + 3)], ASHFUR)

    def face(t):   # the burnt mask set in it, long in the jaw
        t.poly([(hx - 5, hy - 4), (hx - 1, hy - 4.5), (hx + 1, hy - 1), (hx + 0.5, hy + 3), (hx - 2, hy + 6 + p["maw"] / 2), (hx - 4, hy + 5 + p["maw"] / 2),
                (hx - 6, hy)], CHARRED)

    def smoulder(img):   # the rags' ends alight from below (the trail only: drawn before the near arm)
        a = np.array(img)
        if p["lean"]:   # flat out: the rags' ends are at the back, fire streams off each row's last pixel
            for y in range(a.shape[0]):
                xs = np.nonzero(a[y, :, 3])[0]
                if len(xs) == 0 or xs[-1] < ox + 4 + 24:
                    continue
                n = 2 + p["flare"] + (y * 3 + p["burn"] * 2) % 4
                for k in range(n):
                    x = xs[-1] - 2 + k
                    if x < a.shape[1]:
                        u = k / n
                        a[y, x] = tuple((RAMPS[HOT][0] if u < 0.35 else HOT if u < 0.7 else RAMPS[HOT][2])[:3]) + (255,)
            return Image.fromarray(a)
        floor = rnd(26 + top + p["bob"])
        for x in range(a.shape[1]):
            ys = np.nonzero(a[:, x, 3])[0]
            if len(ys) == 0 or ys[-1] < floor:
                continue
            for k, c in enumerate((RAMPS[HOT][2], HOT, RAMPS[HOT][0])[:2 + (x + p["burn"]) % 2]):
                if ys[-1] - k >= floor - 1:
                    a[ys[-1] - k, x] = tuple(c[:3]) + (255,)
            if p["flare"]:   # tongues climbing the rags
                h = int(p["flare"] * (0.8 + 0.8 * math.sin(x * 1.3 + p["burn"] * 2)))
                for k in range(h):
                    y = ys[-1] - 2 - k
                    a[y, x] = tuple((RAMPS[HOT][0] if k < h * 0.3 else HOT if k < h * 0.7 else RAMPS[HOT][2])[:3]) + (255,)
        return Image.fromarray(a)

    img = Image.new("RGBA", (W, AWH + top))
    for fn in (arm((14, 15), p["far_elbow"], p["far_hand"], SMOKE_FAR), trail):
        img = tpart(img, fn, T)
    if p["burn"] is not None:
        img = smoulder(img)
    img = tpart(img, hood, T)
    img = tpart(img, face, T)
    img = tpart(img, arm((14, 17), p["near_elbow"], p["near_hand"], ASHFUR), T)
    m = TDraw(img, T)
    e = p["eyes"]
    for x in (-4, -1):
        if e:
            m.line([(hx + x, hy - 1), (hx + x, hy + (1 if e == 2 else 0))], HOT)
            m.point((hx + x, hy - 1), RAMPS[HOT][0])
        else:
            m.point((hx + x, hy), OUT)
    if p["maw"]:
        m.rectangle((hx - 3, hy + 3, hx - 2, hy + 3 + p["maw"]), OUT)
        m.point((hx - 3, hy + 3 + p["maw"]), RAMPS[HOT][2])
    else:
        m.line([(hx - 4, hy + 4), (hx - 2, hy + 4)], OUT)
    # wind lines in the smoke
    m.line([(hx + 2, hy - 5), (hx + 6, hy - 6)], RAMPS[ASHFUR][2]); m.line([(hx + 4, hy - 2), (hx + 7, hy - 2)], RAMPS[ASHFUR][2])
    if p["lean"]:
        m.line([(17, 17), (25, 20)], RAMPS[ASHFUR][2])
    else:
        m.line([(15, 19), (17 + t1, 24)], RAMPS[ASHFUR][2]); m.line([(19, 18), (21 + t1, 22)], RAMPS[ASHFUR][2])
    if p["alpha"] < 1:
        a = np.array(img)
        a[..., 3] = (a[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a)
    return img


# ---------------------------------------------------------------- 2-1 Scorched Deserter (Обгоревший дезертир)

MARCH = ramp("#9db2c4", "#6a809c", "#465670")       # the march's azure, washed out
MARCH_FAR = ramp("#6a809c", "#506280", "#36425a")
SOOTED = ramp("#c0bab8", "#86808a", "#565060")      # sooty steel
SOOTED_FAR = ramp("#86808a", "#645e6a", "#443e4c")
BANDAGE = ramp("#ece0c4", "#c4b090", "#8c7658")
HIDE = ramp("#a67a54", "#74523c", "#4a342c")        # boots, belt, gloves
KETTLE = ramp("#dce0e6", "#8e96a6", "#545c70")     # the hat's steel, cold and bright
CLAYPOT = ramp("#d08a5c", "#a0603e", "#6a3c2c")    # the oil flask
HIDE_FAR = ramp("#74523c", "#563e32", "#382824")
DSW, DSH = 36, 40        # the still sprite; body column 22, floor row 39

DESERT_IDLE = dict(
    bob=0, lean=0,        # the upper body, whole pixels
    head=(0, 0),
    near_hand=(11, 25), far_hand=(6, 22),
    near_elbow=(20, 24), far_elbow=(12, 23),
    blade=-150,           # the broken sword's direction (degrees, 180 = straight ahead to the left, -90 up)
    near_foot=(12, 40), far_foot=(20, 40),
    hem=0,                # the tabard's sway
    flask=1,              # 1 on the belt, 2 in the far hand, 3 the same with its rag alight, 0 gone
    embers=0,             # the burning hem's phase, None = out
    eye=1,
    alpha=1.0,
)


def desert_frame(p=DESERT_IDLE, W=DSW, ox=0):
    """A border guard who ran from the burning wood and did not get clear of it, in profile to the left: hunched, a
    dented kettle hat pulled down over a face wound in bandages, one eye showing, mail under the march's washed-out
    azure tabard whose hem still smoulders, a sword snapped off short, a flask of lamp oil on his belt."""
    p = {**DESERT_IDLE, **p}
    top = 0 if W == DSW else 10
    b, lx = p["bob"], p["lean"]

    def T(x, y):
        return (rnd(x + 6 + ox), rnd(y + top))

    def U(x, y):
        return (x + lx, y + b)

    def leg(hip, foot, col, bootcol):
        fx, fy = foot
        kn = ((hip[0] + fx) / 2 - 1.5, (hip[1] + fy) / 2)

        def f(t):
            tube(t, [hip, kn], 2.4, 1.9, col, 10)
            tube(t, [kn, (fx + 1, fy - 3)], 1.8, 1.5, col, 10)

        def boot(t):
            t.poly([(fx - 1, fy - 6), (fx + 3, fy - 6), (fx + 3, fy), (fx - 4, fy), (fx - 4, fy - 1.5), (fx - 1, fy - 3)], bootcol)
        return f, boot

    def arm(sh, el, hd, sleeve, glove):
        def f(t):
            tube(t, [sh, el], 2.1, 1.6, sleeve, 12)
            tube(t, [el, hd], 1.6, 1.2, sleeve, 12)

        def fist(t):
            t.ell(hd[0] - 1.4, hd[1] - 1.4, hd[0] + 1.4, hd[1] + 1.4, glove)
        return f, fist

    nh, ne, fh, fe = U(*p["near_hand"]), U(*p["near_elbow"]), U(*p["far_hand"]), U(*p["far_elbow"])
    a = math.radians(p["blade"])
    ux, uy = math.cos(a), math.sin(a)

    def along_blade(d, w):
        return (nh[0] + ux * d - uy * w, nh[1] + uy * d + ux * w)

    def blade(t):   # snapped off a hand and a half past the guard, the break on a slant
        t.poly([along_blade(2, -1.3), along_blade(10, -1.3), along_blade(12.5, 1.2), along_blade(9, 0.6), along_blade(8.5, 1.4), along_blade(2, 1.4)], SOOTED)

    def guard(t):
        t.line([along_blade(2, -3), along_blade(2, 3)], HIDE)
        t.line([along_blade(-1.5, 0), along_blade(-3.5, 0)], HIDE)

    def torso(t):   # mail: the hunched back, the chest sunk
        t.poly([U(12, 15), U(16, 13), U(21, 14.5), U(23, 18), U(22, 27), U(11, 27), U(11, 20)], SOOTED)

    h = p["hem"] + rnd(lx * 0.6)

    def tabard(t):   # over the mail, belted; burnt away at the hem in bites
        t.poly([U(12, 15.5), U(15, 14.5), U(20, 15.5), U(21, 20), U(20.5, 27), (21.5 + h, 33 + b), (19.5 + h, 36 + b), (17.5 + h, 33.5 + b), (15.5 + h, 36 + b),
                (13.5 + h, 34 + b), (11 + h, 35 + b), (9.5 + h, 32 + b), U(10.5, 27), U(11, 20)], MARCH)

    def belt(t):
        t.poly([U(10.5, 25.5), U(21, 25.5), U(21, 27.5), U(10.5, 27.5)], HIDE)

    hx, hy = U(13 + p["head"][0], 10 + p["head"][1])

    def head(t):   # wound in bandages: the brow, a blunt nose, the jaw
        t.poly([(hx - 4, hy - 3), (hx + 1, hy - 3), (hx + 2.5, hy + 1), (hx + 1, hy + 4), (hx - 2, hy + 5), (hx - 4, hy + 3), (hx - 5.5, hy + 1)], BANDAGE)

    def coif(t):   # a mail hood: round the back of the skull, down the nape onto the shoulders, under the chin
        t.poly([(hx - 1, hy - 4), (hx + 6, hy - 4), (hx + 7.5, hy + 2), U(22, 15.5), U(20, 17), U(15, 16.5), U(11, 16), (hx - 3, hy + 5), (hx + 1, hy + 2)], SOOTED)

    def hat(t):   # a kettle hat: a low dome, the wide brim bent down in front
        t.poly([(hx - 4.5, hy - 3), (hx - 4, hy - 6), (hx - 2, hy - 8.5), (hx + 1.5, hy - 9.5), (hx + 4.5, hy - 8), (hx + 6.5, hy - 5), (hx + 6.5, hy - 3)], KETTLE)

    def brim(t):
        t.poly([(hx - 8, hy - 1), (hx - 5, hy - 3.2), (hx + 7, hy - 3.2), (hx + 9, hy - 1), (hx + 6, hy - 2), (hx - 4, hy - 2)], KETTLE)

    fl = U(21.5, 30) if p["flask"] == 1 else (fh[0], fh[1] - 2.5)

    def flask(t):   # a round clay flask with a rag in its neck
        t.ell(fl[0] - 2, fl[1] - 2, fl[0] + 2, fl[1] + 2, CLAYPOT)
        t.rect(fl[0] - 0.5, fl[1] - 3.5, fl[0] + 0.5, fl[1] - 2, BANDAGE)

    fleg, fboot = leg(U(18, 27), p["far_foot"], SOOTED_FAR, HIDE_FAR)
    nleg, nboot = leg(U(14, 27), p["near_foot"], SOOTED, HIDE)
    farm, ffist = arm(U(14, 17), fe, fh, SOOTED_FAR, HIDE_FAR)
    narm, nfist = arm(U(19, 17.5), ne, nh, SOOTED, HIDE)
    parts = [farm, ffist] + ([flask] if p["flask"] in (2, 3) else []) + [fleg, fboot, nleg, nboot, torso, tabard, belt]
    parts += ([flask] if p["flask"] == 1 else []) + [coif, head, hat, brim, blade, guard, narm, nfist]
    img = Image.new("RGBA", (W, DSH + top))
    for fn in parts:
        img = tpart(img, fn, T)
        if fn is tabard:   # the march's eye on the chest, the scorch eating up from the hem, embers along it
            m = TDraw(img, T)
            m.line([U(12, 20), U(15, 20)], RAMPS[MARCH][0]); m.point(U(13, 19), RAMPS[MARCH][0]); m.point(U(14, 19), RAMPS[MARCH][0])
            m.point(U(13, 21), RAMPS[MARCH][0]); m.point(U(14, 21), RAMPS[MARCH][0]); m.point(U(13, 20), OUT)
            a_ = np.array(img)
            before = [tuple(c[:3]) for c in RAMPS[MARCH]]
            for x in range(a_.shape[1]):
                ys = [y for y in range(a_.shape[0]) if a_[y, x, 3] and tuple(a_[y, x, :3]) in before and y > 27 + top + b]
                for k, y in enumerate(reversed(ys)):
                    depth = 2 + (x * 5) % 2
                    if k == 0 and p["embers"] is not None:
                        a_[y, x] = tuple((RAMPS[HOT][0] if (x + p["embers"]) % 4 == 0 else HOT if (x + p["embers"]) % 4 < 3 else RAMPS[HOT][2])[:3]) + (255,)
                    elif k < depth:
                        a_[y, x] = tuple(RAMPS[CHARRED][1 if k < depth - 1 else 0][:3]) + (255,)
            img = Image.fromarray(a_)
    m = TDraw(img, T)
    for q in range(4):                                                            # rings of the mail, the hat's rivets and ridge
        m.point((hx + 3 + q % 2 * 2, hy + q * 2), RAMPS[SOOTED][2])
    for q in (-3, 0, 3, 6):
        m.point((hx + q, hy - 4), RAMPS[KETTLE][2])
    m.line([(hx + 1, hy - 9), (hx + 1, hy - 6)], RAMPS[KETTLE][0])
    if p["flask"] == 3:   # the rag burning
        w = (p["embers"] or 0) % 2
        m.line([(fl[0], fl[1] - 5), (fl[0], fl[1] - 3)], RAMPS[HOT][0]); m.point((fl[0] + 1, fl[1] - 4 - w), HOT)
        m.point((fl[0] - 1 + w, fl[1] - 5), HOT); m.point((fl[0] + w, fl[1] - 6), HOT); m.point((fl[0] + w, fl[1] - 7), RAMPS[HOT][2])
    m.rectangle((hx - 4, hy - 1, hx, hy), RAMPS[CHARRED][2])                       # the slit he looks through
    if p["eye"]:
        m.point((hx - 3, hy), hexc("#ffe9a8")); m.point((hx - 2, hy), HOT)
    m.line([(hx - 4, hy + 3), (hx, hy + 2)], RAMPS[BANDAGE][2])                   # the windings
    m.line([(hx - 4, hy + 1), (hx - 1, hy + 1)], RAMPS[BANDAGE][0])
    m.point((hx - 2, hy + 4), RAMPS[CHARRED][0])                                  # a burn through the cloth
    m.point((hx + 4, hy - 6), OUT); m.point((hx + 4, hy - 7), RAMPS[KETTLE][2]); m.point((hx + 5, hy - 6), RAMPS[KETTLE][0])   # a dent
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 2-1 Smouldering Sporeling (Тлеющий споровик)

CAP = ramp("#c8745c", "#944a44", "#5c3034")         # the cap's living rim, brick red
CAP_BURNT = ramp("#8a7a78", "#5e5054", "#40363c")   # its top, burnt to char and ash
STEM = ramp("#f0e2c6", "#c8b08c", "#8c7460")
STEM_FAR = ramp("#c8b08c", "#9a8068", "#64524a")
SPW, SPH = 34, 33        # the still sprite; body column 17, floor row 32

SPORE_IDLE = dict(
    dx=0, bob=0,          # the stem and everything on it, whole pixels
    cap=(0, 0),           # the cap's offset over the stem
    tilt=0,               # the cap turned (degrees, + its front edge down)
    swell=0,              # the cap blown up (pixels)
    near_foot=(14, 33), far_foot=(21, 33),
    near_hand=(23, 27), far_hand=(8, 25),
    eyes=1,               # 1 open, 2 wide, 0 shut
    mouth=0,              # 0 a sulky line, 1 puffing, 2 open
    glow=1,               # the cracks and the gills: 0 out, 1 smouldering, 2 blazing
    phase=0,
    alpha=1.0,
)


def spore_frame(p=SPORE_IDLE, W=SPW, ox=0):
    """A mushroom of the burnt wood that got up and walked: a squat pale stem with a sulky face turned our way, stub
    legs and arms, under a wide brick-red cap whose top has burnt to char; the fire still lives in the cracks of it and
    in the gills beneath."""
    p = {**SPORE_IDLE, **p}
    top = 0 if W == SPW else 12

    def T(x, y):
        return (rnd(x + ox), rnd(y + top))

    def U(x, y):
        return (x + p["dx"], y + p["bob"])

    cx, cy = U(17 + p["cap"][0], 14 + p["cap"][1])
    ta = math.radians(-p["tilt"])
    ct, st = math.cos(ta), math.sin(ta)
    sw = p["swell"]

    def C(x, y):   # the cap's own axes: its middle on the rim line
        return (cx + x * ct - y * st, cy + x * st + y * ct)

    def foot(f, hip, col):
        def fn(t):
            tube(t, [U(*hip), (f[0], f[1] - 2)], 2.4, 2.0, col, 8)
            t.poly([(f[0] - 3.5, f[1]), (f[0] - 3, f[1] - 2.5), (f[0] + 1.5, f[1] - 3), (f[0] + 2.5, f[1])], col)
        return fn

    def arm(sh, hd, col):
        h = U(*hd)

        def fn(t):   # a stub with a round end
            tube(t, [U(*sh), h], 1.3, 1.2, col, 8)
            t.ell(h[0] - 1.5, h[1] - 1.4, h[0] + 1.5, h[1] + 1.4, col)
        return fn

    def stem(t):   # bulging at the foot
        t.poly([U(12, 12), U(22, 12), U(22.5, 20), U(24, 25), U(22, 29), U(17, 30), U(12, 29), U(10, 25), U(11, 20)], STEM)

    def gills(t):   # the underside, seen a little from below
        rx = 11 + sw * 0.6
        t.poly([C(rx * math.cos(k * math.pi / 8), 0.25 + 2.75 * math.sin(k * math.pi / 8)) for k in range(16)], CAP)

    def cap(t):   # a wide dome, its rim rolled under in front
        n = 16
        pts = [C(-13.5 - sw, 0.5)]
        for k in range(n + 1):
            u = math.pi * (1 - k / n)
            lump = 0.6 * math.sin(k * 1.9)
            pts.append(C(math.cos(u) * (13 + sw), -math.sin(u) * (10.5 + sw * 1.3 + lump)))
        pts += [C(13.5 + sw, 0.5), C(10, 1.5), C(4, 0), C(-3, 0.5), C(-9, 2)]
        t.poly(pts, CAP)

    def crust(t):   # the burnt crown, its edge eaten into the red in tongues
        s_ = 1 + sw / 13
        t.poly([C(x * s_, y * s_) for x, y in ((-10.5, -5), (-7, -8.2), (-2, -9.8), (3, -9.8), (8, -7.6), (11, -4.2), (8, -4), (6.5, -2.4), (4, -4.6), (1, -3),
                                           (-1.5, -5), (-4, -3), (-6, -5.2), (-8.5, -3.6))], CAP_BURNT)

    img = Image.new("RGBA", (W, SPH + top))
    for fn in (arm((12, 23), p["far_hand"], STEM_FAR), foot(p["far_foot"], (20, 28), STEM_FAR), foot(p["near_foot"], (14, 28), STEM), stem):
        img = tpart(img, fn, T)
    m = TDraw(img, T)
    fx, fy = U(15, 21)   # the face, turned to the left
    if p["eyes"]:   # two dark hollows with an ember in each
        up = 1 if p["eyes"] == 2 else 0
        for x in (-3, 2):
            m.rectangle((fx + x, fy - 1 - up, fx + x + 1, fy + 1), OUT)
            if p["glow"]:
                m.point((fx + x, fy - up), HOT)
                if up:
                    m.point((fx + x, fy), RAMPS[HOT][0])
    else:
        for x in (-3, 2):
            m.line([(fx + x, fy + 1), (fx + x + 1, fy + 1)], OUT)
    if p["mouth"] == 2:
        m.rectangle((fx - 1, fy + 3, fx + 1, fy + 5), OUT); m.point((fx, fy + 5), RAMPS[HOT][2])
    elif p["mouth"] == 1:
        m.rectangle((fx, fy + 3, fx + 1, fy + 4), OUT)
    else:
        m.line([(fx, fy + 3), (fx + 1, fy + 3)], OUT); m.point((fx - 1, fy + 4), OUT); m.point((fx + 2, fy + 4), OUT)
    m.line([U(12, 27), U(13, 28)], RAMPS[STEM][2])   # a fold at the foot
    img = tpart(img, gills, T)
    m = TDraw(img, T)
    if p["glow"]:   # fire between the gills
        for k in range(-8, 9, 2):
            m.line([C(k, 0), C(k * 0.9, 2)], (HOT if (k // 2 + p["phase"]) % 3 else RAMPS[HOT][0]) if p["glow"] == 2 or (k // 2 + p["phase"]) % 2 else RAMPS[HOT][2])
    img = tpart(img, cap, T)
    img = tpart(img, crust, T, outline=False)
    img = tpart(img, arm((22, 23.5), p["near_hand"], STEM), T)
    m = TDraw(img, T)
    if p["glow"]:   # the cracks: short forks of ember through the char
        s_ = 1 + sw / 13
        for k, pts in enumerate((((-6, -7), (-5, -5.5), (-6, -4)), ((0, -9), (1, -7), (0, -5.5)), ((6, -7.5), (5, -6), (7, -4.5)))):
            q = [C(x * s_, y * s_) for x, y in pts]
            m.line(q, HOT if p["glow"] == 2 or (k + p["phase"]) % 3 else RAMPS[HOT][2])
            m.point(q[1], RAMPS[HOT][0])
    for x, y in ((-11, -2), (10.5, -1.5), (-2, -1.5)):   # pale warts left on the red rim
        m.point(C(x * (1 + sw / 13), y), RAMPS[STEM][0])
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


# ---------------------------------------------------------------- 2-1 Ember Treant (Тлеющий древень), the heavy

BARK = ramp("#a88870", "#74594c", "#4a3834")
BARK_FAR = ramp("#74594c", "#584440", "#3a2d2e")
HEART = ramp("#6c3a2c", "#4a2a28", "#321e22")       # burnt wood round the hollow
ETW, ETH = 64, 60        # the still sprite; body column 34, floor row 59

TREANT_IDLE = dict(
    dx=0, bob=0,          # the trunk and all that grows on it
    lean=0,               # its top carried forward (pixels, + back); the roots stay
    near_elbow=(49, 37), near_hand=(41, 47),
    far_elbow=(7, 34), far_hand=(4, 45),
    near_spread=1, far_spread=0,          # the twig fingers opened (pixels)
    roots=(0, 0, 0),      # the front, middle and back root: shifted along the floor
    lift=(0, 0, 0),       # and lifted
    maw=0,                # the hollow: 0 a crooked slit, 1 agape
    glow=1,               # the fire inside: 0 out, 1 smouldering, 2 roaring
    phase=0,
    alpha=1.0,
)


def treant_frame(p=TREANT_IDLE, W=ETW, ox=0):
    """An oak that burned and would not fall, three quarters to the left: a thick trunk broken off at the top, two bare
    forked limbs left of its crown, a hollow face with the fire still in it, one huge branch of an arm hanging to the
    floor and a thin one reaching ahead, walking on its torn-up roots; ash lies on everything that faces the sky."""
    p = {**TREANT_IDLE, **p}
    top = 0 if W == ETW else 14
    rng = random.Random(21)

    def T(x, y):
        return (rnd(x + 6 + ox), rnd(y + top))

    def U(x, y):   # the trunk bends from the roots up
        k = max(0.0, min(1.0, (50 - y) / 34))
        return (x + p["dx"] + p["lean"] * k, y + p["bob"])

    def limb(pts, r0, r1, col, twigs=()):
        def f(t):
            tube(t, pts, r0, r1, col, 16)
            for a, b, r in twigs:
                tube(t, [a, b], r, 0.5, col, 8)
        return f

    def root(k, x0, x1, col):   # a root as a leg: thick where it leaves the trunk, a toe along the floor
        sx, up = p["roots"][k], p["lift"][k]
        tip = (x1 + sx, 59 - up)
        kn = ((x0 + x1) / 2 + sx * 0.6, 51 - up)

        def f(t):
            tube(t, [U(x0, 45), kn, (tip[0] + (3 if x1 < x0 else -3), tip[1] - 2.5)], 5, 2.6, col, 14)
            s_ = 1 if x1 < x0 else -1
            t.poly([(tip[0] - 2 * s_, tip[1]), (tip[0] + 6 * s_, tip[1]), (tip[0] + 6 * s_, tip[1] - 5), (tip[0] + 1 * s_, tip[1] - 2.5)], col)
        return f

    def hand(h, e, spread, col):   # three long twigs off the branch's end
        ang = math.atan2(h[1] - e[1], h[0] - e[0])
        return [(h, (h[0] + math.cos(ang + d) * L, h[1] + math.sin(ang + d) * L), 1.4)
                for d, L in ((-0.55 - spread * 0.12, 7), (0.05, 8.5), (0.6 + spread * 0.12, 6.5))]

    ne, nh, fe, fh = U(*p["near_elbow"]), U(*p["near_hand"]), U(*p["far_elbow"]), U(*p["far_hand"])

    o = p["maw"]

    def trunk(t):
        t.poly([U(14, 50), U(17, 43), U(18.5, 36), U(15, 30), U(15, 22), U(18, 17), U(19, 11), U(21.5, 14), U(23, 9), U(26, 14), U(29, 12), U(31, 16),
                U(34, 13), U(36.5, 19), U(40, 25), U(40, 32), U(37.5, 38), U(38, 44), U(42, 50), U(34, 52), U(22, 52)], BARK)

    def hollow(t):
        t.poly([U(17, 31 - o), U(19.5, 32.5 - o), U(22.5, 31 - o), U(26.5, 32 - o), U(28.5, 34), U(27, 36 + o * 2), U(24, 35.5 + o * 3), U(21, 37 + o * 3), U(18, 35.5 + o * 2)], HEART)

    crown_f = limb([U(20, 17), U(18, 9), U(13, 5)], 2.6, 1.0, BARK_FAR, [(U(18, 9), U(20, 1), 1.2), (U(15, 6.5), U(9, 8), 1.0)])
    crown_n = limb([U(31, 19), U(37, 11), U(37, 4)], 3.2, 1.2, BARK, [(U(37, 11), U(45, 7), 1.5), (U(42, 8.5), U(47, 11), 1.0), (U(37, 7), U(32, 2), 1.0)])
    farm = limb([U(18, 26), fe, fh], 3.2, 1.8, BARK_FAR, hand(fh, fe, p["far_spread"], BARK_FAR))
    narm = limb([U(39.5, 27), ne, nh], 4.8, 2.8, BARK, hand(nh, ne, p["near_spread"], BARK) + [(ne, (ne[0] + 5, ne[1] - 4), 1.6)])   # a snag at the elbow

    img = Image.new("RGBA", (W, ETH + top))
    for fn in (farm, crown_f, root(1, 27, 29, BARK_FAR), root(0, 19, 9, BARK), root(2, 36, 47, BARK), trunk, crown_n):
        img = tpart(img, fn, T)
    m = TDraw(img, T)
    for pts in ((U(27, 43), U(26, 49)), (U(32, 42), U(33, 48)), (U(27, 16), U(27, 20)), (U(20, 16), U(20, 19)), (U(34, 20), U(35, 23))):
        m.line(pts, RAMPS[BARK][2])                         # the grain of the bark, broken
        m.point((pts[0][0] - 1, pts[0][1] + 1), RAMPS[BARK][0])
    img = tpart(img, hollow, T, outline=False)
    m = TDraw(img, T)
    g = p["glow"]
    H0, H2 = RAMPS[HOT][0], RAMPS[HOT][2]
    for x in (17, 25):
        m.rectangle((*U(x, 24), *U(x + 3, 26)), RAMPS[HEART][2])
        if g:
            m.line([U(x + 1, 25), U(x + 2, 25)], H0); m.point(U(x + 1, 26), HOT)
    m.line([U(15, 22), U(20, 24)], OUT); m.line([U(24, 24), U(30, 22)], OUT)
    m.line([U(15, 21), U(19, 22.6)], RAMPS[BARK][0]); m.line([U(25, 22.6), U(30, 21)], RAMPS[BARK][0])
    m.line([U(21, 25), U(21, 28)], RAMPS[BARK][2]); m.point(U(22, 28), RAMPS[BARK][0])
    if g:   # the fire in the hollow: tongues off its floor
        for k, x in enumerate(range(18, 28)):
            fl = 35 + o * 2 + (1 if 20 <= x <= 22 else 0)
            h = (1 + (k * 2 + p["phase"]) % 3) + o * 2 + (g - 1)
            for q in range(h):
                if fl - q >= 33 - o:
                    m.point(U(x, fl - q), H0 if q == 0 else HOT if q < h - 1 else H2)
        for pts in ((U(22, 41 + o * 2), U(21, 44), U(23, 48)), (U(33, 28), U(34, 32), U(33, 35)), (U(35, 44), U(36, 47))):   # cracks
            m.line(pts, HOT if (p["phase"] + len(pts)) % 3 or g == 2 else H2)
            m.point(pts[len(pts) // 2], H0)
    img = tpart(img, narm, T)
    m = TDraw(img, T)
    mid = ((U(39.5, 27)[0] + ne[0]) / 2, (U(39.5, 27)[1] + ne[1]) / 2)
    m.line([mid, (mid[0] + 2, mid[1] + 4)], RAMPS[BARK][2])
    if g:
        m.line([(ne[0] - 1, ne[1] + 2), (ne[0] - 2, ne[1] + 5)], HOT); m.point((ne[0] - 2, ne[1] + 3), H0)
        for x, y in (U(13, 5), U(20, 1), U(37, 4), U(45, 7)):      # the ends of the crown still smoulder
            m.point((x, y), H0 if p["phase"] % 2 else HOT); m.point((x, y - 1), HOT if p["phase"] % 2 else H2)
    # ash on the upward faces of the bark
    a = np.array(img)
    cols = [tuple(c[:3]) for c in (RAMPS[BARK][0],)]
    for x in range(1, a.shape[1] - 1):
        for y in range(1, a.shape[0] - 8):
            if a[y, x, 3] and tuple(a[y, x, :3]) in cols and tuple(a[y - 1, x, :3]) == tuple(OUT[:3]) and (x * 7 + 3) % 5 < 4:
                a[y, x] = tuple(RAMPS[ASHFUR][0 if (x // 3) % 2 else 1][:3]) + (255,)
    img = Image.fromarray(a)
    if p["alpha"] < 1:
        a2 = np.array(img)
        a2[..., 3] = (a2[..., 3] * p["alpha"]).astype(np.uint8)
        img = Image.fromarray(a2)
    return img


def CT_inv(ccx, ccy, ca, sa, x, y):
    """A point of the cage (its own coordinates) in the frame's coordinates, before T."""
    return (ccx + x * ca + y * sa, ccy - x * sa + y * ca)


def P(**k):
    return k


# Each animation: (frames as pose overrides, ms per frame, hold frames or None).
# Holds are looped by the game while the move is telegraphed (Enemy's wind-up); the hit releases them.
WALK_FEET = [((9, 41), (20, 41)), ((10, 41), (18, 40)), ((12, 41), (16, 40)),
             ((13, 41), (16, 41)), ((11, 40), (17, 41)), ((10, 40), (19, 41))]
SENTINEL_ANIMS = {
    "idle": ([P(), P(tear=1), P(bob=1, tear=2, hem=1, grip=(4, 26), grip_at=17), P(bob=1, tear=3, hem=1, grip=(4, 26), grip_at=17)],
             [300, 300, 300, 300], None),
    "walk": ([P(bob=b, hem=h, near_foot=n, far_foot=f, grip=(4, 25 + b), grip_at=15)
              for (n, f), b, h in zip(WALK_FEET, [0, 1, 0, 0, 1, 0], [1, 2, 1, 1, 2, 1])],
             [110] * 6, None),
    "hit": ([P(lx=2, bob=1, grip=(6, 26), grip_at=17), P(lx=1, grip=(5, 25))], [90, 160], None),
    # Spear Lunge: the spear comes down level, drawn back (held: the telegraph), a step and a thrust ~2.2 units out
    "lunge": ([P(ang=45, grip=(8, 25), grip_at=18, elbow=(15, 26)),
               P(ang=90, grip=(13, 25), grip_at=22, lx=2, bob=1, elbow=(18, 27), near_foot=(12, 41)),
               P(ang=90, grip=(3, 24), grip_at=22, lx=-1, elbow=(9, 24), near_foot=(9, 41), hem=1),
               P(ang=90, grip=(-3, 24), grip_at=22, lx=-2, elbow=(5, 22), near_foot=(7, 41), hem=1),
               P(ang=90, grip=(2, 24), grip_at=22, lx=-1, elbow=(9, 24), near_foot=(9, 41), hem=1),
               P(ang=45, grip=(6, 25), grip_at=18, elbow=(14, 26))],
              [120, 220, 50, 220, 120, 150], (1, 1)),
    # Tear of Light: he bows his head, the tears light up (held), throws his head up: the tear flies (fx sprite)
    "tear": ([P(bob=1, lx=-1, glow=1), P(bob=2, lx=-1, glow=2), P(bob=2, lx=-1, glow=1),
              P(bob=-1, lx=-2, glow=2), P(lx=-1, glow=1), P()],
             [120, 160, 160, 60, 200, 160], (1, 2)),
    # Death: he lets go of the spear, the habit settles into an empty heap, the mask falls, cracks and splits
    "death": ([P(lx=2, bob=1, grip=(6, 26), grip_at=17),
               P(collapse=0.85, butt=(4, 40), ang=90, crack=2, tears_out=True),
               P(collapse=0.85, butt=(4, 40), ang=90, crack=2, tears_out=True, alpha=0.45)],
              [80, 220, 120], None),
}
# The frame the tear leaves the mask, and where (sprite px, at the near eye).
SENTINEL_TEAR_FROM = ("tear", 3, (10, 10))


def tear_fx():
    """The Tear of Light: a teal drop flying left at the hero's head height, a fading tail behind it. Three flickering
    frames on one canvas, the drop's centre on the middle row."""
    out = []
    for k, tail in enumerate((9, 11, 10)):
        c = Canvas(16, 7)
        c.poly([(3, 3), (5, 1), (3 + tail, 3), (5, 5)], hexc("#4f8e9c"))
        c.ell(1, 1, 6, 5, hexc("#9fe0e8"))
        c.ell(2, 2, 4, 4, TEAR_GLOW)
        c.line([(7, 3), (2 + tail, 3)], hexc("#9fe0e8"))
        c.outline(hexc("#1c3a48"))
        if k == 1:
            c.px(9, 2, hexc("#9fe0e8"))
        out.append(c.img)
    return out


# Hollow Crawler: tripod gait. Group A = near front, near rear, far middle; group B = the other three.
# Planted tips slide back 1 px a frame under the moving body, lifted ones swing 2 px forward.
_A = [(-1, 0), (0, 0), (1, 0), (1, 1), (0, 2), (-1, 1)]   # (x offset, lift) per frame
_B = _A[3:] + _A[:3]


def _crawl(i, base_near=CRAWLER_IDLE["near"], base_far=CRAWLER_IDLE["far"]):
    a, b_ = _A[i], _B[i]
    grp = [a, b_, a, b_, a, b_]   # near f, near m, near r, far f, far m, far r
    tips = [(x + g[0], y) for (x, y), g in zip(list(base_near) + list(base_far), grp)]
    return dict(near=tuple(tips[:3]), far=tuple(tips[3:]), lift=tuple(g[1] for g in grp))


CRAWLER_ANIMS = {
    "idle": ([P(), P(jaw=1), P(bob=1, eye=2), P(bob=1)], [280, 280, 280, 280], None),
    "walk": ([P(bob=[0, 1, 0, 0, 1, 0][i], **_crawl(i)) for i in range(6)], [80] * 6, None),
    "hit": ([P(dx=2, head=(1, -1), eye=2), P(dx=1)], [90, 160], None),
    # Lunge Bite: it crouches back on its legs (held: the telegraph, the eye flaring), springs low along the floor
    # with the jaw open and snaps it shut where the hero stands
    "bite": ([P(dx=1, bob=1, head=(0, 1)),
              P(dx=2, bob=2, head=(0, 1), eye=2, near=((4, 16), (14, 16), (25, 16)), far=((8, 16), (19, 16), (27, 16))),
              P(dx=-3, bob=-2, jaw=2, eye=2, lift=(2, 2, 1, 2, 2, 1), near=((0, 16), (11, 16), (26, 16)),
                far=((4, 16), (16, 16), (28, 16))),
              P(dx=-6, bob=0, jaw=2, eye=2, near=((-3, 16), (8, 16), (21, 16)), far=((1, 16), (13, 16), (24, 16))),
              P(dx=-6, bob=1, head=(-1, 1), jaw=0, eye=2, near=((-3, 16), (8, 16), (21, 16)), far=((1, 16), (13, 16), (24, 16))),
              P(dx=-3, near=((0, 16), (10, 16), (23, 16)), far=((4, 16), (15, 16), (25, 16))),
              P(dx=-1, jaw=1)],
             [100, 220, 60, 60, 180, 120, 120], (1, 1)),
    # Death: struck, it is tossed up, rolls over in the air and lands on its back on its spines; the legs kick and
    # go limp, the eye and the crack go dark, the husk fades
    "death": ([P(dx=2, head=(1, -1), eye=2),
               P(bob=3, head=(0, 1), eye=0, near=((1, 16), (12, 16), (27, 16)), far=((5, 16), (18, 16), (28, 16))),
               P(bob=3, head=(0, 1), eye=0, near=((1, 16), (12, 16), (27, 16)), far=((5, 16), (18, 16), (28, 16)), alpha=0.45)],
              [80, 220, 120], None),
}


def _steps(near_x, far_x, floor):
    """A walk facing left: a planted foot slides back (+x) under the body, a lifted one swings forward (-x) a row
    up; the far foot half a cycle behind. (Swinging the lifted foot back made the Ghoul walk backwards.)"""
    P = [(0, 0), (2, 0), (4, 0), (3, 1), (1, 1), (-1, 0)]
    return [((near_x + P[i][0], floor - P[i][1]), (far_x + P[(i + 3) % 6][0], floor - P[(i + 3) % 6][1])) for i in range(6)]


# Gloomling: idle base pose comes from GLOOM_IDLE (bob -1). Layout coordinates as in gloomling_frame.
_GW = _steps(9, 14, 21)
_GL = dict(near_elbow=(7, 14), near_hand=(3, 16), far_elbow=(17, 15), far_hand=(15, 17))
GLOOM_ANIMS = {
    "idle": ([P(), P(tail=1, near_claw=10), P(bob=0, tail=1), P(bob=0)], [260, 260, 260, 260], None),
    "walk": ([P(bob=b, tail=w, near_foot=n, far_foot=f, near_hand=(3 + h, 16), near_elbow=(7 + h, 14))
              for (n, f), b, w, h in zip(_GW, [-1, -2, -1, -1, -2, -1], [0, 1, 1, 0, -1, -1], [0, 1, 1, 0, -1, -1])],
             [90] * 6, None),
    "hit": ([P(dx=2, head=(1, -1), mouth=1, near_hand=(5, 17), near_elbow=(8, 15)), P(dx=1)], [90, 160], None),
    # Claw Flurry: the near paw thrown back over its shoulder (held: the telegraph), a slash down and forward, then
    # the far paw comes through for the second slash
    "swipe": ([P(dx=1, mouth=1, near_elbow=(12, 10), near_hand=(15, 8), near_claw=-140),
               P(dx=2, bob=0, mouth=1, near_elbow=(13, 10), near_hand=(16, 7), near_claw=-150),
               P(dx=-2, mouth=1, near_elbow=(5, 12), near_hand=(0, 14), near_claw=30),
               P(dx=-2, mouth=1, near_elbow=(5, 15), near_hand=(2, 19), near_claw=10),
               P(dx=-2, mouth=1, near_elbow=(8, 15), near_hand=(7, 19), far_elbow=(9, 12), far_hand=(1, 13), far_claw=30),
               P(dx=-2, mouth=1, near_elbow=(8, 15), near_hand=(7, 19), far_elbow=(8, 15), far_hand=(3, 19), far_claw=10),
               P(dx=-1)],
              [120, 200, 60, 120, 60, 160, 120], (1, 1)),
    # Pounce: a deep crouch (held), the spring, legs tucked in the air with both paws up, the claws come down on the
    # hero, the landing. The game carries the body to the hero during frames 2-4.
    "leap": ([P(bob=1, mouth=1, near_elbow=(8, 15), near_hand=(6, 19), far_elbow=(16, 16), far_hand=(14, 19)),
              P(bob=2, mouth=1, near_elbow=(8, 16), near_hand=(6, 20), far_elbow=(16, 17), far_hand=(14, 20), tail=1),
              P(lift_y=3, bob=-2, mouth=1, near_elbow=(6, 10), near_hand=(2, 8), near_claw=60, far_elbow=(13, 10), far_hand=(9, 7),
                far_claw=60, near_foot=(14, 22), far_foot=(18, 22)),
              P(lift_y=6, bob=-1, mouth=1, tuck=1, near_elbow=(6, 10), near_hand=(1, 9), near_claw=50, far_elbow=(12, 10),
                far_hand=(8, 8), far_claw=50, tail=-1),
              P(lift_y=3, mouth=1, tuck=0.6, near_elbow=(5, 13), near_hand=(0, 17), near_claw=20, far_elbow=(10, 13),
                far_hand=(4, 18), far_claw=20),
              P(bob=1, mouth=1, near_elbow=(5, 15), near_hand=(1, 19), far_elbow=(11, 15), far_hand=(6, 19)),
              P(bob=0)],
             [100, 220, 70, 140, 140, 120, 120], (1, 1)),
    "death": ([P(dx=2, head=(1, -1), mouth=1, near_hand=(5, 17), near_elbow=(8, 15)),
               P(bob=3, head=(-1, 2), mouth=1, near_elbow=(6, 17), near_hand=(2, 20), far_elbow=(16, 18), far_hand=(19, 20),
                 near_foot=(8, 21), far_foot=(18, 21), tail=-2),
               P(bob=3, head=(-1, 2), mouth=1, near_elbow=(6, 17), near_hand=(2, 20), far_elbow=(16, 18), far_hand=(19, 20),
                 near_foot=(8, 21), far_foot=(18, 21), tail=-2, alpha=0.45)],
              [80, 220, 120], None),
}


# Chainbound Ghoul. Chain points are layout coordinates (the shackle at the near hand first); he drags it behind.
_HW = _steps(9, 15, 35)
_BACK = [(15, 27), (16, 33), (19, 35), (23, 35), (27, 35)]          # lying behind him again after an attack
GHOUL_ANIMS = {
    "idle": ([P(), P(sway=1), P(bob=1, jaw=1, sway=1), P(bob=1, jaw=1)], [300, 300, 300, 300], None),
    # the chain lags behind and jerks along the floor
    "walk": ([P(bob=b, near_foot=n, far_foot=f, sway=s, drag=d, near_hand=(13 + h, 25), near_elbow=(13 + h, 20))
              for (n, f), b, s, d, h in zip(_HW, [0, 1, 0, 0, 1, 0], [1, 1, 0, 1, 1, 0], [1, 2, 0, 1, 2, 0], [0, 1, 1, 0, -1, -1])],
             [110] * 6, None),
    "hit": ([P(dx=2, head=(1, -1), jaw=1, sway=2, drag=1), P(dx=1, sway=1)], [90, 160], None),
    # Chain Swing: the arm takes the chain up behind him off the floor (held), brings it over in an arc above the
    # head, the manacle smashes the floor in front; he hauls it back behind him
    "swing": ([P(dx=1, near_elbow=(16, 19), near_hand=(19, 21), chain=[(19, 23), (22, 29), (24, 34), (27, 35)]),
               P(dx=2, bob=1, jaw=1, near_elbow=(17, 18), near_hand=(21, 19), chain=[(21, 21), (25, 25), (27, 31), (28, 35)]),
               P(dx=0, jaw=1, near_elbow=(15, 14), near_hand=(16, 9), chain=[(16, 9), (19, 5), (23, 4), (26, 6)]),
               P(dx=-2, jaw=1, near_elbow=(9, 17), near_hand=(5, 20), chain=[(5, 20), (0, 22), (-4, 27), (-6, 33)]),
               P(dx=-2, jaw=1, near_elbow=(9, 18), near_hand=(5, 21), chain=[(5, 21), (0, 26), (-4, 32), (-7, 35)]),
               P(dx=-1, near_elbow=(11, 19), near_hand=(10, 24), chain=[(10, 26), (7, 33), (3, 35), (-2, 35)]),
               P(near_elbow=(13, 20), near_hand=(14, 25), chain=[(14, 27), (13, 33), (12, 35), (9, 35)]),
               P(chain=_BACK)],
              [120, 220, 60, 60, 200, 120, 110, 110], (1, 1)),
    # Chain Lash: the arm drawn back low, the chain behind (held), then it cracks straight out ~3 units at the
    # hero's chest, drops to the floor and is hauled back behind him
    "lash": ([P(dx=1, near_elbow=(16, 21), near_hand=(19, 24), chain=[(19, 26), (21, 32), (24, 35), (28, 35)]),
              P(dx=2, bob=1, jaw=1, near_elbow=(17, 22), near_hand=(21, 25), chain=[(21, 27), (23, 32), (26, 35), (29, 35)]),
              P(dx=-1, jaw=1, near_elbow=(10, 18), near_hand=(5, 19), chain=[(5, 19), (-4, 18), (-13, 19), (-18, 21)]),
              P(dx=-2, jaw=1, near_elbow=(9, 18), near_hand=(4, 19), chain=[(4, 19), (-10, 19), (-24, 19), (-33, 19)]),
              P(dx=-2, jaw=1, near_elbow=(9, 18), near_hand=(4, 19), chain=[(4, 19), (-10, 21), (-22, 27), (-30, 34)]),
              P(dx=-1, near_elbow=(10, 19), near_hand=(7, 22), chain=[(7, 24), (-3, 33), (-13, 35), (-21, 35)]),
              P(near_elbow=(12, 20), near_hand=(11, 24), chain=[(11, 26), (6, 34), (0, 35), (-7, 35)]),
              P(near_elbow=(13, 20), near_hand=(14, 25), chain=[(14, 27), (13, 33), (11, 35), (6, 35)]),
              P(chain=_BACK)],
             [120, 260, 50, 200, 120, 120, 110, 110, 110], (1, 1)),
    "death": ([P(dx=2, head=(1, -1), jaw=1, sway=2, drag=1),
               P(bob=8, head=(-2, 3), jaw=1, near_elbow=(10, 30), near_hand=(6, 34), far_elbow=(19, 30), far_hand=(21, 34),
                 chain=[(6, 34), (9, 35), (15, 35), (22, 35), (27, 35)]),
               P(bob=8, head=(-2, 3), jaw=1, near_elbow=(10, 30), near_hand=(6, 34), far_elbow=(19, 30), far_hand=(21, 34),
                 chain=[(6, 34), (9, 35), (15, 35), (22, 35), (27, 35)], alpha=0.45)],
              [80, 220, 120], None),
}


# Despair Wisp: hovering (no feet); idle and fly loop the flicker over 6 frames.
WISP_ANIMS = {
    "idle": ([P(phase=i) for i in range(6)], [110] * 6, None),
    "walk": ([P(phase=i, lean=2) for i in range(6)], [100] * 6, None),
    "hit": ([P(dx=2, squash=0.5, eye=2, mouth=1, phase=1), P(dx=1, squash=0.2, phase=2)], [90, 160], None),
    # Volley: it swells, opens its mouth wide and spits (FlyerShot sends the flames), rocked back by it
    "volley": ([P(swell=0.5, mouth=1, eye=2, phase=0), P(swell=0.8, mouth=2, eye=2, phase=1),
                P(dx=1, squash=0.3, mouth=2, phase=2, lean=1), P(phase=3)], [80, 100, 100, 120], None),
    # Dive: it rears up and back, flaring (held), then drops on the hero, the fire streaming behind it
    "dive": ([P(dx=2, dy=-2, swell=0.3, eye=2, phase=0), P(dx=3, dy=-3, swell=0.5, eye=2, mouth=1, phase=1),
              P(dx=-3, dy=2, lean=4, squash=0.2, mouth=2, phase=2), P(dx=-5, dy=3, lean=5, mouth=2, phase=3),
              P(dx=-2, dy=1, lean=2, phase=4), P(phase=5)],
             [100, 200, 60, 200, 120, 120], (1, 1)),
    "death": ([P(squash=0.6, eye=2, mouth=2, phase=1), P(burst=1), P(burst=2, alpha=0.5)], [80, 200, 140], None),
}


# Abyssal Hulk. Layout coordinates; shoulders at (21, 17) near and (31, 15) far.
_KW = _steps(19, 29, 39)
_SLAM_DOWN = dict(near_elbow=(12, 25), near_fist=(5, 35))
_QUAKE_DOWN = dict(near_elbow=(12, 25), near_fist=(6, 35), far_elbow=(22, 26), far_fist=(15, 35))
HULK_ANIMS = {
    "idle": ([P(), P(), P(bob=1, glow=2), P(bob=1)], [320, 320, 320, 320], None),
    "walk": ([P(bob=b, near_foot=n, far_foot=f, near_fist=(14 + h, 31), near_elbow=(17 + h, 25), far_fist=(31 - h, 30))
              for (n, f), b, h in zip(_KW, [1, 0, 0, 1, 0, 0], [0, 1, 1, 0, -1, -1])], [140] * 6, None),
    "hit": ([P(dx=2, head=(1, -1), jaw=2, glow=2), P(dx=1)], [100, 180], None),
    # Overhead Slam: the near fist hauled up high behind its head (held), brought down onto the floor ahead of it
    "slam": ([P(dx=1, near_elbow=(21, 11), near_fist=(18, 5)),
              P(dx=2, bob=-1, jaw=2, glow=2, near_elbow=(23, 9), near_fist=(21, 0)),
              P(dx=-1, jaw=2, glow=2, near_elbow=(14, 14), near_fist=(6, 15)),
              P(dx=-2, bob=2, jaw=2, glow=2, dust=1, **_SLAM_DOWN),
              P(dx=-2, bob=1, jaw=1, dust=2, **_SLAM_DOWN),
              P(dx=-1, near_elbow=(15, 26), near_fist=(11, 32)),
              P()],
             [130, 260, 60, 220, 160, 150, 140], (1, 1)),
    # Quake: both fists up (held), both down on the floor; a wave of stone runs out along the floor each way
    # (the game sends the waves on frame 3: fx/abyssal_hulk_fx_0..2)
    "quake": ([P(jaw=1, near_elbow=(21, 11), near_fist=(18, 4), far_elbow=(30, 8), far_fist=(27, 2)),
               P(bob=-1, jaw=2, glow=2, near_elbow=(23, 9), near_fist=(21, -1), far_elbow=(32, 6), far_fist=(29, -2)),
               P(dx=-1, jaw=2, glow=2, near_elbow=(15, 15), near_fist=(8, 16), far_elbow=(24, 14), far_fist=(16, 16)),
               P(dx=-1, bob=3, jaw=2, glow=2, dust=1, **_QUAKE_DOWN),
               P(dx=-1, bob=2, jaw=1, glow=1, dust=2, **_QUAKE_DOWN),
               P(near_elbow=(15, 26), near_fist=(11, 32), far_elbow=(28, 26), far_fist=(25, 31)),
               P()],
              [130, 300, 60, 240, 160, 150, 140], (1, 1)),
    "death": ([P(dx=2, head=(1, -1), jaw=2, glow=2),
               P(bob=6, head=(-1, 6), jaw=2, glow=2, near_elbow=(12, 33), near_fist=(7, 36), far_elbow=(33, 32), far_fist=(36, 36)),
               P(bob=6, head=(-1, 6), jaw=2, glow=0, near_elbow=(12, 33), near_fist=(7, 36), far_elbow=(33, 32), far_fist=(36, 36),
                 alpha=0.45)],
              [90, 240, 140], None),
}


def hulk_wave_fx():
    """The Quake's wave: a ridge of stone shards bursting up from the floor, the Pit's light at its foot, running to
    the left (the game flips it for the right). Three frames, the shards changing; feet on the bottom row."""
    out = []
    for k in range(3):
        rng = random.Random(30 + k)
        c = Canvas(22, 12)
        c.poly([(0, 11), (21, 11), (19, 8), (2, 8)], VIOLET_SH)
        for x in range(2, 20, 3):
            h = rng.randint(4, 9) if 4 < x < 16 else rng.randint(2, 5)
            lean = rng.choice((-1, 0, 1))
            c.poly([(x - 2, 10), (x + 2, 10), (x + lean, 10 - h)], PLATE if (x // 3) % 2 else STONE_H)
        c.line([(2, 10), (19, 10)], VIOLET_MID)
        for x in range(3, 19, 4):
            c.px(x + k % 2, 9, VIOLET_HI)
        c.outline(OUT)
        out.append(c.img)
    return out


# Tear Leech: an inchworm crawl (tail drawn up under a high arch, then the head reaches out as the arch falls);
# planted ends slide back, lifted ends move forward.
LEECH_ANIMS = {
    "idle": ([P(), P(arch=7, glow=2), P(arch=6), P(arch=5, mouth=0)], [250, 250, 250, 250], None),
    "walk": ([P(arch=6, reach=0, tail=0), P(arch=8, reach=-1, tail=-2), P(arch=9, reach=-1, tail=-3),
              P(arch=6, reach=2, tail=-2, mouth=2), P(arch=3, reach=4, tail=0, mouth=2), P(arch=4, reach=2, tail=1)],
             [100] * 6, None),
    "hit": ([P(arch=3, reach=-2, mouth=2, glow=2), P(arch=5, reach=-1)], [90, 160], None),
    # Bite: the head rears up (held), lunges out along the floor and the sucker clamps shut
    "bite": ([P(head=(0, -3), arch=7, tail=1), P(head=(1, -5), arch=8, tail=1, mouth=2, glow=2),
              P(reach=6, arch=4, mouth=2, glow=2), P(reach=7, arch=3, mouth=0, glow=2), P(reach=3, arch=5), P()],
             [110, 220, 60, 180, 130, 130], (1, 1)),
    # Puddle Spring: it slips down into a puddle (held), bursts out low along the floor at the hero and latches on.
    # The game carries it over in a hop during frames 2-4.
    "leap": ([P(sink=4, arch=4), P(sink=9, arch=5, glow=2), P(reach=4, arch=3, mouth=2, glow=2),
              P(reach=6, arch=2, mouth=2, glow=2), P(reach=4, arch=4, mouth=0), P(arch=6, reach=1), P()],
             [120, 240, 80, 140, 130, 120, 120], (1, 1)),
    "death": ([P(arch=3, reach=-2, mouth=2, glow=2), P(arch=1, mouth=2, glow=0), P(arch=1, mouth=2, glow=0, sink=2, alpha=0.45)],
              [80, 220, 120], None),
}


# Murmur Moth: hovering, the wings beating. Its own three attacks (the user: flyers must not all just spit and dive).
MOTH_ANIMS = {
    "idle": ([P(flap=a) for a in (-10, 30, 80, 30)], [90, 90, 90, 90], None),
    "walk": ([P(flap=a) for a in (-15, 40, 90, 40)], [80, 80, 80, 80], None),
    "hit": ([P(flap=100, eye=2, dx=2), P(flap=20, dx=1)], [90, 160], None),
    # Wing Gust (its close attack): wings drawn back high (held), one great beat forward at the hero, who is shoved back
    "gust": ([P(flap=-30, dx=1, eye=2), P(flap=-40, dx=2, eye=2, swell=0.2), P(flap=60, dx=-2, eye=2),
              P(flap=110, dx=-3, eye=2), P(flap=70, dx=-1), P(flap=20)],
             [100, 220, 50, 180, 120, 120], (1, 1)),
    # Wavy Volley: wings up (held), beaten down: three balls of dust fly at the hero in a wave
    "volley": ([P(flap=-25, swell=0.3, eye=2), P(flap=100, swell=0.5, eye=2), P(flap=60, curl=1), P(flap=20)],
               [100, 90, 110, 120], (0, 0)),
    # Pollen Cloud: it climbs and shakes its wings fast (held), the dust pours down onto the hero
    "cloud": ([P(flap=-10, dy=-3, eye=2), P(flap=60, dy=-4, eye=2, swell=0.3), P(flap=-10, dy=-4, eye=2, swell=0.3),
               P(flap=100, dy=-3, eye=2), P(flap=30, dy=-1), P(flap=0)],
              [100, 80, 80, 140, 120, 120], (1, 2)),
    "death": ([P(flap=110, eye=2, dx=2), P(flap=95, eye=0, dy=4), P(flap=95, eye=0, dy=6, alpha=0.45)], [80, 220, 120], None),
}


def moth_cloud_fx():
    """The Pollen Cloud: a drifting patch of glowing dust, clusters of specks (no dither), denser at the middle, three
    twinkling frames on one canvas; feet on the bottom row (it settles on the floor)."""
    out = []
    for k in range(3):
        rng = random.Random(50 + k)
        img = Image.new("RGBA", (34, 22))
        d = ImageDraw.Draw(img)
        for i in range(70):
            x = 17 + rng.gauss(0, 7)
            y = 13 + rng.gauss(0, 4)
            if not (1 <= x < 33 and 1 <= y < 21):
                continue
            col = [TEAL_HI, hexc("#c4e4dc"), TEAL_MID, hexc("#e8fbff")][rng.randrange(4)]
            d.point((int(x), int(y)), fill=col)
            if rng.random() < 0.35:
                d.point((int(x) + 1, int(y)), fill=TEAL_MID)
        for i in range(5):   # a few bright motes
            x, y = rng.randint(6, 28), rng.randint(6, 19)
            d.point((x, y), fill=hexc("#ffffff"))
            d.point((x - 1, y), fill=TEAL_HI); d.point((x + 1, y), fill=TEAL_HI)
        out.append(img)
    return out




# Drowned Mourner: she glides (the hem ripples), no steps.
MOURNER_ANIMS = {
    "idle": ([P(drip=0), P(drip=1, hem=1), P(bob=1, drip=2, hem=1, veil=1), P(bob=1, drip=3, veil=1)], [300] * 4, None),
    "walk": ([P(lean=-1, hem=h, veil=v, drip=i % 4, near_hand=(5 + s, 23), near_elbow=(9 + s, 20))
              for i, (h, v, s) in enumerate(((1, 1, 0), (2, 2, 1), (1, 2, 1), (0, 1, 0), (1, 1, -1), (2, 2, -1)))],
             [110] * 6, None),
    "hit": ([P(lean=2, bob=1, mouth=2, veil=2), P(lean=1, veil=1)], [90, 160], None),
    # Drowned Claw: the far hand drawn up behind her head and veil (held: the face stays clear), raked down in front of her
    "claw": ([P(mouth=2, far_elbow=(18, 11), far_hand=(21, 6), near_elbow=(10, 21), near_hand=(7, 25)),
              P(lean=1, mouth=2, far_elbow=(19, 10), far_hand=(22, 4), near_elbow=(10, 21), near_hand=(7, 25)),
              P(lean=-2, mouth=2, far_elbow=(10, 15), far_hand=(2, 17), near_elbow=(10, 21), near_hand=(8, 26)),
              P(lean=-2, mouth=2, far_elbow=(9, 19), far_hand=(3, 24), near_elbow=(10, 21), near_hand=(8, 26)),
              P(lean=-1, far_elbow=(13, 20), far_hand=(9, 25)), P()],
             [120, 220, 50, 180, 130, 130], (1, 1)),
    # Wail: she throws her head back, arms spread, the light rising in her throat (held), then screams forward:
    # a ring of sound runs out along the floor each way (fx/drowned_mourner_fx_0..2)
    "wail": ([P(lean=1, bob=-1, mouth=1, wail=1, veil=1, near_elbow=(8, 22), near_hand=(5, 27), far_elbow=(19, 22), far_hand=(21, 27)),
              P(lean=1, bob=-1, mouth=2, wail=2, veil=2, near_elbow=(8, 22), near_hand=(4, 27), far_elbow=(19, 22), far_hand=(22, 27)),
              P(lean=1, bob=-1, mouth=2, wail=1, veil=3, near_elbow=(8, 22), near_hand=(4, 27), far_elbow=(19, 22), far_hand=(22, 27)),
              P(lean=-2, mouth=2, wail=2, veil=4, near_elbow=(10, 22), near_hand=(9, 27), far_elbow=(18, 22), far_hand=(19, 27)),
              P(lean=-1, mouth=2, wail=1, veil=3), P(veil=1)],
             [130, 160, 160, 260, 160, 140], (1, 2)),
    "death": ([P(lean=2, bob=1, mouth=2, veil=2),
               P(bob=10, lean=-3, mouth=2, veil=-2, near_elbow=(6, 30), near_hand=(2, 34), far_elbow=(19, 30), far_hand=(22, 34)),
               P(bob=10, lean=-3, mouth=2, veil=-2, near_elbow=(6, 30), near_hand=(2, 34), far_elbow=(19, 30), far_hand=(22, 34),
                 alpha=0.45)],
              [80, 220, 120], None),
}


def mourner_wail_fx():
    """The Wail's sound running along the floor (drawn running left, flipped for the right): three nested arcs of
    teal light, low enough to jump, the front one brightest. Three frames, the arcs moving out."""
    out = []
    for k in range(3):
        img = Image.new("RGBA", (22, 16))
        d = ImageDraw.Draw(img)
        for i, col in enumerate((TEAL_HI, TEAL_MID, hexc("#2f5a68"))):
            x0 = 1 + i * 5 + k
            # a ")" turned to face left: the left half of a tall ellipse standing on the floor
            d.arc([x0, 1, x0 + 14, 29], 180, 270, fill=col, width=2 if i == 0 else 1)
            d.arc([x0, 1, x0 + 14, 29], 160, 180, fill=col)
        d.point((1 + k, 15), fill=hexc("#e8fbff"))
        out.append(img)
    return out


# Brood of the Mother: a tetrapod gait (near 0, 2 with far 1, 3; then the others). Planted tips slide back, lifted
# ones swing forward a little up, the knee rising with them.
_SP = [(-2, 0), (0, 0), (2, 0), (2, 1), (0, 2), (-2, 1)]


def _brood_walk(i):
    near, far = {}, {}
    for side, base, out, grp in (("n", BROOD_NEAR, near, (0, 2)), ("f", BROOD_FAR, far, (1, 3))):
        for j, (hip, knee, tip) in enumerate(base):
            ox_, lift = _SP[i] if j in grp else _SP[(i + 3) % 6]
            out[j] = ((knee[0] + ox_ * 0.5, knee[1] - lift), (tip[0] + ox_, 33 - lift * 2))
    return dict(near=near, far=far)


BROOD_ANIMS = {
    "idle": ([P(), P(pulse=1, glow=2), P(bob=1, pulse=1, fangs=1), P(bob=1)], [280] * 4, None),
    "walk": ([P(bob=[0, 1, 0, 0, 1, 0][i], **_brood_walk(i)) for i in range(6)], [110] * 6, None),
    "hit": ([P(dx=2, bob=1, fangs=1, glow=2, pulse=1), P(dx=1)], [90, 170], None),
    # Leg Stab: it rears up on its back legs, the two front legs raised (held), and drives them down in front of it
    "stab": ([P(bob=-2, fangs=1, near={0: ((6, 2), (0, 12)), 1: ((12, 1), (7, 14))}, far={0: ((9, 4), (3, 14))}),
              P(bob=-3, dx=1, fangs=1, glow=2, near={0: ((6, -2), (-1, 7)), 1: ((12, -2), (6, 9))}, far={0: ((9, 0), (2, 9))}),
              P(dx=-2, fangs=1, glow=2, near={0: ((3, 8), (-4, 33)), 1: ((9, 7), (3, 33))}, far={0: ((6, 9), (-1, 33))}),
              P(dx=-2, bob=1, fangs=1, glow=2, near={0: ((3, 9), (-4, 33)), 1: ((9, 8), (3, 33))}, far={0: ((6, 10), (-1, 33))}),
              P(dx=-1, near={0: ((5, 9), (-1, 33))}),
              P()],
             [130, 260, 60, 220, 150, 140], (1, 1)),
    # Pounce: it sinks low on its legs (held), springs, legs tucked with the front pair reaching out, lands on the hero
    "leap": ([P(bob=3, fangs=1), P(bob=4, pulse=1, glow=2, fangs=1),
              P(lift_y=6, bob=-1, tuck=0.6, fangs=1, glow=2),
              P(lift_y=9, tuck=1, fangs=1, glow=2, near={0: ((5, 12), (-4, 20)), 1: ((11, 12), (2, 22))}),
              P(lift_y=2, bob=1, fangs=1, near={0: ((4, 9), (-3, 33)), 1: ((10, 8), (3, 33))}),
              P(bob=2), P()],
             [120, 280, 80, 160, 120, 130, 130], (1, 1)),
    "death": ([P(dx=2, bob=1, fangs=1, glow=2, pulse=1), P(limp=True, bob=5, glow=0, fangs=1), P(limp=True, bob=5, glow=0, fangs=1, alpha=0.45)],
              [80, 220, 120], None),
}


# Shrieker
_SKW = _steps(12, 19, 36)
SHRIEKER_ANIMS = {
    "idle": ([P(), P(), P(bob=1, jaw=1), P(bob=1)], [280] * 4, None),
    "walk": ([P(bob=b, near_foot=n, far_foot=f, near_hand=(7 + h, 29), near_elbow=(16 + h, 22), far_hand=(17 - h, 29))
              for (n, f), b, h in zip(_SKW, [0, 1, 0, 0, 1, 0], [0, 1, 2, 1, 0, -1])], [110] * 6, None),
    "hit": ([P(lean=2, bob=1, jaw=1), P(lean=1)], [90, 160], None),
    # Rake: the near arm raised up and back, the elbow high by the back of the skull, claws over it (held: the face stays
    # clear; a level arm across the chest read as broken), raked down across the floor in front of it
    "rake": ([P(jaw=1, near_elbow=(17, 8), near_hand=(19, 2)), P(lean=1, jaw=1, near_elbow=(18, 6), near_hand=(20, -1)),
              P(lean=-2, jaw=1, near_elbow=(11, 17), near_hand=(3, 21)), P(lean=-2, jaw=1, near_elbow=(10, 23), near_hand=(3, 30)),
              P(lean=-1, near_elbow=(14, 23), near_hand=(6, 30)), P()],
             [120, 220, 50, 200, 130, 130], (1, 1)),
    # Stunning Scream: it throws its head back, the jaw swings open, the light rises in its throat (held), then it
    # screams forward: a ring of sound (fx) roots the hero for a moment
    "scream": ([P(lean=1, bob=-1, jaw=1, glow=1), P(lean=1, bob=-1, jaw=2, glow=2), P(lean=1, bob=-1, jaw=2, glow=1),
                P(lean=-2, jaw=2, glow=2), P(lean=-1, jaw=2, glow=1), P(jaw=1)],
               [120, 160, 160, 260, 160, 140], (1, 2)),
    "death": ([P(lean=2, bob=1, jaw=1),
               P(bob=8, lean=-2, jaw=2, near_elbow=(12, 31), near_hand=(4, 35), far_elbow=(25, 31), far_hand=(24, 35),
                 near_foot=(11, 36), far_foot=(21, 36)),
               P(bob=8, lean=-2, jaw=2, near_elbow=(12, 31), near_hand=(4, 35), far_elbow=(25, 31), far_hand=(24, 35),
                 near_foot=(11, 36), far_foot=(21, 36), alpha=0.45)],
              [80, 220, 120], None),
}


def scream_ring_fx(n=112):
    """The Scream's ring of sound at its full size (3.5 units = 112 px across), so the game only ever shrinks it while
    it swells out from the maw: scaled up, its pixels came out bigger than the world's."""
    img = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(img)
    d.ellipse([1, 1, n - 2, n - 2], outline=TEAL_MID, width=2)
    d.ellipse([4, 4, n - 5, n - 5], outline=TEAL_HI)
    d.ellipse([9, 9, n - 10, n - 10], outline=hexc("#2f5a68"))
    return [img, img, img]


# Echo Bat: hovering on quick beats; its own two attacks (no plain volley, no dive).
BAT_ANIMS = {
    "idle": ([P(flap=a) for a in (-30, 0, 40, 0)], [80] * 4, None),
    "walk": ([P(flap=a) for a in (-35, 10, 60, 10)], [70] * 4, None),
    "hit": ([P(flap=70, mouth=1, dx=2), P(flap=0, dx=1)], [90, 160], None),
    # Swoop Bite: it pulls up and back, ears pricked (held), folds its wings and shoots through the hero, jaws open,
    # out past him (the game carries it through)
    "swoop": ([P(dx=2, dy=-2, flap=-40, mouth=1), P(dx=3, dy=-3, flap=-45, ears=1, mouth=2, glow=2),
               P(tuck=1, flap=20, dx=-3, dy=1, mouth=2), P(tuck=1, flap=25, dx=-5, dy=2, mouth=2),
               P(tuck=0.5, flap=-10, dx=-2), P(flap=0)],
              [100, 200, 60, 200, 120, 120], (1, 1)),
    # Echo Screech: ears lit, the mouth wide (held), then the screech: a ring of sound (fx) slows the hero
    "screech": ([P(ears=1, glow=2, mouth=1, flap=-20), P(ears=2, glow=2, mouth=2, flap=20), P(ears=2, glow=2, mouth=2, flap=-20),
                 P(mouth=2, glow=2, flap=60, dx=1), P(mouth=1, flap=0), P(flap=-10)],
                [100, 120, 120, 220, 140, 120], (1, 2)),
    "death": ([P(flap=70, mouth=2, dx=2), P(tuck=0.8, flap=80, dy=4, glow=0, mouth=1), P(tuck=0.8, flap=80, dy=6, glow=0, alpha=0.45)],
              [80, 220, 120], None),
}


# Echo (Отзвук): a ghost gliding on its tail. Its one attack is the Claw; the game replays it 0.5 s later as a
# faint copy where it stood (the echo strike), so the frames carry no echo of their own.
_ECHO_DEAD = dict(bob=8, lean=-2, eyes=0, ghost=0, near_elbow=(8, 22), near_hand=(2, 27), far_elbow=(23, 22), far_hand=(18, 27))
ECHO_ANIMS = {
    "idle": ([P(), P(bob=-1, trail=1), P(bob=-1, trail=2, ghost=3), P(trail=1)], [280] * 4, None),
    "walk": ([P(lean=-1, bob=b, trail=t, ghost=3) for b, t in zip([0, -1, -1, 0, -1, -1], [1, 2, 3, 2, 1, 0])],
             [110] * 6, None),
    "hit": ([P(lean=2, bob=1, eyes=2, ghost=4), P(lean=1, ghost=3)], [90, 160], None),
    # Claw: the near arm goes up and back, the elbow high behind the hood, the claws over it (held), then raked
    # down in front of it to the floor
    "claw": ([P(eyes=2, near_elbow=(18, 10), near_hand=(15, 4)),
              P(lean=1, bob=-1, eyes=2, ghost=3, near_elbow=(20, 7), near_hand=(15, 0)),
              P(lean=-2, eyes=2, ghost=4, near_elbow=(9, 19), near_hand=(2, 14)),
              P(lean=-2, eyes=2, ghost=4, near_elbow=(8, 22), near_hand=(1, 25)),
              P(lean=-1, near_elbow=(7, 22), near_hand=(2, 22)), P()],
             [120, 220, 50, 200, 130, 130], (1, 1)),
    "death": ([P(lean=2, bob=1, eyes=2, ghost=4), P(**_ECHO_DEAD), P(**_ECHO_DEAD, alpha=0.45)], [80, 220, 120], None),
}


# Bridge Hanged: the plain swing is the Rope Lash (the rope in the frames, ~2.5 units out); the Lasso is a move:
# the noose twirled over the head (held), thrown (the game flies the noose and the taut rope), then hauled in.
_HGW = _steps(11, 18, 39)
_HANG_DEAD = dict(bob=9, lean=-3, tilt=2, coil=False, near_elbow=(13, 22), near_hand=(7, 28), far_elbow=(22, 23), far_hand=(19, 29),
                  near_foot=(10, 39), far_foot=(20, 39))
_RAISED = dict(coil=False, near_elbow=(19, 8), near_hand=(15, 2))
HANGED_ANIMS = {
    "idle": ([P(), P(noose_sway=1), P(bob=1, tilt=1, noose_sway=1), P(bob=1, tilt=1)], [300] * 4, None),
    "walk": ([P(bob=b, near_foot=n, far_foot=f, noose_sway=w, near_hand=(5 + h, 21), near_elbow=(10 + h, 23))
              for (n, f), b, w, h in zip(_HGW, [0, 1, 0, 0, 1, 0], [0, 1, 2, 1, 0, -1], [0, 1, 1, 0, -1, -1])], [120] * 6, None),
    "hit": ([P(lean=2, bob=1, tilt=-1, noose_sway=2), P(lean=1, noose_sway=1)], [90, 160], None),
    # Rope Lash: the arm up and back over the head, the rope trailing down his back (held), then cracked out ahead
    # of him at chest height, dropping to the floor and drawn back into the coil
    "lash": ([P(**_RAISED, noose_sway=1, rope=[(15, 2), (21, 1), (26, 5), (27, 12)]),
              P(**{**_RAISED, "near_elbow": (20, 7), "near_hand": (16, 1)}, lean=1, noose_sway=2,
                rope=[(16, 1), (22, 0), (27, 5), (28, 13)]),
              P(lean=-2, coil=False, near_elbow=(10, 17), near_hand=(4, 15), rope=[(4, 15), (-6, 12), (-14, 14), (-18, 19)]),
              P(lean=-2, coil=False, near_elbow=(10, 21), near_hand=(3, 18), rope=[(3, 18), (-12, 19), (-24, 19), (-27, 17)]),
              P(lean=-1, coil=False, near_elbow=(10, 22), near_hand=(4, 20), rope=[(4, 20), (-6, 27), (-15, 35), (-20, 39)]),
              P(coil=False, near_elbow=(10, 23), near_hand=(5, 21), rope=[(5, 21), (2, 30), (-3, 36), (-7, 39)]),
              P()],
             [130, 240, 50, 200, 120, 120, 110], (1, 1)),
    # Lasso: the noose twirled over his head (held), thrown forward, then hauled in hand over hand (the game pulls
    # the hero)
    "lasso": ([P(**_RAISED, tilt=-1, rope=[(15, 2), (11, -2)], loop=3), P(**_RAISED, tilt=-1, rope=[(15, 2), (19, -2)], loop=3),
               P(lean=-2, coil=False, near_elbow=(10, 17), near_hand=(3, 14)),
               P(lean=2, coil=False, near_elbow=(19, 21), near_hand=(13, 19)),
               P(lean=3, bob=1, coil=False, near_elbow=(21, 22), near_hand=(16, 21)),
               P(lean=1, near_elbow=(12, 23), near_hand=(6, 21)), P()],
              [140, 140, 80, 200, 200, 140, 110], (0, 1)),
    "death": ([P(lean=2, bob=1, tilt=-1, noose_sway=2), P(**_HANG_DEAD), P(**_HANG_DEAD, alpha=0.45)], [80, 220, 120], None),
}


def noose_fx():
    """The Lasso's flying noose (the game draws the rope to it): a small loop of hemp with its knot, 9x9."""
    img = Image.new("RGBA", (9, 9))
    t = Canvas(9, 9)
    t.ell(0, 1, 8, 8, HEMP)
    t.ell(2, 3, 6, 6, (0, 0, 0, 0))
    a = np.array(t.img)
    a[3:6, 3:6, 3] = 0
    a[4, 2:7, 3] = np.where(a[4, 2:7, 3] > 0, a[4, 2:7, 3], 0)
    t.img = Image.fromarray(a)
    t.d = ImageDraw.Draw(t.img)
    t.outline(OUT)
    t.img.putpixel((7, 1), RAMPS[HEMP][0])
    img.alpha_composite(t.img)
    return [img, img, img]


# Abyss Bellringer: the bell is a pendulum on its chain in every animation. The plain swing is the Bell Slam (up and
# back over the hump, held, then down onto the floor ahead); the Toll is a move: the bell raised and shaken, the
# runes flare and a ring of sound (fx) shoves the hero away.
_RGW = _steps(22, 33, 43)
_RING_DEAD = dict(bob=8, lean=-2, jaw=1, near_elbow=(18, 29), near_fist=(10, 30), far_elbow=(38, 27), far_fist=(36, 32),
                  bell=(8, 45), bell_turn=90)
RINGER_ANIMS = {
    "idle": ([P(bell_turn=t, bob=b) for t, b in zip([0, 4, 0, -4], [0, 0, 1, 1])], [300] * 4, None),
    "walk": ([P(bob=b, near_foot=n, far_foot=f, bell_turn=t, near_fist=(11 + h, 22), near_elbow=(18 + h, 28),
                bell=(9 + h, 38))
              for (n, f), b, t, h in zip(_RGW, [0, 1, 1, 0, 1, 1], [6, 3, -3, -6, -3, 3], [0, 1, 1, 0, -1, -1])],
             [130] * 6, None),
    "hit": ([P(lean=2, bob=1, jaw=1, bell_turn=-15, bell=(11, 38)), P(lean=1, bell_turn=-6, bell=(10, 38))], [100, 170], None),
    # Bell Slam: the fist up and back over the hump, the bell swung behind him (held), over in an arc, down on its
    # mouth on the floor ahead (held), dragged back
    "slam": ([P(lean=1, near_elbow=(29, 12), near_fist=(23, 5), bell=(30, 15), bell_turn=-50),
              P(lean=2, bob=-1, near_elbow=(31, 10), near_fist=(25, 2), bell=(33, 13), bell_turn=-75),
              P(lean=-2, jaw=1, near_elbow=(17, 24), near_fist=(10, 16), bell=(3, 18), bell_turn=120),
              P(lean=-3, bob=1, jaw=1, near_elbow=(17, 29), near_fist=(9, 31), bell=(1, 43), bell_turn=0, ring=1),
              P(lean=-2, bob=1, near_elbow=(17, 29), near_fist=(9, 31), bell=(1, 43), bell_turn=0),
              P(lean=-1, near_elbow=(18, 28), near_fist=(10, 25), bell=(6, 40), bell_turn=-10), P(bell_turn=4)],
             [150, 260, 60, 220, 140, 140, 130], (1, 1)),
    # Toll: the bell lifted before his chest and shaken (held), the runes flaring; then one great toll, the jaw open
    "toll": ([P(near_elbow=(18, 25), near_fist=(12, 15), bell=(9, 32), bell_turn=0, ring=1),
              P(jaw=1, near_elbow=(18, 25), near_fist=(12, 15), bell=(9, 32), bell_turn=-28, ring=1),
              P(jaw=1, near_elbow=(18, 25), near_fist=(12, 15), bell=(9, 32), bell_turn=28, ring=2),
              P(lean=-1, jaw=2, near_elbow=(18, 25), near_fist=(12, 15), bell=(9, 32), bell_turn=0, ring=2),
              P(jaw=1, near_elbow=(18, 26), near_fist=(12, 18), bell=(9, 35), bell_turn=-8, ring=1), P(bell_turn=4)],
             [150, 150, 150, 260, 160, 140], (1, 2)),
    "death": ([P(lean=2, bob=1, jaw=1, bell_turn=-20, bell=(12, 38)), P(**_RING_DEAD), P(**_RING_DEAD, alpha=0.45)],
              [90, 240, 130], None),
}


# Turnkey: the plain swing is the Cudgel (up and back over his head, held, then down ahead of him); the Key Throw
# is a move: a bundle of keys drawn back in the far fist (held) and thrown (the game flies it in an arc onto a mark).
_TKW = _steps(11, 18, 40)
_TK_DEAD = dict(bob=9, lean=-2, near_elbow=(12, 26), near_fist=(6, 29), club=-10, far_elbow=(21, 26), far_fist=(19, 30))
TURNKEY_ANIMS = {
    "idle": ([P(), P(keys=6), P(bob=1, keys=3), P(bob=1, keys=-3)], [300] * 4, None),
    "walk": ([P(bob=b, near_foot=n, far_foot=f, keys=k, near_fist=(9 + h, 27), near_elbow=(15 + h, 27), club=65 - 3 * h)
              for (n, f), b, k, h in zip(_TKW, [0, 1, 0, 0, 1, 0], [8, 4, -4, -8, -4, 4], [0, 1, 1, 0, -1, -1])],
             [115] * 6, None),
    "hit": ([P(lean=2, bob=1, keys=12, club=85), P(lean=1, keys=6, club=72)], [90, 160], None),
    # Cudgel: the club up and back over his head, the elbow high behind it (held), then brought down ahead of him
    "cudgel": ([P(lean=1, near_elbow=(20, 13), near_fist=(19, 6), club=150, keys=-4),
                P(lean=2, bob=-1, near_elbow=(21, 12), near_fist=(20, 4), club=170, keys=-6),
                P(lean=-2, near_elbow=(10, 21), near_fist=(2, 16), club=40, keys=6),
                P(lean=-3, bob=1, near_elbow=(12, 23), near_fist=(5, 22), club=-25, keys=10),
                P(lean=-1, near_elbow=(13, 26), near_fist=(6, 26), club=20, keys=6), P(keys=2)],
               [140, 240, 50, 200, 140, 130], (1, 1)),
    # Key Throw: a bundle of keys in the far fist drawn back and up (held), then flung forward over his head
    "throw": ([P(far_keys=True, far_elbow=(22, 11), far_fist=(19, 3)),
               P(lean=1, bob=-1, far_keys=True, far_elbow=(23, 9), far_fist=(20, 1)),
               P(lean=-2, far_elbow=(11, 13), far_fist=(3, 12), keys=6),
               P(lean=-1, far_elbow=(13, 19), far_fist=(7, 21), keys=4), P()],
              [140, 240, 70, 200, 140], (1, 1)),
    "death": ([P(lean=2, bob=1, keys=12, club=85), P(**_TK_DEAD), P(**_TK_DEAD, alpha=0.45)], [80, 220, 120], None),
}


def key_fx():
    """The thrown bundle of keys (the game spins it on its arc): a brass ring with three keys, 9x9, centred."""
    t = Canvas(9, 9)
    t.ell(1, 1, 6, 6, RUST)
    for x0, y0, x1, y1 in ((5, 5, 8, 8), (3, 6, 3, 8), (6, 3, 8, 2)):
        t.line([(x0, y0), (x1, y1)], RUST)
    a = np.array(t.img)
    a[3:5, 3:5, 3] = 0
    t.img = Image.fromarray(a)
    t.d = ImageDraw.Draw(t.img)
    t.outline(OUT)
    t.img.putpixel((2, 2), RAMPS[RUST][0])
    return [t.img, t.img, t.img]


# Brander: sparks fly off the hot brand in every frame (`sparks` = frame index). The plain swing is the Iron Thrust
# (the iron drawn back white-hot, held, then thrust ahead at chest height); the Brand is a move: the iron raised up
# behind his head (held), brought down onto the hero, who burns.
_BRW = _steps(11, 18, 40)
_BR_DEAD = dict(bob=9, lean=-2, heat=0, near_elbow=(13, 27), near_fist=(6, 30), iron=-3, far_elbow=(21, 27), far_fist=(19, 31))
_LEVEL = dict(two_hand=True, iron=0, reach=17, butt=9)   # the spear levelled at chest height, both hands on it
BRANDER_ANIMS = {
    "idle": ([P(sparks=i, bob=1 if i >= 2 else 0) for i in range(4)], [260] * 4, None),
    "walk": ([P(sparks=i, bob=b, near_foot=n, far_foot=f, near_fist=(8 + h, 24), near_elbow=(14 + h, 26))
              for i, ((n, f), b, h) in enumerate(zip(_BRW, [0, 1, 0, 0, 1, 0], [0, 1, 1, 0, -1, -1]))], [115] * 6, None),
    "hit": ([P(sparks=1, lean=2, bob=1, iron=88), P(sparks=2, lean=1, iron=85)], [90, 160], None),
    # Iron Thrust: the iron levelled in both hands and drawn back, white-hot (held), then stabbed out like a spear
    "thrust": ([P(**_LEVEL, sparks=0, heat=2, lean=1, near_elbow=(17, 27), near_fist=(13, 24)),
                P(**_LEVEL, sparks=1, heat=2, lean=2, near_elbow=(18, 27), near_fist=(15, 24)),
                P(**_LEVEL, sparks=2, heat=2, lean=-3, near_elbow=(10, 24), near_fist=(4, 23), near_foot=(9, 40)),
                P(**_LEVEL, sparks=3, heat=2, lean=-3, near_elbow=(10, 24), near_fist=(4, 23), near_foot=(9, 40)),
                P(**_LEVEL, sparks=4, lean=-1, near_elbow=(14, 26), near_fist=(9, 24)), P(sparks=0)],
               [130, 240, 50, 200, 140, 130], (1, 1)),
    # Brand: the spear drawn far back, white-hot, sparks streaming (held), then a long lunge onto the hero
    "brand": ([P(**{**_LEVEL, "iron": -5}, sparks=0, heat=2, lean=2, near_elbow=(19, 27), near_fist=(16, 23)),
               P(**{**_LEVEL, "iron": -8}, sparks=1, heat=2, lean=3, bob=-1, near_elbow=(20, 27), near_fist=(18, 23)),
               P(**{**_LEVEL, "iron": -8}, sparks=2, heat=2, lean=3, bob=-1, near_elbow=(20, 27), near_fist=(18, 23)),
               P(**_LEVEL, sparks=3, heat=2, lean=-4, bob=1, near_elbow=(9, 24), near_fist=(2, 24), near_foot=(7, 40)),
               P(**_LEVEL, sparks=4, heat=2, lean=-4, bob=1, near_elbow=(9, 24), near_fist=(2, 24), near_foot=(7, 40)),
               P(**_LEVEL, sparks=0, lean=-1, near_elbow=(14, 26), near_fist=(9, 24)), P(sparks=1)],
              [140, 160, 160, 60, 240, 140, 130], (1, 2)),
    "death": ([P(sparks=2, lean=2, bob=1, iron=88), P(**_BR_DEAD, reach=17, butt=9), P(**_BR_DEAD, reach=17, butt=9, alpha=0.45)],
              [80, 220, 120], None),
}


# Escaped Prisoner: the plain swing is the Shackle Flail (both shackled fists raised behind his head, held, the chain
# brought down ahead of him twice: MobMoves.Extra); the Floor Lunge is a move: a low crouch (held), then a dive along
# the floor through the hero (the game carries it; jumped over).
_PRW = _steps(9, 18, 38)
_PR_UP = dict(near_elbow=(17, 13), near_hand=(15, 5), far_elbow=(19, 14), far_hand=(18, 6), sag=1)
_PR_DOWN = dict(near_elbow=(10, 22), near_hand=(2, 25), far_elbow=(14, 23), far_hand=(6, 27), sag=3)
_PR_DIVE = dict(lean=-4, bob=5, near_elbow=(8, 26), near_hand=(0, 30), far_elbow=(11, 27), far_hand=(3, 31), sag=0,
                near_foot=(15, 38), far_foot=(23, 38))
_PR_DEAD = dict(bob=9, lean=-3, near_elbow=(10, 28), near_hand=(3, 33), far_elbow=(16, 29), far_hand=(8, 34), sag=0,
                near_foot=(9, 38), far_foot=(20, 38))
PRISONER_ANIMS = {
    "idle": ([P(), P(sag=1), P(bob=1, sag=2), P(bob=1, sag=1)], [280] * 4, None),
    "walk": ([P(bob=b, near_foot=n, far_foot=f, sag=s_, near_hand=(5 + h, 23), far_hand=(11 + h, 26))
              for (n, f), b, s_, h in zip(_PRW, [0, 1, 0, 0, 1, 0], [0, 2, 3, 1, 2, 3], [0, 1, 1, 0, -1, -1])], [110] * 6, None),
    "hit": ([P(lean=2, bob=1, sag=4), P(lean=1, sag=2)], [90, 160], None),
    "flail": ([P(**_PR_UP, lean=1), P(**_PR_UP, lean=2, bob=-1),
               P(**_PR_DOWN, lean=-2), P(**_PR_DOWN, lean=-3, bob=1),
               P(near_elbow=(12, 18), near_hand=(6, 14), far_elbow=(15, 19), far_hand=(9, 15), lean=-1, sag=1),
               P(**_PR_DOWN, lean=-3, bob=1), P(sag=2)],
              [130, 220, 50, 160, 90, 160, 130], (1, 1)),
    "lunge": ([P(lean=2, bob=3, sag=2), P(lean=3, bob=4, sag=3, near_foot=(11, 38), far_foot=(21, 38)),
               P(**_PR_DIVE), P(**_PR_DIVE), P(lean=-1, bob=2, sag=2), P()],
              [140, 240, 60, 260, 160, 140], (1, 1)),
    "death": ([P(lean=2, bob=1, sag=4), P(**_PR_DEAD), P(**_PR_DEAD, alpha=0.45)], [80, 220, 120], None),
}


def brazier_fx():
    """The Brazier Imp's fx: 0 a falling coal (5x5, centred; the game spins it), 1-3 the burning patch on the floor
    (32x12, flames standing on the bottom row): tongues per pixel column from two sine waves and noise, yellow at the
    root, orange, red at the tip, gaps between them; three phases the game flickers through."""
    t = Canvas(5, 5)
    t.ell(0.5, 0.5, 4.5, 4.5, HOT)
    t.outline(RAMPS[HOT][2])
    t.img.putpixel((1, 1), RAMPS[HOT][0]); t.img.putpixel((2, 2), RAMPS[HOT][0])
    out = [t.img]
    rng = random.Random(41)
    noise = [rng.random() for _ in range(32 * 3)]
    for ph in range(3):
        im = Image.new("RGBA", (32, 12))
        for x in range(32):
            edge = min(x, 31 - x)
            h = 3 + 3.2 * math.sin(x * 0.55 + ph * 2.1) + 2.2 * math.sin(x * 1.3 - ph * 1.4) + noise[ph * 32 + x] * 2.5
            h = min(h, 2 + edge * 1.2)
            if h < 1.5:
                h = 1   # embers between the tongues
            for y in range(int(h)):
                u = y / max(h, 1)
                col = RAMPS[HOT][0] if u < 0.3 else HOT if u < 0.65 else RAMPS[HOT][2]
                im.putpixel((x, 11 - y), col + (255,) if len(col) == 3 else col)
        for x in range(1, 31):   # the glowing coals along the floor
            if (x + ph) % 4 == 0:
                im.putpixel((x, 11), RAMPS[HOT][0] + (255,) if len(RAMPS[HOT][0]) == 3 else RAMPS[HOT][0])
        out.append(im)
    return out


# Brazier Imp: a flyer with no plain volley. Its plain swing is the Brazier Bash (it swings the brazier on its chains
# into the hero); its move is the Spill: it tips the brazier forward (held, sparks streaming), the coals fly out onto
# the floor at the hero (fx 0, the game throws them) and burn there (fx 1-3).
BRAZIER_ANIMS = {
    "idle": ([P(flap=a, sparks=i, swing=w) for i, (a, w) in enumerate(zip((-30, 0, 35, 0), (0, 1, 0, -1)))], [90] * 4, None),
    "walk": ([P(flap=a, sparks=i, swing=w) for i, (a, w) in enumerate(zip((-35, 10, 50, 10), (1, 2, 1, 0)))], [75] * 4, None),
    "hit": ([P(flap=50, mouth=1, dx=2, swing=3), P(flap=0, dx=1, swing=1)], [90, 160], None),
    # Brazier Bash: the brazier swung back under it (held), then forward into the hero on its chains
    "bash": ([P(flap=-30, swing=5, tip=-25, sparks=0, mouth=1), P(flap=-35, swing=6, tip=-30, sparks=1, mouth=1, dy=-1),
              P(flap=40, swing=-6, tip=35, sparks=2, dx=-1), P(flap=20, swing=-7, tip=40, sparks=3, dx=-1),
              P(flap=0, swing=-2, tip=10, sparks=0), P(flap=-10, sparks=1)],
             [110, 200, 50, 180, 120, 110], (1, 1)),
    # Spill: it rises, tips the brazier forward, cackling (held), then pours the coals out (the game throws them)
    "spill": ([P(flap=-30, dy=-2, tip=20, mouth=1, sparks=0), P(flap=10, dy=-3, tip=35, mouth=1, sparks=1),
               P(flap=-30, dy=-3, tip=35, mouth=1, sparks=2), P(flap=40, dy=-2, tip=95, coals=0, mouth=1),
               P(flap=0, dy=-1, tip=60, coals=0), P(flap=-20, tip=10, coals=1), P(flap=0)],
              [110, 150, 150, 70, 220, 140, 120], (1, 2)),
    "death": ([P(flap=60, mouth=1, dx=2, swing=3), P(flap=80, dy=3, coals=0, tip=60, swing=-3),
               P(flap=80, dy=4, coals=0, tip=60, swing=-3, alpha=0.45)], [80, 220, 120], None),
}


def cage_fx():
    """The Living Cage's fx: 0 the cage it drops on the hero (24x30, standing on its bottom row): two iron posts, a
    roof, a floor plate, rusted bars, empty inside."""
    t = Canvas(24, 30)
    t.poly([(2, 4), (5, 1), (18, 1), (21, 4), (21, 27), (2, 27)], (0, 0, 0, 0))
    t.rect(1, 4, 2, 28, BARS); t.rect(21, 4, 22, 28, BARS)
    t.poly([(5, 0), (18, 0), (22, 4), (1, 4)], BARS)
    t.rect(0, 27, 23, 29, BARS)
    for x in range(5, 20, 3):
        t.line([(x, 5), (x, 26)], RAMPS[BARS][1])
    t.line([(3, 15), (20, 15)], RAMPS[BARS][1])
    t.outline(OUT)
    t.line([(1, 5), (1, 27)], RAMPS[BARS][0]); t.line([(6, 1), (17, 1)], RAMPS[BARS][0])
    out = [t.img]
    # 1-4: the dust of the Cage Slam (40x20, on the bottom row, centred): puffs rolling out both ways along the floor
    # and rising, chips of stone flung up, thinning out
    DUST = ramp("#b4aab8", "#8a8094", "#635b6e")
    rng = random.Random(7)
    puffs = [(rng.uniform(-1, 1), rng.uniform(0.6, 1.0)) for _ in range(9)]
    chips = [(rng.uniform(-1, 1), rng.uniform(0.5, 1.0)) for _ in range(5)]
    for k in range(4):
        u = (k + 1) / 4
        d = Canvas(40, 20)
        for sx, sz in puffs:
            x = 20 + sx * (7 + 11 * u)
            r = (3.2 + 3.0 * u) * sz
            y = 19 - r * 0.7 - 4 * u * (1 - abs(sx))
            d.ell(x - r, y - r * 0.8, x + r, y + r * 0.8, DUST)
        autoshade(d)
        a = np.array(d.img)
        a[..., 3] = (a[..., 3] * (1.0 if k < 2 else 0.7 if k == 2 else 0.4)).astype(np.uint8)
        d.img = Image.fromarray(a)
        d.d = ImageDraw.Draw(d.img)
        for sx, h in chips:   # chips of stone flung up and falling back
            x = 20 + sx * (5 + 11 * u)
            y = 18 - 14 * h * (4 * u * (1 - u) + 0.15)
            if 0 <= y < 20:
                d.img.putpixel((int(x), int(y)), RAMPS[DUST][2] + (255,) if len(RAMPS[DUST][2]) == 3 else RAMPS[DUST][2])
        out.append(d.img)
    return out


# Living Cage (heavy): the plain swing is the Cage Slam: both hands take the cage off his back and heave it up over
# his head (held), then bring it down on the floor ahead of him (held at the impact). The move is the Cage Drop: one
# arm raised, the prisoner screaming (held), the arm brought down; the game drops a cage on the hero from above.
_CGW = _steps(13, 22, 50)
_CG_UP = dict(straps=False, cage=(24, -13), near_elbow=(19, 11), near_fist=(18, 5), far_elbow=(26, 11), far_fist=(27, 5),
              captive=1)
_CG_DOWN = dict(straps=False, cage=(-12, 30), lean=-4, bob=3, near_elbow=(3, 25), near_fist=(-6, 20),
                far_elbow=(6, 26), far_fist=(-3, 19), captive=2)
_CG_DEAD = dict(bob=11, lean=-3, straps=False, cage=(38, 37), cage_turn=-90, near_elbow=(9, 33), near_fist=(2, 39),
                near_foot=(17, 50), far_foot=(25, 50))
CAGE_ANIMS = {
    "idle": ([P(), P(bob=1), P(bob=1, captive=1), P(bob=0, captive=1)], [300] * 4, None),
    "walk": ([P(bob=b_, near_foot=n, far_foot=f_, near_fist=(7 + h, 36), near_elbow=(9 + h, 27))
              for (n, f_), b_, h in zip(_CGW, [0, 1, 0, 0, 1, 0], [-1, 0, 1, 1, 0, -1])], [130] * 6, None),
    "hit": ([P(lean=2, bob=1, captive=2), P(lean=1, captive=1)], [100, 180], None),
    "slam": ([P(straps=False, bob=1, cage=(34, 14), near_elbow=(19, 16), near_fist=(23, 12), far_elbow=(25, 17), far_fist=(26, 12)),
              P(**_CG_UP), P(**_CG_UP, bob=-1),
              # he springs off the floor with the cage overhead
              P(**{**_CG_UP, "bob": -4}, near_foot=(13, 47), far_foot=(22, 47)),
              # high in the air leaning over it, legs trailing, the cage already banged down on the floor below and ahead
              P(straps=False, free=True, tilt=35, bob=-16, cage=(-16, 33), near_elbow=(-2, 15), near_fist=(-10, 17),
                far_elbow=(1, 12), far_fist=(-7, 16), near_foot=(26, 32), far_foot=(31, 34), captive=2),
              P(straps=False, free=True, arm_back=True, tilt=25, bob=-5, cage=(-16, 33), near_elbow=(1, 21), near_fist=(-10, 17),
                far_elbow=(4, 19), far_fist=(-7, 16), near_foot=(20, 45), far_foot=(27, 46), captive=2),
              # he lands deep in a crouch over it, then settles
              P(straps=False, free=True, arm_back=True, tilt=15, bob=4, cage=(-16, 33), near_elbow=(2, 26), near_fist=(-10, 17),
                far_elbow=(5, 25), far_fist=(-7, 16), captive=2),
              P(straps=False, free=True, arm_back=True, tilt=10, bob=2, cage=(-16, 33), near_elbow=(3, 25), near_fist=(-10, 17),
                far_elbow=(6, 24), far_fist=(-7, 16), captive=1),
              P(straps=False, cage=(25, -12), cage_turn=-10, near_elbow=(19, 11), near_fist=(19, 6), far_elbow=(26, 11), far_fist=(28, 6)),
              P(straps=False, cage=(34, 12), bob=1, near_elbow=(19, 16), near_fist=(23, 12)), P()],
             [160, 200, 200, 70, 220, 90, 130, 180, 200, 140, 140], (1, 2)),
    # the next slam straight after one (the hero still in reach): the cage lifted off the floor overhead again,
    # never put back on his back between them (BossAnimator.Chain; "chain slam: 5" in timings.txt)
    "slam_again": None,
    "drop": ([P(near_elbow=(17, 12), near_fist=(14, 4), captive=1), P(near_elbow=(19, 10), near_fist=(16, 1), captive=2, bob=-1),
              P(near_elbow=(19, 10), near_fist=(16, 1), captive=2), P(near_elbow=(8, 24), near_fist=(1, 30), lean=-2, captive=2),
              P(near_elbow=(8, 24), near_fist=(1, 30), lean=-2, captive=1), P()],
             [150, 180, 180, 60, 260, 160], (1, 2)),
    "death": ([P(lean=2, bob=1, captive=2), P(**_CG_DEAD), P(**_CG_DEAD, alpha=0.45)], [90, 240, 140], None),
}


def courtier_fx():
    """The Eye Courtier's fx: 0-3 a stolen eye rolling along the floor (7x7, resting on its bottom row): the white
    ball with its iris coming round as it rolls (the game plays the four frames, never turns the sprite)."""
    out = []
    for k in range(4):
        t = Canvas(7, 7)
        t.ell(0.5, 0.5, 6.5, 6.5, RUFF)
        autoshade(t)
        t.outline(OUT)
        a = -math.pi / 2 - k * math.pi / 2   # the iris turning forward (to the left) as it rolls left
        ix, iy = 3.5 + 1.6 * math.cos(a), 3.5 + 1.6 * math.sin(a)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            x, y = int(ix - 0.5) + dx, int(iy - 0.5) + dy
            if 1 <= x <= 5 and 1 <= y <= 5:
                t.img.putpixel((x, y), IRISES[2] + (255,) if len(IRISES[2]) == 3 else IRISES[2])
        t.img.putpixel((min(5, max(1, int(ix))), min(5, max(1, int(iy)))), SOCKET + (255,) if len(SOCKET) == 3 else SOCKET)
        out.append(t.img)
    return out


# Eye Courtier: the plain swing is the Platter Swipe: the platter drawn back by his shoulder (held), swept out level
# edge first at the hero's chest. The move is the Offering: every eye of the mask opens wide (held), he tips the
# platter forward and the eyes on it roll off along the floor at the hero (fx 0-3, the game rolls them; jumped);
# new eyes well up on the platter one by one.
_ECW = _steps(7, 18, 43)
_EC_BACK = dict(near_elbow=(21, 25), near_hand=(19, 19), tray=(18, 17), lean=1)
_EC_OUT = dict(near_elbow=(12, 23), near_hand=(3, 21), tray=(-1, 20), lean=-2)
_EC_DEAD = dict(bob=13, lean=-2, near_elbow=(15, 37), near_hand=(8, 40), tray=(3, 41), tray_eyes=0, stare=1)
COURTIER_ANIMS = {
    # now and then the stolen eyes blink: once all together, once only two of them, out of step
    "idle": ([P(), P(bob=1), P(bob=1, hem=1), P(hem=1), P(), P(blink=(0, 1, 2, 3, 4)), P(), P(bob=1), P(bob=1, hem=1),
              P(hem=1), P(hem=1, blink=(1, 3)), P(hem=1)],
             [300, 300, 300, 300, 200, 100, 300, 300, 300, 200, 110, 200], None),
    "walk": ([P(bob=b_, hem=h, near_foot=n, far_foot=f_) for (n, f_), b_, h in zip(_ECW, [0, 1, 0, 0, 1, 0], [1, 0, -1, -1, 0, 1])],
             [120] * 6, None),
    "hit": ([P(lean=2, bob=1, stare=1), P(lean=1)], [100, 180], None),
    "swipe": ([P(near_elbow=(20, 26), near_hand=(15, 21), tray=(13, 19)), P(**_EC_BACK), P(**_EC_BACK, bob=1),
               P(near_elbow=(16, 23), near_hand=(8, 20), tray=(5, 19), lean=-1),
               P(**_EC_OUT), P(**_EC_OUT, bob=1), P(near_elbow=(15, 26), near_hand=(6, 23), tray=(4, 21), lean=-1), P()],
              [120, 180, 180, 50, 90, 160, 120, 120], (1, 2)),
    "offer": ([P(stare=1, near_elbow=(17, 26), near_hand=(9, 20), tray=(7, 18)),
               P(stare=1, near_elbow=(17, 25), near_hand=(9, 19), tray=(7, 17), bob=-1),
               P(stare=1, near_elbow=(17, 25), near_hand=(9, 19), tray=(7, 17)),
               P(stare=1, near_elbow=(15, 27), near_hand=(7, 24), tray=(5, 23), tray_turn=30, tray_eyes=0, lean=-1),
               P(stare=1, near_elbow=(15, 27), near_hand=(7, 24), tray=(5, 23), tray_turn=30, tray_eyes=0, lean=-1),
               P(tray_eyes=0), P(tray_eyes=1), P(tray_eyes=2), P()],
              [130, 170, 170, 60, 220, 150, 120, 120, 120], (1, 2)),
    "death": ([P(lean=2, bob=1, stare=1), P(**_EC_DEAD), P(**_EC_DEAD, alpha=0.45)], [90, 240, 140], None),
}


def lidless_fx():
    """The Lidless Eye's fx: 0-2 its gaze, a ring the colour of its iris flying at the hero (9x11, centred; seen
    edge-on as it flies left, so an upright oval), throbbing a pixel wider and back. The game flies it straight at
    the hero and plays the three frames."""
    out = []
    for k, (rx, ry) in enumerate(((2.5, 4.5), (3.0, 5.0), (2.5, 4.5))):
        t = Canvas(9, 11)
        t.ell(4 - rx, 5 - ry, 4 + rx, 5 + ry, LIRIS)
        t.ell(4 - rx + 1.5, 5 - ry + 1.5, 4 + rx - 1.5, 5 + ry - 1.5, (0, 0, 0, 0))
        autoshade(t)
        t.outline(RAMPS[LIRIS][2])
        if k == 1:
            t.img.putpixel((2, 2), RAMPS[LIRIS][0] + (255,) if len(RAMPS[LIRIS][0]) == 3 else RAMPS[LIRIS][0])
        out.append(t.img)
    return out


# Lidless Eye: a flyer with no plain volley. Its plain swing is the Ram: it draws back, the pupil shrunk to a
# pinprick (held), and slams into the hero, the ball squashed by the hit. Its move is the Stare: the pupil opens wide
# (held, the iris trembling), and its gaze flies at the hero as a ring (fx 0-2) that slows him.
LIDLESS_ANIMS = {
    "idle": ([P(flap=a, nerve=n_, dy=d) for a, n_, d in zip((30, 0, -30, 0), (0, 1, 0, -1), (0, 0, 1, 0))], [90] * 4, None),
    "walk": ([P(flap=a, nerve=n_, dy=d, look=(-3, 0)) for a, n_, d in zip((35, 5, -35, 5), (1, 2, 1, 0), (0, 0, 1, 0))], [70] * 4, None),
    "hit": ([P(dx=2, squash=1, pupil=0, look=(-1, -1), flap=40, nerve=2), P(dx=1, flap=0, nerve=1)], [90, 160], None),
    "ram": ([P(dx=2, flap=35, pupil=0, nerve=-1), P(dx=3, flap=-25, pupil=0, nerve=-1, dy=-1),
             P(dx=3, flap=30, pupil=0, nerve=0, dy=-1),
             P(dx=-4, flap=-35, pupil=2, look=(-3, 0), nerve=3), P(dx=-5, squash=2, flap=-30, pupil=2, look=(-3, 0), nerve=3),
             P(dx=-2, flap=20, nerve=1), P(flap=0)],
            [100, 160, 160, 50, 160, 110, 110], (1, 2)),
    "stare": ([P(pupil=2, flap=30, nerve=1), P(pupil=2, flap=-20, look=(-2, -1), nerve=0), P(pupil=2, flap=25, look=(-2, 1), nerve=1),
               P(pupil=0, dx=2, flap=40, nerve=2), P(pupil=0, dx=1, flap=0, nerve=1), P(flap=-20)],
              [110, 160, 160, 70, 180, 120], (1, 2)),
    "death": ([P(dx=2, squash=1, pupil=0, flap=40, nerve=2), P(dy=0, flap=-50, pupil=0, look=(-1, 2), nerve=3, squash=1),
               P(dy=0, flap=-50, pupil=0, look=(-1, 2), nerve=3, squash=1, alpha=0.45)], [80, 220, 120], None),
}


# Spine Crawler: the plain swing is the Tail Lash (reach 1.7): the coiled tail drawn back tighter (held), then the
# body lunges and the tail unrolls over the skull and cracks down far ahead of it. The move is the Roll: it curls
# into a wheel, rocking (held), and rolls along the floor through the hero (Kind.Charge, jumped over), then uncurls.
_SPB = SPINE_IDLE["body"]
_SPT = SPINE_IDLE["tail"]


def _sb(dx=0, dy=(0, 0, 0, 0, 0)):
    return [(x + dx, y + d) for (x, y), d in zip(_SPB, dy)]


def _st(*offs):
    return [(x + a, y + b) for (x, y), (a, b) in zip(_SPT, offs)]


_SP_REST = dict()
_SP_COIL = dict(body=_sb(1), tail=[(41, 14), (43, 8), (41, 2), (36, 0), (32, 2), (32, 6)], jaw=1)
_SP_STRIKE = dict(body=_sb(-7), tail=[(27, 11), (20, 5), (9, 4), (-1, 7), (-8, 12)], jaw=2)
_SP_RING = dict(ring=(22, 17.5, 0), tuck=1)
_SP_DEAD = dict(body=_sb(0, (2, 1, 1, 1, 1)), tail=[(38, 22.5), (43, 23.5), (48, 23.5), (53, 23), (56, 22), (58, 22)],
                jaw=2, tuck=0.6)
SPINE_ANIMS = {
    "idle": ([P(), P(tail=_st((0, 0), (1, 0), (1, 0), (1, 1), (1, 1), (1, 1))), P(jaw=1, tail=_st((0, 0), (1, 0), (1, 0), (1, 1), (1, 1), (1, 1))),
              P(jaw=1)], [260] * 4, None),
    "walk": ([P(legs=i, body=_sb(0, [(0, 0.5, 0, 0.5, 0), (0.5, 0, 0.5, 0, 0.5)][i % 2]),
                tail=_st(*[(0, 0)] * 3, *[((i % 2), 0)] * 3)) for i in range(6)], [90] * 6, None),
    "hit": ([P(body=_sb(2), tail=_st(*[(2, 1)] * 6), jaw=2), P(body=_sb(1), tail=_st(*[(1, 0)] * 6))], [100, 180], None),
    "lash": ([P(**_SP_COIL), P(**{**_SP_COIL, "tail": [(41, 14), (43, 8), (41, 2), (36, 0), (32, 1), (31, 5)]}),
              P(**_SP_COIL),
              P(body=_sb(-4), tail=[(35, 11), (33, 3), (24, 0), (14, 1), (7, 5)], jaw=2),
              P(**_SP_STRIKE), P(**{**_SP_STRIKE, "tail": [(27, 11), (20, 5), (9, 4), (-1, 8), (-7, 13)]}),
              P(body=_sb(-3), tail=[(32, 11), (30, 4), (24, 1), (19, 4), (20, 8)], jaw=1), P()],
             [120, 200, 200, 50, 70, 200, 140, 140], (1, 2)),
    "roll": ([P(**_SP_RING), P(ring=(22, 17.5, 12), tuck=1), P(ring=(22, 17.5, -12), tuck=1)]
             + [P(ring=(22, 17.5, -45 * (k + 1)), tuck=1) for k in range(6)]
             + [P(jaw=2, body=_sb(0, (-1, 0, 0, 0, 0))), P()],
             [120, 150, 150] + [60] * 6 + [150, 120], (1, 2)),
    "death": ([P(body=_sb(2), tail=_st(*[(2, 1)] * 6), jaw=2), P(**_SP_DEAD), P(**_SP_DEAD, alpha=0.45)], [90, 240, 140], None),
}


def tear_bearer_fx():
    """The Tear Bearer's fx: 0 a flying drop of acid (5x6), 4 a small one (3x4); 1-3 the puddle on the floor (36x6,
    lying on its bottom rows): a flat pool with a ragged edge, glints sliding on it, bubbles swelling and bursting."""
    t = Canvas(5, 6)
    t.ell(0.5, 1.5, 3.5, 4.5, ACID)
    t.px(2, 1, ACID)
    t.outline(RAMPS[ACID][2])
    t.px(1, 2, RAMPS[ACID][0])
    out = [t.img]
    for ph in range(3):
        c = Canvas(36, 6)
        sh = RAMPS[ACID][2]
        for y, spans in ((3, ((8, 13), (17, 27))), (4, ((1, 32), (34, 34))), (5, ((4, 29),))):   # three rows: flat
            for x0, x1 in spans:
                c.line([(x0, y), (x1, y)], ACID)
                c.px(x0, y, sh); c.px(x1, y, sh)
        c.line([(5, 5), (28, 5)], sh)
        for k, x in enumerate((6, 15, 24)):
            st = (ph + k) % 3
            if st == 1:     # a bubble standing on the pool
                c.line([(x, 2), (x + 1, 2)], RAMPS[ACID][0]); c.line([(x, 3), (x + 1, 3)], ACID)
            elif st == 2:   # burst: two specks
                c.px(x - 1, 2, ACID); c.px(x + 3, 1, ACID)
        c.line([(9 + ph, 4), (13 + ph, 4)], RAMPS[ACID][0])
        c.line([(22 - ph, 4), (25 - ph, 4)], RAMPS[ACID][0])
        out.append(c.img)
    d = Canvas(3, 4)
    d.rect(0, 1, 2, 2, ACID); d.px(1, 0, ACID); d.px(1, 3, RAMPS[ACID][2]); d.px(0, 1, RAMPS[ACID][0])
    out.append(d.img)
    return out


# Tear Bearer: the plain swing is the Basin Bash: the basin drawn back to his belly (held), shoved out rim first. The
# move is the Splash: he sinks and swings the basin back, its front up (held), then flings the tears out; the drops
# and the puddle are the game's (MobPuddle). He weeps the basin full again.
_TBW = _steps(11, 18, 29)
_TB_BACK = dict(lean=2, bowl=(9, 18), near_elbow=(20, 20), near_hand=(15, 20), head=1)
_TB_OUT = dict(lean=-2, bowl=(0, 16), near_elbow=(13, 20), near_hand=(6, 18))
_TB_LOW = dict(lean=2, bob=2, bowl=(9, 18), bowl_turn=-18, near_elbow=(20, 19), near_hand=(15, 18))
_TB_FLING = dict(lean=-2, bob=-1, bowl=(-3, 17), bowl_turn=55, level=0, near_elbow=(13, 20), near_hand=(3, 18), head=-1)
_TB_DEAD = dict(bob=9, lean=-1, level=0, bowl=(-2, 15), bowl_turn=75, near_elbow=(15, 17), near_hand=(7, 18), head=1)
TEAR_ANIMS = {
    "idle": ([P(), P(slosh=1), P(bob=1), P(bob=1, slosh=-1)], [300] * 4, None),
    "walk": ([P(bob=b_, slosh=s_, near_foot=n, far_foot=f_) for (n, f_), b_, s_ in zip(_TBW, [0, 1, 0, 0, 1, 0], [1, 0, -1, -1, 0, 1])],
             [110] * 6, None),
    "hit": ([P(lean=2, bob=1, slosh=1, head=-1), P(lean=1, slosh=-1)], [100, 180], None),
    "bash": ([P(lean=1, bowl=(8, 18), near_elbow=(19, 20), near_hand=(14, 20)), P(**_TB_BACK), P(**_TB_BACK, slosh=1),
              P(lean=-1, bowl=(3, 17), near_elbow=(16, 20), near_hand=(9, 19)), P(**_TB_OUT, slosh=-1), P(**_TB_OUT, slosh=1),
              P(lean=-1, bowl=(4, 17), near_elbow=(16, 20), near_hand=(10, 19)), P()],
             [110, 180, 180, 50, 90, 160, 120, 120], (1, 2)),
    "splash": ([P(lean=1, bob=1, bowl=(8, 18), bowl_turn=-8, near_elbow=(19, 20), near_hand=(14, 19)), P(**_TB_LOW), P(**_TB_LOW, slosh=1),
                P(lean=-1, bowl=(3, 15), bowl_turn=20, near_elbow=(16, 19), near_hand=(9, 17)), P(**_TB_FLING),
                P(**{**_TB_FLING, "bob": 0}), P(level=0, head=1), P(level=0, head=2), P(level=1, head=1), P()],
               [120, 180, 180, 50, 90, 200, 140, 220, 160, 120], (1, 2)),
    "death": ([P(lean=2, bob=1, slosh=1, head=-1), P(**_TB_DEAD), P(**_TB_DEAD, alpha=0.45)], [90, 240, 140], None),
}


def hoarder_fx():
    """The Eye Hoarder's fx: 0-1 its gaze, a beam (32x8; the game stretches it along x and turns it from the great eye
    to the floor, both ends on the middle row); 2-3 the spot it burns where it meets the floor (18x9, on its bottom
    row); 4-7 the dust of the palm slam (as the Living Cage's)."""
    out = []
    for k in range(2):
        im = Image.new("RGBA", (32, 8))
        d = ImageDraw.Draw(im)
        half = 3 if k == 0 else 2
        d.rectangle([0, 4 - half, 31, 3 + half], fill=RAMPS[LIRIS][1])
        d.rectangle([0, 3 - (1 - k), 31, 4 + (1 - k)], fill=RAMPS[LIRIS][0])
        d.rectangle([0, 3, 31, 4], fill=hexc("#ffe8dc"))
        out.append(im)
    for k in range(2):
        c = Canvas(18, 9)
        w = 8 - k
        c.poly([(9 - w, 8), (9 - w + 3, 6), (9, 5 + k), (9 + w - 3, 6), (9 + w, 8)], RAMPS[LIRIS][1])
        c.poly([(9 - w + 3, 8), (9, 6), (9 + w - 3, 8)], RAMPS[LIRIS][0])
        c.line([(7, 8), (11, 8)], hexc("#ffe8dc"))
        for x, y in (((3, 3), (14, 2), (11, 0)) if k == 0 else ((2, 1), (13, 4), (16, 1))):   # chips of stone off the floor
            c.px(x, y, RAMPS[LIRIS][0])
        out.append(c.img)
    return out + cage_fx()[1:5]


# Eye Hoarder (heavy): the plain swing is the Palm Slam (reach 2): the huge palm heaved up behind him (held), then
# the whole mass drops into a squat and it slaps down flat on whoever is before his belly. The move is the Gaze: every eye on his hide
# opens, the great one in the belly last (held), and its beam sweeps along the floor away from him (the game's, MobBeam).
_HDWK = _steps(24, 39, 51)
_HD_UP = dict(lean=3, shoulder=(41, 19), near_elbow=(50, 11), near_palm=(45, 0), palm=1, maw=1)
_HD_DOWN = dict(lean=-4, flat=0.16, shoulder=(31, 21), near_elbow=(20, 25), near_palm=(12, 35), palm=2, maw=1)
_HD_GAZE = dict(eyes=1, great=2, maw=1)
_HD_DEAD = dict(flat=0.42, eyes=-1, maw=2, shoulder=(36, 22), near_elbow=(31, 37), near_palm=(22, 48), palm=2)
HOARDER_ANIMS = {
    "idle": ([P(), P(swell=1), P(swell=1, near_palm=(35, 33)), P()], [340, 340, 340, 340], None),
    "walk": ([P(bob=b_, lean=l_, near_foot=n, far_foot=f_) for (n, f_), b_, l_ in zip(_HDWK, [0, 1, 0, 0, 1, 0], [0, 0, -1, 0, 0, 1])],
             [140] * 6, None),
    "hit": ([P(lean=2, maw=1, eyes=1), P(lean=1, eyes=1)], [100, 180], None),
    "slam": ([P(lean=1, near_elbow=(51, 15), near_palm=(50, 4), palm=1), P(**_HD_UP), P(**_HD_UP, swell=1),
              P(shoulder=(35, 17), near_elbow=(34, 5), near_palm=(25, -5), palm=1, maw=1),
              P(**_HD_DOWN), P(**{**_HD_DOWN, "flat": 0.12}),
              P(lean=-2, shoulder=(37, 21), near_elbow=(38, 32), near_palm=(27, 35), palm=0), P()],
             [160, 220, 220, 60, 120, 260, 180, 150], (1, 2)),
    "gaze": ([P(eyes=1, great=1), P(**_HD_GAZE), P(**_HD_GAZE, swell=1)] + [P(**_HD_GAZE, lean=1), P(**_HD_GAZE, lean=1, swell=1)] * 5
             + [P(eyes=1, great=1), P()], [180, 160, 160] + [100] * 10 + [160, 140], (1, 2)),
    "death": ([P(lean=2, maw=1, eyes=1), P(**_HD_DEAD), P(**_HD_DEAD, alpha=0.45)], [100, 260, 140], None),
}


# ---------------------------------------------------------------- export

ANIM_DIR = os.path.join(MOBS, "Anim")
BG = hexc("#3a3550")
GROUND = hexc("#221e30")
OX = 48   # room on the left of a frame for the spear lying on the floor and the thrust


# Cinder Wolf. Paws at rest: near front 13, far front 19, near hind 28, far hind 34.
def _trot(i):
    """A trot to the left: the paws go in diagonal pairs, near front with far hind."""
    a, b_ = _steps(0, 0, 0)[i]
    return dict(near_front=(11 + a[0], 25 + a[1]), far_hind=(32 + a[0], 25 + a[1]),
                far_front=(17 + b_[0], 25 + b_[1]), near_hind=(26 + b_[0], 25 + b_[1]))


_WF_CROUCH = dict(dx=3, bob=2, pitch=5, head=(0, 2), ears=1)
_WF_DASHUP = dict(dx=4, bob=3, pitch=7, head=(0, 1), ears=1, jaw=1, tail=1, blaze=1.5)
_WF_REACH = dict(dx=-1, bob=1, pitch=-2, ears=1, jaw=1, tail=1, blaze=1.4, head=(-1, 1),       # full stretch
                 near_front=(3, 22), far_front=(7, 21), near_hind=(36, 23), far_hind=(40, 22))
_WF_GATHER = dict(dx=-1, bob=0, pitch=3, ears=1, jaw=1, tail=1, blaze=1.4, head=(-1, 1),      # the paws under the belly
                  near_front=(18, 24), far_front=(21, 23), near_hind=(20, 24), far_hind=(24, 23))
_WF_DEAD = dict(dx=1, bob=10, pitch=0, head=(-1, 4), ears=1, glow=0, blaze=0,
                near_front=(6, 25), far_front=(10, 25), near_hind=(26, 25), far_hind=(37, 25))
WOLF_ANIMS = {
    "idle": ([P(), P(fire=1, head=(0, 1)), P(fire=2, bob=1, head=(0, 1)), P(fire=3, bob=1)], [200] * 4, None),
    "walk": ([P(fire=i % 4, bob=[0, -1, 0, 0, -1, 0][i], **_trot(i)) for i in range(6)], [80] * 6, None),
    "hit": ([P(dx=2, pitch=-5, head=(1, -2), ears=1, jaw=2, fire=1), P(dx=1, ears=1, fire=2)], [90, 160], None),
    # Bite: it sinks back on its haunches (held: the telegraph), shoots its head out with the jaw open, snaps it shut
    "bite": ([P(dx=2, bob=1, head=(0, 1), ears=1), P(**_WF_CROUCH, jaw=1, fire=1), P(**_WF_CROUCH, jaw=2, fire=3),
              P(dx=-4, pitch=2, head=(-2, 0), ears=1, jaw=3, fire=2, near_front=(8, 23), far_front=(13, 25)),
              P(dx=-5, pitch=4, head=(-2, 1), ears=1, jaw=0, fire=3, near_front=(7, 25), far_front=(13, 25)),
              P(dx=-5, pitch=4, head=(-1, 0), ears=1, jaw=0, fire=0, near_front=(7, 25), far_front=(13, 25)),
              P(dx=-2, fire=1, near_front=(10, 25))],
             [100, 150, 150, 50, 160, 90, 120], (1, 2)),
    # Dash: chest to the floor and the tail flaring (held), two bounds flat out through the hero, a skid
    "dash": ([P(**{**_WF_CROUCH, "bob": 1}), P(**_WF_DASHUP, fire=0), P(**_WF_DASHUP, fire=2),
              P(**_WF_REACH, fire=1), P(**_WF_GATHER, fire=2), P(**_WF_REACH, fire=3), P(**_WF_GATHER, fire=0), P(**_WF_REACH, fire=1),
              P(dx=2, bob=2, pitch=-3, ears=1, fire=2, near_front=(8, 25), far_front=(12, 25), near_hind=(26, 25), far_hind=(31, 25)),
              P(bob=1, fire=3)],
             [110, 110, 110, 84, 84, 84, 84, 84, 160, 120], (1, 2)),
    "death": ([P(dx=2, pitch=-6, head=(1, -2), ears=1, jaw=2, blaze=0.6), P(**_WF_DEAD), P(**_WF_DEAD, alpha=0.45)], [90, 240, 140], None),
}


def wolf_fx():
    """Cinder Wolf's fire: 0-2 one patch of low flames on the floor (18x11, standing on its bottom row). The dash lays a
    row of them, each on its own phase."""
    out = []
    for ph in range(3):
        c = Canvas(18, 11)
        for x in range(1, 17):
            edge = min(1.0, min(x, 17 - x) / 4)
            h = edge * (4.2 + 2.6 * math.sin(x * 1.15 + ph * 2.1) + 1.8 * math.sin(x * 2.3 - ph * 2.1))
            for q in range(max(1, int(round(h)))):
                v = q / max(h, 1)
                c.px(x, 10 - q, RAMPS[HOT][0] if v < 0.25 and edge == 1 else HOT if v < 0.62 else RAMPS[HOT][2])
        for x, y in (((4, 2), (12, 1)), ((7, 1), (14, 3)), ((3, 3), (10, 0)))[ph]:   # sparks off the tips
            c.px(x, y, HOT)
        out.append(c.img)
    return out


# Ash Wraith. It hangs in the air: the trail lags behind every move of the body.
_AW_BACK = dict(dx=3, head=(1, -1), near_elbow=(15, 21), near_hand=(11, 15), far_elbow=(11, 17), far_hand=(6, 11), eyes=2, maw=2)   # arms drawn in and up
_AW_STREAM = dict(head=(-2, 4), near_elbow=(7, 22), near_hand=(-2, 20), far_elbow=(4, 18), far_hand=(-4, 16), eyes=2, maw=2)         # flung forward
_AW_GONE = dict(eyes=0, maw=0, burn=None, head=(1, 4), bob=3, near_elbow=(11, 24), near_hand=(7, 28), far_elbow=(8, 23), far_hand=(5, 26))
ASHW_ANIMS = {
    "idle": ([P(burn=i, bob=[0, -1, -1, 0][i], tail=[(0, 0, 0), (0, 1, 1), (1, 1, 2), (0, 1, 1)][i], maw=[1, 1, 2, 1][i]) for i in range(4)],
             [240] * 4, None),
    "walk": ([P(burn=i, dx=-1, head=(-1, 1), bob=[0, -1, -1, 0][i], tail=[(1, 2, 3), (1, 3, 4), (2, 3, 5), (1, 3, 4)][i]) for i in range(4)],
             [130] * 4, None),
    "hit": ([P(dx=3, head=(2, -1), maw=2, burn=1, tail=(-1, -2, -3)), P(dx=1, burn=2, tail=(0, -1, -1))], [90, 160], None),
    # Ashen Touch: it draws its arms in to the chest (held, the eyes flaring), then both hands shoot out at the hero
    "touch": ([P(dx=1, near_elbow=(12, 22), near_hand=(7, 18), burn=1), P(**_AW_BACK), P(**_AW_BACK, burn=1, bob=-1),
               P(dx=-4, **_AW_STREAM, burn=2, tail=(1, 3, 5)), P(dx=-5, **_AW_STREAM, burn=3, tail=(1, 2, 3)),
               P(dx=-2, burn=0, tail=(0, 1, 1))],
              [110, 150, 150, 60, 190, 130], (1, 2)),
    # Cinder Pass: it rears back, its hem blazing up (held), then streams flat through the hero
    "pass": ([P(dx=1, bob=-1, burn=1), P(**_AW_BACK, bob=-2, burn=0, flare=4, tail=(1, 2, 2)), P(**_AW_BACK, bob=-3, burn=1, flare=5, tail=(1, 1, 3)),
              P(**_AW_STREAM, burn=2, flare=3, lean=1), P(**_AW_STREAM, burn=3, flare=4, lean=1), P(**_AW_STREAM, burn=0, flare=3, lean=1),
              P(dx=-1, burn=1, tail=(1, 2, 4)), P(burn=2)],
             [110, 130, 130, 140, 140, 140, 140, 120], (1, 2)),
    "death": ([P(dx=2, head=(2, -1), maw=2, eyes=2, burn=1), P(**_AW_GONE), P(**_AW_GONE, alpha=0.4)], [90, 220, 140], None),
}


def ashw_fx():
    """Ash Wraith's fx: 0-2 a falling spark (4x5, centred): an ember on a short tail of light, flickering; 3 burnt out."""
    H0, H2 = RAMPS[HOT][0], RAMPS[HOT][2]
    out = []
    for pts in (((1, 3, H0), (2, 3, HOT), (1, 2, HOT), (2, 2, HOT), (2, 1, H2)), ((1, 3, HOT), (2, 3, H0), (2, 2, HOT), (1, 1, H2), (1, 2, HOT)),
                ((1, 3, H0), (2, 3, H0), (1, 2, HOT), (2, 0, H2)), ((1, 3, H2), (2, 3, RAMPS[ASHFUR][2]))):
        c = Canvas(4, 5)
        for x, y, col in pts:
            c.px(x, y, col)
        out.append(c.img)
    return out


# Scorched Deserter. Feet at rest: near 12, far 20; he limps on the far leg.
_DW = _steps(10, 18, 40)
_DS_UP = dict(lean=1, near_elbow=(24, 17), near_hand=(22, 10), far_hand=(5, 20), near_foot=(11, 40), far_foot=(22, 40))
_DS_THROWUP = dict(lean=2, head=(1, 0), far_elbow=(20, 11), far_hand=(23, 3), near_hand=(10, 24), near_elbow=(19, 24), blade=-160,
                   near_foot=(11, 40), far_foot=(23, 40), flask=3)
_DS_DEAD = dict(bob=11, lean=2, head=(-2, 3), eye=0, embers=None, blade=176, near_elbow=(16, 25), near_hand=(8, 27.5),
                far_elbow=(12, 24), far_hand=(8, 27), near_foot=(6, 40), far_foot=(10, 40), flask=0)
DESERT_ANIMS = {
    "idle": ([P(), P(embers=1), P(embers=2, bob=1, hem=1), P(embers=3, bob=1)], [260] * 4, None),
    "walk": ([P(near_foot=n, far_foot=f, bob=[0, -1, 0, 1, 0, 0][i], hem=[0, 1, 1, 0, -1, -1][i], embers=i) for i, (n, f) in enumerate(_DW)],
             [110] * 6, None),
    "hit": ([P(lean=3, head=(1, -1), hem=-1, embers=1, near_hand=(13, 24)), P(lean=1, embers=2)], [90, 160], None),
    # Broken Blade: the stump of a sword drawn back over his shoulder (held), hacked down, then a backhand up
    "cut": ([P(lean=1, near_hand=(21, 18), near_elbow=(23, 22), blade=-60, embers=1), P(**_DS_UP, blade=-45, embers=2), P(**_DS_UP, blade=-35, embers=3),
             P(lean=-3, near_hand=(5, 20), near_elbow=(15, 20), blade=-170, near_foot=(7, 40), far_foot=(21, 40), hem=2, embers=0),
             P(lean=-3, bob=1, near_hand=(7, 27), near_elbow=(17, 25), blade=140, near_foot=(7, 40), far_foot=(21, 40), hem=1, embers=1),
             P(lean=-4, near_hand=(3, 17), near_elbow=(13, 21), blade=-135, near_foot=(7, 40), far_foot=(21, 40), hem=-1, embers=2),
             P(lean=-3, near_hand=(5, 13), near_elbow=(14, 19), blade=-105, near_foot=(7, 40), far_foot=(21, 40), embers=3),
             P(lean=-1, embers=0)],
            [110, 150, 150, 60, 130, 60, 170, 130], (1, 2)),
    # Burning Flask: he snatches the flask, its rag catching on his own hem, draws it back over his hat (held), throws
    "throw": ([P(flask=2, far_elbow=(13, 24), far_hand=(8, 30), bob=1, embers=1), P(**_DS_THROWUP, embers=2), P(**_DS_THROWUP, embers=3),
               P(lean=-3, head=(-1, 1), flask=0, far_elbow=(6, 18), far_hand=(-3, 15), near_hand=(14, 27), blade=165, near_foot=(7, 40), far_foot=(21, 40), hem=2, embers=0),
               P(lean=-3, flask=0, far_elbow=(6, 21), far_hand=(-1, 20), near_hand=(14, 27), blade=165, near_foot=(7, 40), far_foot=(21, 40), hem=1, embers=1),
               P(lean=-1, embers=2)],
              [140, 130, 130, 120, 160, 130], (1, 2)),
    "death": ([P(lean=3, head=(2, -1), hem=-1, near_hand=(14, 24), embers=1), P(**_DS_DEAD), P(**_DS_DEAD, alpha=0.45)], [90, 240, 140], None),
}


def desert_fx():
    """Scorched Deserter's fx: 0-2 the burning oil's flames on the floor (as the Cinder Wolf's), 3 the flask in flight
    (8x8, centred; the game spins it): clay, a burning rag in its neck."""
    c = Canvas(8, 8)
    c.ell(1, 3, 5, 7, CLAYPOT)
    c.outline(OUT)
    c.px(2, 4, RAMPS[CLAYPOT][0]); c.px(4, 6, RAMPS[CLAYPOT][2])
    for x, y, col in ((4, 2, RAMPS[BANDAGE][0]), (5, 2, RAMPS[HOT][0]), (5, 1, HOT), (6, 1, HOT), (6, 0, RAMPS[HOT][2]), (7, 1, RAMPS[HOT][2])):
        c.px(x, y, col)
    return wolf_fx() + [c.img]


# Smouldering Sporeling. It waddles, the cap rocking; feet at rest: near 14, far 21.
def _sp_walk(i):
    (nx, ny), (fx, fy) = _steps(12, 19, 33)[i]
    return dict(near_foot=(nx, ny), far_foot=(fx, fy), tilt=[4, 2, -3, -4, -2, 3][i], bob=[0, -1, 0, 0, -1, 0][i],
                near_hand=(23 + [0, 1, 1, 0, -1, -1][i], 27), far_hand=(8 + [0, -1, -1, 0, 1, 1][i], 25), phase=i)


_SP_BUTT = dict(dx=-4, cap=(-4, 4), tilt=34, eyes=0, near_hand=(26, 24), far_hand=(14, 27), near_foot=(10, 33), far_foot=(22, 33))
_SP_SAT = dict(bob=10, near_foot=(11, 33), far_foot=(24, 33), eyes=0, near_hand=(25, 21), far_hand=(8, 21))   # sunk down under its cap
SPORE_ANIMS = {
    "idle": ([P(), P(phase=1, cap=(0, 1)), P(phase=2, cap=(0, 1), bob=1), P(phase=1, bob=1)], [260] * 4, None),
    "walk": ([P(**_sp_walk(i)) for i in range(6)], [100] * 6, None),
    "hit": ([P(dx=2, tilt=-10, cap=(1, -1), eyes=2, mouth=2, phase=1), P(dx=1, tilt=-4, phase=2)], [90, 160], None),
    # Cap Butt: it leans back, the cap tipped up off its scowl (held), and throws itself head first
    "butt": ([P(dx=1, tilt=-8, phase=1), P(dx=3, tilt=-18, cap=(2, -1), eyes=2, phase=2, near_hand=(26, 24), far_hand=(11, 22)),
              P(dx=3, tilt=-20, cap=(2, -2), eyes=2, phase=3, near_hand=(26, 24), far_hand=(11, 22)),
              P(**_SP_BUTT, phase=0), P(**{**_SP_BUTT, "cap": (-3, 5)}, phase=1), P(dx=-2, tilt=12, phase=2)],
             [110, 150, 150, 60, 180, 130], (1, 2)),
    # Ash Breath: it draws air in, the cap swelling and the gills catching (held), then lets it all out: the cloud is fx
    "puff": ([P(swell=1, mouth=1, phase=1), P(swell=2, cap=(0, -1), eyes=0, glow=2, phase=2), P(swell=3, cap=(0, -1), eyes=0, glow=2, phase=3),
              P(swell=-1, cap=(-2, 3), tilt=14, eyes=2, mouth=2, phase=0), P(swell=-1, cap=(-1, 2), tilt=9, eyes=2, mouth=2, phase=1), P(phase=2)],
             [120, 130, 130, 90, 200, 130], (1, 2)),
    # dead: it sinks under its cap, the cap swells for a second, blazing, and bursts (the burst is the game's, fx 3-6)
    "death": ([P(dx=2, tilt=-10, eyes=2, mouth=2), P(**_SP_SAT, phase=1)]
              + [P(**_SP_SAT, swell=k, glow=2, phase=k, cap=(0, -(k // 2))) for k in (1, 3, 2, 4, 3, 5)], [90, 150] + [130] * 4 + [110, 110], None),
}


def _puffs(W, H, lumps, ramp_, specks=(), seed=1):
    """Smoke: round lumps (x, y, r) run together into one billow with a ragged edge, a thin lit crescent on the upper left
    of each, the underside of the whole in shadow; no outline."""
    rng = random.Random(seed)
    hi, mid, lo = (tuple(c[:3]) + (255,) for c in RAMPS[ramp_])
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for x, y, r in lumps:
        bits = [(x, y, r)] + [(x + math.cos(t) * r * 0.75, y + math.sin(t) * r * 0.6, r * rng.uniform(0.35, 0.55))
                              for t in (rng.uniform(0, 6.28) for _ in range(3))]
        for bx, by, br in bits:
            d.ellipse((bx - br, by - br, bx + br, by + br), fill=mid)
        d.arc((x - r, y - r, x + r, y + r), 190, 285, fill=hi)
        if r > 4:
            d.arc((x - r + 1, y - r + 1, x + r, y + r), 205, 265, fill=hi)
            d.arc((x - r * 0.5, y - r * 0.3, x + r * 0.9, y + r * 0.8), 20, 110, fill=lo)
    px = img.load()
    for x in range(W):   # the shadow underneath: the last rows of each column
        ys = [y for y in range(H) if px[x, y][3]]
        for y in ys[-(2 + (x * 7) % 3):] if len(ys) > 4 else ():
            px[x, y] = lo
    for x, y, c in specks:
        if 0 <= x < W and 0 <= y < H:
            px[int(x), int(y)] = tuple(c[:3]) + (255,)
    return img


def spore_fx():
    """The Sporeling's fx: 0-2 the cloud of hot ash (40x24, on the floor, rolling); 3-6 the burst of the dead one's cap
    (60x40, standing on the floor): a flash, a ball of fire in ash, the ash flung wide, its last shreds."""
    H0, H2 = RAMPS[HOT][0], RAMPS[HOT][2]
    out = []
    base = [(9, 17, 5), (31, 17, 5), (15, 11, 5), (26, 10, 6), (20, 17, 6), (6, 20, 3), (35, 20, 3), (13, 19, 4), (28, 19, 4)]
    for k in range(3):
        rng = random.Random(70 + k)
        lumps = [(x + [0, 1, 0][(k + i) % 3], y + [0, 0, -1][(k + i) % 3], r + [0, 1, 0][(k + i) % 3] * 0.5) for i, (x, y, r) in enumerate(base)]
        specks = [(rng.randint(5, 35), rng.randint(5, 22), [HOT, H2, H0][rng.randrange(3)]) for _ in range(12)]
        out.append(_puffs(40, 24, lumps, ASHFUR, specks, seed=5 + k))
    # the flash
    c = Canvas(60, 40)
    for r, col in ((13, H2), (10, HOT), (6, H0)):
        c.ell(30 - r * 1.2, 30 - r, 30 + r * 1.2, 30 + r * 0.9, col)
    for a in range(0, 181, 30):
        x, y = math.cos(math.radians(a)), -math.sin(math.radians(a))
        c.line([(30 + x * 15, 30 + y * 13), (30 + x * 20, 30 + y * 18)], HOT)
    out.append(c.img)
    ring = [(math.cos(math.radians(a)), -math.sin(math.radians(a))) for a in (0, 180, 25, 155, 55, 125, 90)]
    ball = _puffs(60, 40, [(30 + x * 15, 32 + y * 15, 7) for x, y in ring], ASHFUR)
    f = Canvas(60, 40)
    for r, col in ((11, H2), (8, HOT), (4, H0)):
        f.ell(30 - r * 1.2, 31 - r, 30 + r * 1.2, 31 + r * 0.8, col)
    ball.alpha_composite(f.img)
    out.append(ball)
    rng = random.Random(77)
    far = _puffs(60, 40, [(30 + x * (21 + i % 3), 33 + y * (19 + i % 3), (6, 4.5, 5, 3.5, 6, 4, 5)[i]) for i, (x, y) in enumerate(ring)]
                 + [(30 + x * 13, 33 + y * 12, 2.5) for x, y in ring[2:6]], ASHFUR,
                 [(30 + rng.gauss(0, 13), 25 + rng.gauss(0, 7), [HOT, H2][i % 2]) for i in range(16)])
    out.append(far)
    out.append(_puffs(60, 40, [(30 + x * (23 + i % 3), 32 + y * (22 + i % 4), (2, 3, 1.5, 2.5, 3, 1.5, 2)[i]) for i, (x, y) in enumerate(ring)], ASHFUR,
                      [(30 + rng.gauss(0, 16), 22 + rng.gauss(0, 8), H2) for _ in range(8)]))
    return out


# Ember Treant: every arm pose keeps its bones (near 13.5 + 12.5, far 13.5 + 11.5 px); only the trunk bends.
_ET_BACK = dict(dx=2, lean=3, near_elbow=(51, 34), near_hand=(60, 26), near_spread=2, far_elbow=(6, 33), far_hand=(1, 43), maw=1, glow=2)
_ET_SWEPT = dict(dx=-7, lean=-4, near_elbow=(34, 39.5), near_hand=(22, 46), near_spread=3, far_elbow=(8, 35), far_hand=(8, 46),
                 maw=1, glow=2, roots=(-7, -2, 1))
_ET_PLANT = dict(bob=4, lean=-4, near_elbow=(49, 37), near_hand=(47, 49), near_spread=2, far_elbow=(8, 35), far_hand=(6, 47), far_spread=2, glow=2)
_ET_DEAD = dict(bob=14, lean=-4, near_elbow=(50, 35), near_hand=(42, 44), far_elbow=(7, 33), far_hand=(-1, 42), near_spread=2, glow=0,
                roots=(-4, 0, 4))


def _et_walk(i):
    """Three roots for legs: the front and the back one step together, the middle one between them."""
    a, b_ = _steps(-2, -2, 0)[i]
    return dict(roots=(a[0], b_[0], a[0]), lift=(-a[1] * 2, -b_[1] * 2, -a[1] * 2), bob=[0, -1, 0, 0, -1, 0][i], phase=i,
                near_hand=(41 + [0, 1, 2, 1, 0, -1][i], 47), far_hand=(4 + [0, -1, -2, -1, 0, 1][i], 45))


TREANT_ANIMS = {
    "idle": ([P(), P(phase=1), P(phase=2, bob=1, far_hand=(5, 45)), P(phase=3, bob=1, far_hand=(5, 45))], [280] * 4, None),
    "walk": ([P(**_et_walk(i)) for i in range(6)], [130] * 6, None),
    "hit": ([P(dx=1, lean=3, maw=1, phase=1, far_hand=(6, 45)), P(lean=1, phase=2)], [90, 180], None),
    # Branch Sweep: the great arm drawn out behind him, the fire roaring up in the hollow (held), then one low swing
    # across the floor in front of him, his weight going after it
    "sweep": ([P(lean=1, near_elbow=(51, 36), near_hand=(50, 48), phase=1), P(**_ET_BACK, phase=2), P(**_ET_BACK, phase=3),
               P(dx=-2, lean=-1, near_elbow=(44, 40), near_hand=(36, 49), near_spread=3, maw=1, glow=2, phase=0, roots=(-3, 0, 1)),
               P(**_ET_SWEPT, phase=1), P(**_ET_SWEPT, phase=2), P(dx=-2, lean=-2, near_elbow=(42, 40), near_hand=(32, 46), roots=(-2, 0, 1), phase=3)],
              [130, 160, 160, 60, 170, 110, 160], (1, 2)),
    # Roots: both hands pushed down into the ground (held), a roar; the roots coming up under the hero are fx
    "roots": ([P(bob=1, lean=-2, near_hand=(45, 48), near_elbow=(50, 36), phase=1), P(**_ET_PLANT, phase=2), P(**{**_ET_PLANT, "bob": 5}, phase=3),
               P(**{**_ET_PLANT, "bob": 6}, maw=1, phase=0), P(**{**_ET_PLANT, "bob": 6}, maw=1, phase=1), P(bob=2, lean=-1, phase=2)],
              [140, 160, 160, 120, 220, 160], (1, 2)),
    "death": ([P(dx=1, lean=4, maw=1, phase=1), P(**_ET_DEAD), P(**_ET_DEAD, alpha=0.45)], [110, 280, 150], None),
}


def treant_fx():
    """The Ember Treant's fx: 0-1 the ground cracking under the hero (34x5, on the floor, embers in the cracks, growing);
    2-5 three burnt roots bursting out of it (34x34, standing on the floor): tips, full height, full height with the
    sparks gone, sinking back."""
    H0, H2 = RAMPS[HOT][0], RAMPS[HOT][2]
    out = []
    for half in (8, 15):
        c = Canvas(34, 5)
        for x in range(17 - half, 18 + half):
            y = 3 + (1 if (x * 5) % 7 < 3 else 0)
            c.px(x, y, OUT); c.px(x, y - 1, [HOT, H2, H0, H2][x % 4] if abs(x - 17) < half - 2 else OUT)
        for x in (17 - half + 3, 17, 17 + half - 4):   # clods pushed up
            c.px(x, 1, RAMPS[CHARRED][0]); c.px(x + 1, 1, RAMPS[CHARRED][1])
        out.append(c.img)
    # (foot x, bend, height, thickness at the foot)
    ROOTS = ((8, -3, 20, 2.6), (26, 4, 22, 2.8), (17, -2, 31, 3.6))
    for k, up in enumerate((0.4, 1.0, 1.0, 0.45)):
        img = Image.new("RGBA", (34, 34))
        T = lambda x, y: (rnd(x), rnd(y))
        for i, (x, bend, h, th) in enumerate(ROOTS):
            def root(t, x=x, bend=bend, h=h * up, th=th):
                tube(t, [(x, 35), (x + bend, 34 - h * 0.5), (x - bend * 0.4, 35 - h)], th, 0.5, BARK if i else BARK_FAR, 14)
                if up == 1:   # a side shoot
                    tube(t, [(x + bend * 0.9, 34 - h * 0.45), (x + bend * 2.2, 34 - h * 0.7)], 1.2, 0.4, BARK if i else BARK_FAR, 6)
            img = tpart(img, root, T)
            m = TDraw(img, T)
            m.point((x - bend * 0.4, 35 - h * up), H0 if k < 2 else HOT); m.point((x - bend * 0.4, 36 - h * up), HOT)
        m = TDraw(img, T)
        for x in range(3, 32, 2):   # broken ground at the foot
            m.line([(x, 33), (x + 1, 33)], RAMPS[CHARRED][1 + x % 2]); m.point((x, 32 - (x * 3) % 2), RAMPS[CHARRED][0])
        if k in (0, 1):
            for x, y in (((4, 22), (13, 17), (22, 20), (30, 25)), ((3, 12), (12, 5), (24, 8), (31, 14)))[k]:
                m.point((x, y), HOT); m.point((x, y + 1), H2)
        out.append(img)
    return out


def export(name, frame_fn, anims, base_w, centre, fx=None, still_only=False):
    """Renders every frame on a wide canvas, crops them all to one box symmetric about the body column, and writes
    the game copies (Resources/Art/Mobs/Anim/<name>/<anim>/<anim>_N.png, timings.txt with holds), the still sprite
    (idle_0 at its own size), a strip and an x4 gif per animation with the knight for scale."""
    W = base_w + 2 * OX
    col = centre + OX
    raw = {a: [frame_fn(p, W, OX) for p in fr] for a, (fr, ms, hold) in anims.items()}
    half = 0
    for fr in raw.values():
        for im in fr:
            bb = im.getbbox()
            if bb:
                half = max(half, col - bb[0], bb[2] - col)
    FH = next(iter(raw.values()))[0].height
    box = (col - half, 0, col + half, FH)
    root = os.path.join(ANIM_DIR, name)
    os.makedirs(root, exist_ok=True)
    lines = ["Frame times in ms, in the order of <anim>_0, _1, ...; hold <anim>: first last = frames looped while telegraphed",
             f"centre: {half}"]
    knight = hero("idle0")
    for a, (fr, ms, hold) in anims.items():
        d = os.path.join(root, a)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):   # frames left over from a longer version of this animation
            if f.startswith(a + "_") and (f.endswith(".png") or f.endswith(".png.meta")):
                os.remove(os.path.join(d, f))
        frames = [im.crop(box) for im in raw[a]]
        for i, im in enumerate(frames):
            im.save(os.path.join(d, f"{a}_{i}.png"))
        lines.append(f"{a}: " + " ".join(str(m) for m in ms))
        if hold:
            lines.append(f"hold {a}: {hold[0]} {hold[1]}")
        # preview: knight on the left at a lunge's distance, the mob, the floor line
        big = []
        for im in frames:
            HH = max(FH, knight.height)
            c = Image.new("RGBA", (knight.width + 30 + im.width, HH + 4), BG)
            ImageDraw.Draw(c).rectangle([0, HH, c.width, HH + 4], fill=GROUND)
            c.alpha_composite(knight, (4, HH - knight.height))
            c.alpha_composite(im, (knight.width + 30, HH - FH))
            big.append(c.resize((c.width * 4, c.height * 4), Image.NEAREST))
        big[0].save(os.path.join(PREVIEWS, f"{name}_{a}.gif"), save_all=True, append_images=big[1:], duration=ms,
                    loop=0, disposal=2)
        strip = Image.new("RGBA", (len(frames) * (frames[0].width + 2), FH + 2), BG)
        for i, im in enumerate(frames):
            strip.alpha_composite(im, (i * (im.width + 2), 1))
        strip.resize((strip.width * 4, strip.height * 4), Image.NEAREST).save(os.path.join(PREVIEWS, f"{name}_{a}_strip.png"))
    with open(os.path.join(root, "timings.txt"), "w", encoding="utf8") as f:
        f.write("\n".join(lines) + "\n")
    if fx:
        for k, im in enumerate(fx):
            os.makedirs(os.path.join(root, "fx"), exist_ok=True)
            im.save(os.path.join(root, "fx", f"{name}_fx_{k}.png"))
    still = frame_fn({}, base_w, 0)
    still.save(os.path.join(MOBS, name + ".png"))
    return half


# ---------------------------------------------------------------- previews

def preview(name, new, biome, scale=6):
    """Old sprite, new sprite, knight, and the biome's other mobs, feet on one floor line, on the lake's ground."""
    old = Image.open(os.path.join(MOBS, name + ".png")).convert("RGBA")
    row = [hero("idle0"), old, new] + [Image.open(os.path.join(MOBS, m + ".png")).convert("RGBA") for m in biome]
    h = max(i.height for i in row) + 6
    w = sum(i.width + 6 for i in row) + 6
    c = Image.new("RGBA", (w, h + 4), hexc("#3a3550"))
    ImageDraw.Draw(c).rectangle([0, h, w, h + 4], fill=hexc("#221e30"))
    x = 6
    for i in row:
        c.alpha_composite(i, (x, h - i.height))
        x += i.width + 6
    return c.resize((c.width * scale, c.height * scale), Image.NEAREST)


def main():
    os.makedirs(CONCEPTS, exist_ok=True)
    os.makedirs(PREVIEWS, exist_ok=True)
    import sys
    if "sentinel" in sys.argv:
        half = export("weeping_sentinel", sentinel_frame, SENTINEL_ANIMS, SW, 14, tear_fx())
        print("weeping_sentinel: frames", 2 * half, "x", SH)
    if "crawler" in sys.argv:
        half = export("hollow_crawler", crawler_frame, CRAWLER_ANIMS, CW, 14)
        print("hollow_crawler: frames", 2 * half, "x", CH)
    if "gloomling" in sys.argv:
        half = export("gloomling", gloomling_frame, GLOOM_ANIMS, GW, 13)
        print("gloomling: frames", 2 * half, "x", GH)
    if "ghoul" in sys.argv:
        half = export("chainbound_ghoul", ghoul_frame, GHOUL_ANIMS, HW, 14)
        print("chainbound_ghoul: frames", 2 * half, "x", HH)
    if "wisp" in sys.argv:
        half = export("despair_wisp", wisp_frame, WISP_ANIMS, WW, 10)
        print("despair_wisp: frames", 2 * half, "x", WH)
    if "hulk" in sys.argv:
        half = export("abyssal_hulk", hulk_frame, HULK_ANIMS, KW, 24, hulk_wave_fx())
        print("abyssal_hulk: frames", 2 * half, "x", KH)
    if "leech" in sys.argv:
        half = export("tear_leech", leech_frame, LEECH_ANIMS, LW, 15)
        print("tear_leech: frames", 2 * half, "x", LH)
    if "moth" in sys.argv:
        half = export("murmur_moth", moth_frame, MOTH_ANIMS, MW, 14, moth_cloud_fx())
        print("murmur_moth: frames", 2 * half, "x", MH)
    if "mourner" in sys.argv:
        half = export("drowned_mourner", mourner_frame, MOURNER_ANIMS, DW, 14, mourner_wail_fx())
        print("drowned_mourner: frames", 2 * half, "x", DH)
    if "brood" in sys.argv:
        half = export("mother_brood", brood_frame, BROOD_ANIMS, BW_, 24)
        print("mother_brood: frames", 2 * half, "x", BH_)
    if "shrieker" in sys.argv:
        half = export("shrieker", shrieker_frame, SHRIEKER_ANIMS, KW2, 15, scream_ring_fx())
        print("shrieker: frames", 2 * half, "x", KH2)
    if "bat" in sys.argv:
        half = export("echo_bat", bat_frame, BAT_ANIMS, EW, 15, scream_ring_fx(128))
        print("echo_bat: frames", 2 * half, "x", EH)
    if "echo" in sys.argv:
        half = export("echo_shade", echo_frame, ECHO_ANIMS, OW, 14)
        print("echo_shade: frames", 2 * half, "x", OH)
    if "cage" in sys.argv:
        fr, ms, hold = CAGE_ANIMS["slam"]
        CAGE_ANIMS["slam_again"] = ([P(straps=False, cage=(20, -8), cage_turn=-5, near_elbow=(18, 13), near_fist=(16, 7),
                                       far_elbow=(25, 13), far_fist=(26, 7), captive=1)] + fr[1:], [140] + ms[1:], hold)
        half = export("living_cage", cage_frame, CAGE_ANIMS, CW4, 18, cage_fx())
        with open(os.path.join(ANIM_DIR, "living_cage", "timings.txt"), "a", encoding="utf8") as f:
            f.write("chain slam: 5 8\n")
        print("living_cage: frames", 2 * half, "x", CH4)
    if "courtier" in sys.argv:
        half = export("eye_courtier", courtier_frame, COURTIER_ANIMS, ECW, 15, courtier_fx())
        print("eye_courtier: frames", 2 * half, "x", ECH)
    if "lidless" in sys.argv:
        half = export("lidless_eye", lidless_frame, LIDLESS_ANIMS, LEW, 12, lidless_fx())
        print("lidless_eye: frames", 2 * half, "x", LEH)
    if "spine" in sys.argv:
        half = export("spine_crawler", spine_frame, SPINE_ANIMS, SPW, 22)
        print("spine_crawler: frames", 2 * half, "x", SPH)
    if "tear" in sys.argv:
        half = export("tear_bearer", tear_frame, TEAR_ANIMS, TBW, 15, tear_bearer_fx())
        print("tear_bearer: frames", 2 * half, "x", TBH)
    if "treant" in sys.argv:
        half = export("ember_treant", treant_frame, TREANT_ANIMS, ETW, 34, treant_fx())
        print("ember_treant: frames", 2 * half, "x", ETH)
    if "treant_base" in sys.argv:
        g = treant_frame()
        g.save(os.path.join(CONCEPTS, "ember_treant_base.png"))
        preview("ember_treant", g, ["scorched_deserter", "smoulder_spore", "eye_hoarder", "living_cage"]).save(os.path.join(PREVIEWS, "ember_treant_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 10, g.height * 10), Image.NEAREST).save(os.path.join(PREVIEWS, "ember_treant_base_zoom.png"))
    if "spore" in sys.argv:
        half = export("smoulder_spore", spore_frame, SPORE_ANIMS, SPW, 17, spore_fx())
        print("smoulder_spore: frames", 2 * half, "x", SPH)
    if "spore_base" in sys.argv:
        g = spore_frame()
        g.save(os.path.join(CONCEPTS, "smoulder_spore_base.png"))
        preview("cinder_wolf", g, ["ash_wraith", "scorched_deserter", "tear_leech", "gloomling"]).save(os.path.join(PREVIEWS, "smoulder_spore_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "smoulder_spore_base_zoom.png"))
    if "desert" in sys.argv:
        half = export("scorched_deserter", desert_frame, DESERT_ANIMS, DSW, 22, desert_fx())
        print("scorched_deserter: frames", 2 * half, "x", DSH)
    if "desert_base" in sys.argv:
        g = desert_frame()
        g.save(os.path.join(CONCEPTS, "scorched_deserter_base.png"))
        preview("scorched_deserter", g, ["ash_wraith", "escaped_prisoner", "brander", "turnkey"]).save(os.path.join(PREVIEWS, "scorched_deserter_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "scorched_deserter_base_zoom.png"))
    if "ashw" in sys.argv:
        half = export("ash_wraith", ashw_frame, ASHW_ANIMS, AWW, 19, ashw_fx())
        print("ash_wraith: frames", 2 * half, "x", AWH)
    if "ashw_base" in sys.argv:
        g = ashw_frame()
        g.save(os.path.join(CONCEPTS, "ash_wraith_base.png"))
        preview("ash_wraith", g, ["despair_wisp", "brazier_imp", "echo_shade", "drowned_mourner"]).save(os.path.join(PREVIEWS, "ash_wraith_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "ash_wraith_base_zoom.png"))
    if "wolf" in sys.argv:
        half = export("cinder_wolf", wolf_frame, WOLF_ANIMS, WFW, 24, wolf_fx())
        print("cinder_wolf: frames", 2 * half, "x", WFH)
    if "wolf_base" in sys.argv:
        g = wolf_frame()
        g.save(os.path.join(CONCEPTS, "cinder_wolf_base.png"))
        preview("cinder_wolf", g, ["hollow_crawler", "brazier_imp", "escaped_prisoner", "brander"]).save(os.path.join(PREVIEWS, "cinder_wolf_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "cinder_wolf_base_zoom.png"))
    if "hoarder" in sys.argv:
        half = export("eye_hoarder", hoarder_frame, HOARDER_ANIMS, HDW, 31, hoarder_fx())
        print("eye_hoarder: frames", 2 * half, "x", HDH)
    if "hoarder_base" in sys.argv:
        g = hoarder_frame()
        g.save(os.path.join(CONCEPTS, "eye_hoarder_base.png"))
        preview("abyssal_hulk", g, ["abyss_bellringer", "living_cage", "eye_courtier", "tear_bearer"]).save(os.path.join(PREVIEWS, "eye_hoarder_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 10, g.height * 10), Image.NEAREST).save(os.path.join(PREVIEWS, "eye_hoarder_base_zoom.png"))
    if "tear_base" in sys.argv:
        g = tear_frame()
        g.save(os.path.join(CONCEPTS, "tear_bearer_base.png"))
        preview("gloomling", g, ["eye_courtier", "spine_crawler", "lidless_eye", "turnkey"]).save(os.path.join(PREVIEWS, "tear_bearer_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "tear_bearer_base_zoom.png"))
    if "spine_base" in sys.argv:
        g = spine_frame()
        g.save(os.path.join(CONCEPTS, "spine_crawler_base.png"))
        preview("hollow_crawler", g, ["eye_courtier", "lidless_eye", "escaped_prisoner", "mother_brood"]).save(os.path.join(PREVIEWS, "spine_crawler_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 10, g.height * 10), Image.NEAREST).save(os.path.join(PREVIEWS, "spine_crawler_base_zoom.png"))
    if "lidless_base" in sys.argv:
        g = lidless_frame()
        g.save(os.path.join(CONCEPTS, "lidless_eye_base.png"))
        preview("lidless_eye", g, ["eye_courtier", "brazier_imp", "echo_bat", "murmur_moth"]).save(os.path.join(PREVIEWS, "lidless_eye_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "lidless_eye_base_zoom.png"))
    if "courtier_base" in sys.argv:
        g = courtier_frame()
        g.save(os.path.join(CONCEPTS, "eye_courtier_base.png"))
        preview("eye_courtier", g, ["eyeless_sovereign", "turnkey", "brander", "living_cage"]).save(os.path.join(PREVIEWS, "eye_courtier_base.png"))
        z = Image.new("RGBA", g.size, BG); z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "eye_courtier_base_zoom.png"))
    if "cage_base" in sys.argv:
        g = cage_frame()
        g.save(os.path.join(CONCEPTS, "living_cage_base.png"))
        preview("abyssal_hulk", g, ["abyss_bellringer", "turnkey", "brander", "escaped_prisoner", "brazier_imp"]).save(os.path.join(PREVIEWS, "living_cage_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 10, g.height * 10), Image.NEAREST).save(os.path.join(PREVIEWS, "living_cage_base_zoom.png"))
    if "imp" in sys.argv:
        half = export("brazier_imp", brazier_frame, BRAZIER_ANIMS, IW, 15, brazier_fx())
        print("brazier_imp: frames", 2 * half, "x", IH)
    if "imp_base" in sys.argv:
        g = brazier_frame()
        g.save(os.path.join(CONCEPTS, "brazier_imp_base.png"))
        preview("turnkey", g, ["brander", "escaped_prisoner"]).save(os.path.join(PREVIEWS, "brazier_imp_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "brazier_imp_base_zoom.png"))
    if "prisoner" in sys.argv:
        half = export("escaped_prisoner", prisoner_frame, PRISONER_ANIMS, PW, 14)
        print("escaped_prisoner: frames", 2 * half, "x", PH)
    if "prisoner_base" in sys.argv:
        g = prisoner_frame()
        g.save(os.path.join(CONCEPTS, "escaped_prisoner_base.png"))
        preview("turnkey", g, ["brander"]).save(os.path.join(PREVIEWS, "escaped_prisoner_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "escaped_prisoner_base_zoom.png"))
    if "brander" in sys.argv:
        half = export("brander", brander_frame, BRANDER_ANIMS, BW, 14)
        print("brander: frames", 2 * half, "x", BH)
    if "brander_base" in sys.argv:
        g = brander_frame()
        g.save(os.path.join(CONCEPTS, "brander_base.png"))
        preview("turnkey", g, ["chainbound_ghoul"]).save(os.path.join(PREVIEWS, "brander_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "brander_base_zoom.png"))
    if "turnkey" in sys.argv:
        half = export("turnkey", turnkey_frame, TURNKEY_ANIMS, TW, 14, key_fx())
        print("turnkey: frames", 2 * half, "x", TH)
    if "turnkey_base" in sys.argv:
        g = turnkey_frame()
        g.save(os.path.join(CONCEPTS, "turnkey_base.png"))
        preview("turnkey", g, ["chainbound_ghoul", "abyss_bellringer"]).save(os.path.join(PREVIEWS, "turnkey_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "turnkey_base_zoom.png"))
    if "ringer" in sys.argv:
        half = export("abyss_bellringer", ringer_frame, RINGER_ANIMS, RW, 23, scream_ring_fx(144))
        print("abyss_bellringer: frames", 2 * half, "x", RH)
    if "ringer_base" in sys.argv:
        g = ringer_frame()
        g.save(os.path.join(CONCEPTS, "abyss_bellringer_base.png"))
        preview("abyssal_hulk", g, ["shrieker", "bridge_hanged", "echo_shade"]).save(os.path.join(PREVIEWS, "abyss_bellringer_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 10, g.height * 10), Image.NEAREST).save(os.path.join(PREVIEWS, "abyss_bellringer_base_zoom.png"))
    if "hanged" in sys.argv:
        half = export("bridge_hanged", hanged_frame, HANGED_ANIMS, HW3, 14, noose_fx())
        print("bridge_hanged: frames", 2 * half, "x", HH3)
    if "hanged_base" in sys.argv:
        g = hanged_frame()
        g.save(os.path.join(CONCEPTS, "bridge_hanged_base.png"))
        preview("shrieker", g, ["echo_shade", "echo_bat"]).save(os.path.join(PREVIEWS, "bridge_hanged_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "bridge_hanged_base_zoom.png"))
    if "echo_base" in sys.argv:
        g = echo_frame()
        g.save(os.path.join(CONCEPTS, "echo_shade_base.png"))
        preview("shrieker", g, ["echo_bat"]).save(os.path.join(PREVIEWS, "echo_shade_base.png"))
        z = Image.new("RGBA", (g.width, g.height), BG)
        z.alpha_composite(g)
        z.resize((g.width * 12, g.height * 12), Image.NEAREST).save(os.path.join(PREVIEWS, "echo_shade_base_zoom.png"))
    if "bat_base" in sys.argv:
        g = bat_frame()
        g.save(os.path.join(CONCEPTS, "echo_bat_base.png"))
        preview("echo_bat", g, ["shrieker"]).save(os.path.join(PREVIEWS, "echo_bat_base.png"))
    if "shrieker_base" in sys.argv:
        g = shrieker_frame()
        g.save(os.path.join(CONCEPTS, "shrieker_base.png"))
        preview("shrieker", g, ["echo_bat"]).save(os.path.join(PREVIEWS, "shrieker_base.png"))
    if "brood_base" in sys.argv:
        g = brood_frame()
        g.save(os.path.join(CONCEPTS, "mother_brood_base.png"))
        preview("weeping_sentinel", g, ["drowned_mourner", "tear_leech"]).save(os.path.join(PREVIEWS, "mother_brood_base.png"))
    if "mourner_base" in sys.argv:
        g = mourner_frame()
        g.save(os.path.join(CONCEPTS, "drowned_mourner_base.png"))
        preview("weeping_sentinel", g, ["tear_leech", "murmur_moth"]).save(os.path.join(PREVIEWS, "drowned_mourner_base.png"))
    if "moth_base" in sys.argv:
        g = moth_frame()
        g.save(os.path.join(CONCEPTS, "murmur_moth_base.png"))
        preview("weeping_sentinel", g, ["tear_leech"]).save(os.path.join(PREVIEWS, "murmur_moth_base.png"))
    if "leech_base" in sys.argv:
        g = leech_frame()
        g.save(os.path.join(CONCEPTS, "tear_leech_base.png"))
        preview("weeping_sentinel", g, ["weeping_sentinel"]).save(os.path.join(PREVIEWS, "tear_leech_base.png"))
    if "hulk_base" in sys.argv:
        g = hulk_frame()
        g.save(os.path.join(CONCEPTS, "abyssal_hulk_base.png"))
        preview("abyssal_hulk", g, ["hollow_crawler", "gloomling", "chainbound_ghoul"]).save(
            os.path.join(PREVIEWS, "abyssal_hulk_base.png"))
    if "wisp_base" in sys.argv:
        g = wisp_frame()
        g.save(os.path.join(CONCEPTS, "despair_wisp_base.png"))
        preview("despair_wisp", g, ["hollow_crawler", "gloomling", "chainbound_ghoul"]).save(
            os.path.join(PREVIEWS, "despair_wisp_base.png"))
    if "ghoul_base" in sys.argv:
        g = ghoul_frame()
        g.save(os.path.join(CONCEPTS, "chainbound_ghoul_base.png"))
        preview("chainbound_ghoul", g, ["hollow_crawler", "gloomling", "despair_wisp"]).save(
            os.path.join(PREVIEWS, "chainbound_ghoul_base.png"))
    if "gloom_base" in sys.argv:
        g = gloomling_frame()
        g.save(os.path.join(CONCEPTS, "gloomling_base.png"))
        preview("gloomling", g, ["hollow_crawler", "chainbound_ghoul", "despair_wisp"]).save(
            os.path.join(PREVIEWS, "gloomling_base.png"))


if __name__ == "__main__":
    main()
