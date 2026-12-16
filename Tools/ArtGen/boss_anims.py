"""
Animations of the zone bosses, drawn as posable figures: every frame is the boss's own list of parts (the same as
the still sprite in boss_sprites.py) with new joint positions and, where a part crosses the body, a new layer order.
Rules: Docs/BossAnimation.md (layers, anatomy, timings, checks).

Pilot: Iron Marshal (2-2) - idle, walk, strike (the banner brought down overhead).

Writes, per boss and animation:
  Art/Bosses/<Boss>/<anim>/<anim>_N.png   frames, all on one canvas, feet on the bottom row, body in a fixed column
  Art/Bosses/<Boss>/timings.txt           frame times in ms
  Art/Previews/BossAnims/<boss>_<anim>.gif  x4 on the arena floor colour, with the knight for scale
  Assets/Resources/Art/Bosses/<Boss>/...    the game's copies: same frames centred on the body (CENTRE), plus timings.txt

Run:  python Tools/ArtGen/boss_anims.py
"""
import math
import random
import os
from PIL import Image, ImageDraw
from pixel import hexc, Canvas
from world import ROOT, ramp, trim, hero, part, RAMPS, RUST, IRON, WOOD, BONE, OUT, EYE_RED
from act1 import LEATHER
from act2 import FADED, OLDRED, GHOST, GHOST_HI
from kingdom import eye
from boss_concepts import fig, tube, along, DARK, SMOKE

ART = os.path.join(ROOT, "Art", "Bosses")
PREV = os.path.join(ROOT, "Art", "Previews", "BossAnims")
BG = (46, 42, 58, 255)

IRON_FAR = ramp("#8c909c", "#5c606c", "#383a46")    # plate on the far side of the body, one step into shadow
RUST_SPOT = hexc("#8a4524")
SEAM = hexc("#4c4f5e")
SMEAR = ramp("#e8ffff", "#9fe0e8", "#5e9aa6")        # the ghost light the banner leaves behind in a swing


# ---------------------------------------------------------------- geometry

def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def ik(root, end, l1, l2, bend):
    """Middle joint of a two-bone limb from root to end. bend=-1 puts the joint on the left of the root->end line
    (knees and elbows pointing forward for a figure facing left), +1 on the right."""
    dx, dy = end[0] - root[0], end[1] - root[1]
    d = max(1e-6, min(math.hypot(dx, dy), l1 + l2 - 0.01))
    a = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    base = math.atan2(dy, dx)
    # screen y points down, so a positive angle turns clockwise on screen
    ang = base + a if bend > 0 else base - a
    j = (root[0] + l1 * math.cos(ang), root[1] + l1 * math.sin(ang))
    # make sure the joint is on the asked side in screen terms (left of the limb = smaller x for a hanging limb)
    other = (root[0] + l1 * math.cos(base - a if bend > 0 else base + a), root[1] + l1 * math.sin(base - a if bend > 0 else base + a))
    if (bend < 0 and other[0] < j[0]) or (bend > 0 and other[0] > j[0]):
        j = other
    return j


def slab(t, a, b, w0, w1, col):
    """A straight limb segment from a to b, w0 wide at a and w1 at b, with straight edges (tube() is a chain of discs
    and leaves bumps on the outline), round caps at both ends for the joints."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    t.poly([(a[0] + nx * w0 / 2, a[1] + ny * w0 / 2), (b[0] + nx * w1 / 2, b[1] + ny * w1 / 2),
            (b[0] - nx * w1 / 2, b[1] - ny * w1 / 2), (a[0] - nx * w0 / 2, a[1] - ny * w0 / 2)], col)
    for (x, y), w in ((a, w0), (b, w1)):
        t.ell(x - w / 2 + 0.5, y - w / 2 + 0.5, x + w / 2 - 0.5, y + w / 2 - 0.5, col)


def rot(p, origin, deg):
    """Rotate p round origin; positive deg turns clockwise on screen."""
    a = math.radians(deg)
    x, y = p[0] - origin[0], p[1] - origin[1]
    return (origin[0] + x * math.cos(a) - y * math.sin(a), origin[1] + x * math.sin(a) + y * math.cos(a))


def pole_axis(grip, ang, up, down):
    """Top and butt of a straight pole held at `grip`; ang 0 = upright, positive tips the top back (to the right)."""
    s, c = math.sin(math.radians(ang)), math.cos(math.radians(ang))
    return (grip[0] + up * s, grip[1] - up * c), (grip[0] - down * s, grip[1] + down * c)


def build(w, h, items):
    """Like boss_concepts.fig, but ("raw", fn) items draw flat marks straight onto the picture at their place in the
    layer order (no shading, outline or cast shadow), so nearer parts drawn later cover them."""
    c = Canvas(w, h)
    for it in items:
        if isinstance(it, tuple) and it[0] == "raw":
            it[1](ImageDraw.Draw(c.img))
        elif isinstance(it, tuple):
            part(c, *it)
        else:
            part(c, it)
    return c.img


class Turned:
    """A drawing surface (Canvas or ImageDraw) whose every point goes through T first: a part drawn on it comes out
    turned as a shape, not as a turned picture, so it is filled, shaded and outlined afresh where it lies."""
    def __init__(self, base, T):
        self.base, self.T = base, T

    def pts(self, xy):
        if xy and not isinstance(xy[0], (tuple, list)):
            xy = list(zip(xy[0::2], xy[1::2]))
        return [self.T(q) for q in xy]

    def ring(self, x0, y0, x1, y1, n=28):
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0) / 2, abs(y1 - y0) / 2
        return [self.T((cx + rx * math.cos(k * math.tau / n), cy + ry * math.sin(k * math.tau / n))) for k in range(n)]

    # Canvas
    def poly(self, pts, c):
        self.base.poly(self.pts(pts), c)

    def ell(self, x0, y0, x1, y1, c):
        self.base.poly(self.ring(x0, y0, x1, y1), c)

    def rect(self, x0, y0, x1, y1, c):
        self.base.poly(self.pts([(x0, y0), (x1 + 1, y0), (x1 + 1, y1 + 1), (x0, y1 + 1)]), c)

    def line(self, pts, c=None, w=1, fill=None, width=None):
        if hasattr(self.base, "poly"):
            self.base.line(self.pts(pts), c if c is not None else fill, width or w)
        else:
            self.base.line(self.pts(pts), fill=fill if fill is not None else c, width=width or w)

    def px(self, x, y, c):
        self.base.px(*self.T((x, y)), c)

    # ImageDraw (raw marks)
    def polygon(self, xy, fill=None, outline=None):
        self.base.polygon(self.pts(xy), fill=fill, outline=outline)

    def ellipse(self, bbox, fill=None, outline=None):
        x0, y0, x1, y1 = bbox if len(bbox) == 4 else (*bbox[0], *bbox[1])
        self.base.polygon(self.ring(x0, y0, x1, y1, 16), fill=fill, outline=outline)

    def rectangle(self, bbox, fill=None, outline=None):
        x0, y0, x1, y1 = bbox if len(bbox) == 4 else (*bbox[0], *bbox[1])
        self.base.polygon(self.pts([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), fill=fill, outline=outline)

    def point(self, xy, fill=None):
        self.base.point(self.pts(xy if isinstance(xy, list) else [xy]), fill=fill)


def build_turned(w, h, items, T):
    """build(), with every part and mark drawn through T (see Turned)."""
    out = []
    for it in items:
        if isinstance(it, tuple) and it[0] == "raw":
            out.append(("raw", (lambda f: lambda d: f(Turned(d, T)))(it[1])))
        elif isinstance(it, tuple):
            out.append(((lambda f: lambda t: f(Turned(t, T)))(it[0]),) + it[1:])
        else:
            out.append((lambda f: lambda t: f(Turned(t, T)))(it))
    return build(w, h, out)


# ---------------------------------------------------------------- Iron Marshal, posable

POLE_LEN = 80
ARM = (13, 12)             # upper arm, forearm
LEG = (12.5, 12.8)         # thigh, shin: straight at rest (hip to ankle is 25 px)

MARSHAL_IDLE = dict(
    body=(0, 0),           # shift of everything from the hips up
    head=(0, 0),           # extra shift of the helm (nod, lag)
    near_foot=(27, 84), far_foot=(36, 84),   # ankles; the sabot sits under them
    near_toe=0, far_toe=0,                   # sabot tilt in degrees (toe down > 0)
    far_knee=None,                           # set the far knee by hand (kneeling: knee on the floor), else IK
    grip=(16, 42),         # the right (far) fist; the pole runs through it
    pole=0, grip_at=45,    # pole angle, how far up the pole from the butt the fist holds it: always the middle
    free_hand=(27, 53),    # the left (near) fist, free
    far_sh=None,           # move the right shoulder (it rises and comes forward when the arm goes up), body-relative
    far_elbow=None,        # set the right elbow by hand (the hand behind the head, the elbow ahead of the face), else IK
    hem=0,                 # cloak and tabard hem lag (px, + = back)
    flag_wave=0,           # cloth tip flutter (px)
    smear=None,            # (from_angle, to_angle) of a swing trail behind the pole head
    near_bend=0,           # force the near elbow's side (+1 back/down, -1 forward); 0 = by the hand's height
    flag_flip=True,        # cloth ahead of the pole (forward when upright, under it when levelled); False: behind
    streak=0,              # straight smear behind the spearhead along the pole (a thrust), its length in px
    visor=1.0,             # the ghost light in the visor: 1 full, 0.5 dim (no highlight), 0 out
    wisp=None,             # his soul leaving: how far above the helm the little flame is (px), None = none
    alpha=1.0,             # the whole figure's opacity (the empty armour fading at the end of the death)
)


def marshal_pose(**over):
    p = dict(MARSHAL_IDLE)
    p.update(over)
    return p


def marshal_frame(p, W=176, H=132, OX=72, OY=44):
    """One frame of the Iron Marshal, in profile facing left: the banner in his right (far) hand, ahead of his face,
    the left (near) hand free. Local coordinates are those of the still sprite (feet on y 87); the frame canvas puts
    local (0, 0) at (OX, OY), so there is room for the banner swinging round him."""
    def L(x, y):
        return (x + OX, y + OY)
    # A pole tilted by a few degrees reads as bent wood: near-upright poles are drawn exactly upright.
    if abs(p["pole"]) < 10:
        p = dict(p, pole=0)
    B = p["body"]
    Hd = add(B, p["head"])
    b = lambda x, y: L(x + B[0], y + B[1])
    h = lambda x, y: L(x + Hd[0], y + Hd[1])
    # profile: the shoulders one behind the other, the hips too
    near_sh, far_sh = (30 + B[0], 30 + B[1]), add(p["far_sh"] or (35, 28), B)
    near_hip, far_hip = (29 + B[0], 59 + B[1]), (34 + B[0], 59 + B[1])
    grip = p["grip"]
    top, butt = pole_axis(grip, p["pole"], POLE_LEN - p["grip_at"], p["grip_at"])
    hem = p["hem"]

    def cloak(t):   # from the back of the shoulders down his back
        t.poly([b(34, 24), b(43, 25), b(48, 44), L(54 + B[0] + hem, 84), L(49 + B[0] + hem, 80), L(45 + B[0] + hem, 86),
                L(41 + B[0] + hem, 79), L(38 + B[0] + hem, 84), b(36, 60)], OLDRED)

    def flag(t):   # crossbar 2 px below the spearhead socket, cloth hanging from it, both turn with the pole
        o, a, w = top, p["pole"], p["flag_wave"]
        sx = -1 if p["flag_flip"] else 1
        f = lambda x, y: L(*rot((o[0] + sx * x, o[1] + y), o, a))
        t.poly([f(1, 2), f(25, 2), f(25, 4), f(1, 4)], WOOD)
        t.poly([f(1, 4), f(25, 4), f(25, 23 + w), f(18, 19 + w), f(11, 24), f(1, 20)], FADED)

    def leg(t, hip, foot, toe, col, knee=None):
        knee = knee or ik(hip, foot, LEG[0], LEG[1], -1)
        mid = ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2)
        slab(t, L(*mid), L(*knee), 8, 7, col)
        slab(t, L(*knee), L(*foot), 7, 6, col)
        t.poly([L(*rot((foot[0] + x, foot[1] + y), foot, toe)) for x, y in [(-8, 0), (3, 0), (3, 3), (-9, 3)]], col)

    def far_arm(t):   # the right arm, on the far side: behind the body, only the fist shows ahead of the chest
        el = p["far_elbow"] or ik(far_sh, grip, ARM[0], ARM[1], +1)
        slab(t, L(*far_sh), L(*el), 6, 5, IRON_FAR)
        slab(t, L(*el), L(*grip), 5, 5, IRON_FAR)

    def far_fist(t):
        t.rect(*L(grip[0] - 3, grip[1] - 3), *L(grip[0] + 3, grip[1] + 4), IRON_FAR)
        t.rect(*L(grip[0] + 2, grip[1] - 2), *L(grip[0] + 5, grip[1] + 3), IRON_FAR)

    def cuirass(t):   # the breastplate bulges forward (left), the backplate is flatter
        t.poly([b(24, 25), b(38, 24), b(43, 30), b(43, 44), b(40, 54), b(24, 54), b(20, 46), b(18, 36), b(20, 29)], IRON)
        t.poly([b(23, 52), b(41, 52), b(42, 60), b(22, 60)], IRON)

    def pauldron(t, sh, dx0, dy0, dx1, dy1, col):
        x0, y0, x1, y1 = sh[0] + dx0, sh[1] + dy0, sh[0] + dx1, sh[1] + dy1
        t.ell(*L(x0, y0), *L(x1, y1), col)
        t.rect(*L(x0 + 1, (y0 + y1) / 2), *L(x1 - 1, y1 + 2), col)

    def tabard(t):
        t.poly([b(22, 50), b(41, 50), L(43 + B[0] + hem, 69 + B[1]), L(37 + B[0] + hem, 66 + B[1]),
                L(31 + B[0] + hem, 70 + B[1]), L(25 + B[0] + hem, 66 + B[1]), L(15 + B[0] + min(hem, 0), 70 + B[1])], OLDRED)

    def belt(t):
        t.rect(*b(22, 49), *b(42, 51), LEATHER)
        t.rect(*b(23, 48), *b(27, 52), RUST)   # the buckle at the front

    def helm(t):   # profile: a domed great helm, the face plate jutting forward a little at the front
        t.ell(*h(24, 4), *h(39, 15), IRON)
        t.rect(*h(25, 9), *h(39, 21), IRON)
        t.poly([h(22, 11), h(26, 10), h(26, 21), h(23, 19)], IRON)     # the face plate, a ridge down its front
        t.poly([h(25, 18), h(39, 18), h(38, 24), h(27, 24)], IRON)     # the gorget

    def plume(t):   # the crest streams back off the top
        t.poly([h(30, 4), h(36, 0), h(44, 0), h(47, 3), h(42, 4), h(38, 7)], OLDRED)

    def pole(t):
        t.line([L(*top), L(*butt)], WOOD, 2)
        tip = [(-1, 0), (-1, -3), (0, -6), (1, -6), (2, -3), (2, 0)]
        t.poly([L(*rot((top[0] + x - 0.5, top[1] + y), top, p["pole"])) for x, y in tip], IRON)

    def smear(t):   # one frame: a trail of ghost light where the pole head just was, only along the swing
        a0, a1 = p["smear"]
        up = POLE_LEN - p["grip_at"]
        n = 10
        outer = [pole_axis(grip, a0 + (a1 - a0) * k / n, up + 1, 0)[0] for k in range(n + 1)]
        inner = [pole_axis(grip, a0 + (a1 - a0) * k / n, up * (0.97 - 0.2 * k / n), 0)[0] for k in range(n, -1, -1)]
        t.poly([L(*q) for q in outer + inner], SMEAR)

    def streak(t):   # a thrust: two lines of ghost light trail the spearhead along the pole
        ax, ay = top[0] - butt[0], top[1] - butt[1]
        d = math.hypot(ax, ay)
        ux, uy, nx, ny = ax / d, ay / d, -ay / d, ax / d
        for off, k in ((-3, 1.0), (3, 0.7)):
            a = (top[0] - ux * 3 + nx * off, top[1] - uy * 3 + ny * off)
            b = (a[0] - ux * p["streak"] * k, a[1] - uy * p["streak"] * k)
            t.line([L(*a), L(*b)], SMEAR, 1)

    nh = p["free_hand"]   # the free left fist

    def near_arm(t):
        bend = p["near_bend"] or (-1 if nh[1] < near_sh[1] - 4 else +1)
        el = ik(near_sh, nh, ARM[0], ARM[1], bend)
        slab(t, L(*near_sh), L(*el), 7, 6, IRON)
        slab(t, L(*el), L(*nh), 6, 6, IRON)

    def fist(t):
        t.ell(*L(nh[0] - 4, nh[1] - 2), *L(nh[0] + 4, nh[1] + 6), IRON)

    def flag_marks(d):
        sx = -1 if p["flag_flip"] else 1
        cx, cy = top[0] + sx * 8, top[1] + 10
        ring = [rot((cx + 3.2 * math.cos(k * math.tau / 16), cy + 1.9 * math.sin(k * math.tau / 16)), top, p["pole"]) for k in range(16)]
        d.polygon([L(*q) for q in ring], fill=BONE, outline=OUT)
        ex, ey = L(*rot((cx, cy), top, p["pole"]))
        d.point((round(ex), round(ey)), fill=GHOST)

    def cuirass_marks(d):
        bx, by = b(0, 0)
        d.line([(bx + 21, by + 33), (bx + 23, by + 46)], fill=SEAM)   # the ridge seen side on, near the front edge
        for x, y in ((33, 40), (37, 46), (28, 47)):
            d.point([(bx + x, by + y), (bx + x + 1, by + y)], fill=RUST_SPOT)

    def lames(d, sh, x0, x1, col):
        sx, sy = L(*sh)
        for dy in (0, 3):
            d.line([(round(sx + x0), round(sy + dy)), (round(sx + x1), round(sy + dy))], fill=col)

    def helm_marks(d):
        hx, hy = h(0, 0)
        d.rectangle([hx + 22, hy + 12, hx + 30, hy + 13], fill=DARK)   # the slit runs from the face plate back
        if p["visor"] > 0:
            d.point([(hx + 24, hy + 12), (hx + 25, hy + 12)], fill=GHOST)   # one eye in profile
        if p["visor"] >= 1:
            d.point([(hx + 24, hy + 13)], fill=GHOST_HI)
        d.line([(hx + 26, hy + 5), (hx + 26, hy + 10)], fill=SEAM)          # the dome's seam over the face plate
        for y in (16, 18):
            d.point([(hx + 24, hy + y), (hx + 27, hy + y)], fill=DARK)      # breathing holes
        for x in (31, 35):
            d.point((hx + x, hy + 16), fill=hexc("#c8ccd6"))                 # rivets on the side

    def fingers(d):   # on the far fist, round the pole
        gx, gy = round(L(*grip)[0]), round(L(*grip)[1])
        d.line([(gx + 1, gy - 1), (gx + 1, gy + 2)], fill=hexc("#383a46"))
        d.line([(gx + 3, gy - 1), (gx + 3, gy + 2)], fill=hexc("#383a46"))

    # Layers: the banner is in his right hand, on the far side, so pole, far arm and far fist lie behind the body
    # in every frame (the fist and pole show ahead of the chest, above the helm and below the tabard), and behind
    # the cloak too where the pole passes his back (the user's catch); the free left arm is the near plane.
    parts = [flag, ("raw", flag_marks), far_arm, pole, far_fist, ("raw", fingers), cloak,
             lambda t: leg(t, far_hip, p["far_foot"], p["far_toe"], IRON_FAR, p["far_knee"]),
             lambda t: pauldron(t, far_sh, -5, -6, 6, 3, IRON_FAR),
             lambda t: leg(t, near_hip, p["near_foot"], p["near_toe"], IRON),
             cuirass, ("raw", cuirass_marks), tabard, belt, plume, helm, ("raw", helm_marks)]
    if p["smear"]:
        parts.append((smear, False, False))
    if p["streak"]:
        parts.append((streak, False, False))
    parts += [near_arm, lambda t: pauldron(t, near_sh, -7, -7, 7, 3, IRON), ("raw", lambda d: lames(d, near_sh, -6, 6, SEAM)),
              fist]
    if p["wisp"] is not None:
        def wisp(d):   # a small ghost flame rising out of the helm: a bright core, a pale tongue that sways
            hx, hy = h(0, 0)
            x, y = hx + 31, hy + 4 - p["wisp"]
            sway = 1 if p["wisp"] % 8 >= 4 else 0
            d.polygon([(x - 2, y + 2), (x + sway, y - 5), (x + 2, y + 2), (x, y + 4)], fill=GHOST)
            d.line([(x, y - 1), (x, y + 2)], fill=GHOST_HI)
        parts.append(("raw", wisp))
    img = build(W, H, parts)
    if p["alpha"] < 1:
        a = img.getchannel("A").point(lambda v: round(v * p["alpha"]))
        img.putalpha(a)
    return img


def marshal_still():
    """The still sprite (Mobs/iron_marshal.png): idle frame 0."""
    return trim(marshal_frame(marshal_pose()))


# ---------------------------------------------------------------- Iron Marshal, animations

def marshal_idle():
    """Breath: chest and shoulders up 1 px, the helm a frame later; the fist stays on the planted pole."""
    P = marshal_pose
    return [(P(), 300),
            (P(body=(0, -1), hem=0, flag_wave=1), 260),
            (P(body=(0, -1), head=(0, 0), hem=1, flag_wave=1), 300),
            (P(body=(0, 0), head=(0, -1), hem=1, flag_wave=0), 260)]


def marshal_walk():
    """Six frames, three per step. The ground slides back under the planted foot (the game moves the boss);
    the body is lowest at contact and highest before the next one; the banner is carried, butt off the floor."""
    # The swinging foot passes under the knee or just ahead of it, so the shin hangs nearly upright; a foot left
    # behind the hip while lifted folds the leg into a "<" (the user's catch).
    near_x = [-4, -2, 1, 4, 0, -3]          # ankle x relative to the hip: a short, heavy stride
    near_y = [0, 0, 0, -1, -2, -1]          # lift of the swinging foot
    toe = [-6, 0, 0, 8, 0, -4]              # heel strike toe up, toe off toe down
    bob = [1, 0, 0, 1, 0, 0]                # down 1 px at contact; more bob folds the knees forward
    frames = []
    for i in range(6):
        j = (i + 3) % 6
        by = bob[i]
        frames.append((marshal_pose(
            body=(0, by),
            near_foot=(29 + near_x[i], 84 + near_y[i]), near_toe=toe[i],
            far_foot=(34 + near_x[j], 84 + near_y[j]), far_toe=toe[j],
            grip=(16 + (1 if i in (1, 4) else 0) - (1 if i in (2, 5) else 0), 40 + by),
            pole=0,
            free_hand=(27 - near_x[i] * 0.6, 53 + by),   # the free arm swings against the near leg
            hem=1 if i in (0, 3) else 0, flag_wave=i % 2), 110 if i in (0, 3) else 100))
    return frames


def marshal_strike():
    """The banner brought down overhead onto the floor in front of him.
    anticipation (the right fist hauled back behind the helm, the elbow up ahead of the face, the pole over his head) - smear - hit (held) - follow-through - recover - overshoot."""
    P = marshal_pose
    return [(P(), 120),
            (P(body=(2, 1), head=(1, 0), grip=(32, 8), far_elbow=(20, 13), far_sh=(32, 24), pole=74,
               free_hand=(29, 52), hem=-1, flag_flip=False), 220),
            (P(body=(3, 1), head=(1, 0), grip=(33, 9), far_elbow=(21, 14), far_sh=(32, 24), pole=77,
               free_hand=(30, 52), hem=-1, flag_wave=1, flag_flip=False), 160),
            (P(body=(-2, 1), grip=(14, 26), pole=-55, free_hand=(26, 52), hem=1,
               smear=(77, -55)), 60),
            (P(body=(-3, 2), head=(-1, 1), grip=(7, 44), pole=-116, free_hand=(25, 54), hem=2), 190),
            (P(body=(-3, 2), head=(-1, 1), grip=(6, 45), pole=-120, free_hand=(25, 54), hem=2), 120),
            (P(body=(-1, 1), grip=(12, 36), pole=-45, hem=1), 110),
            (P(body=(1, 0), hem=-1), 100)]


# The moves (Docs/BossAttacks.md, BossMoves.cs). Each has a hold frame that the game loops while the move is
# telegraphed (the boss glows 0.8-1.1 s), marked in its docstring; the frames after it are the action.

def marshal_lunge():
    """Banner Lunge: the banner levelled at the hip, drawn back (hold: frame 2), then a step and a thrust 5 forward."""
    P = marshal_pose
    lv = dict(flag_flip=True)
    return [(P(), 100),
            (P(body=(2, 1), grip=(28, 42), pole=-90, near_bend=1, free_hand=(29, 52), hem=-1, **lv), 160),
            (P(body=(3, 2), grip=(31, 43), pole=-92, near_bend=1, free_hand=(30, 52), hem=-1, flag_wave=1, **lv), 300),
            (P(body=(-5, 2), near_foot=(20, 84), grip=(5, 41), pole=-90, streak=16, hem=1, **lv), 60),
            (P(body=(-7, 2), near_foot=(18, 84), grip=(1, 41), pole=-89, hem=2, **lv), 190),
            (P(body=(-7, 2), near_foot=(18, 84), grip=(0, 42), pole=-88, hem=2, flag_wave=1, **lv), 120),
            (P(body=(-3, 1), near_foot=(23, 84), grip=(11, 42), pole=-60, hem=1), 120),
            (P(body=(1, 0), hem=-1), 100)]


def marshal_standard():
    """Planted Standard: the banner lifted high (hold: frame 2), then driven butt-first into the floor in front of
    him; he crouches over it while the ring goes out, then pulls it free."""
    P = marshal_pose
    return [(P(), 100),
            (P(body=(0, -1), grip=(18, 32), pole=0, flag_wave=1), 160),
            (P(body=(1, -1), head=(0, -1), grip=(19, 26), pole=3, flag_wave=2), 300),
            (P(body=(-1, 2), grip=(16, 46), pole=-2, hem=1, flag_wave=-1), 60),
            (P(body=(-1, 3), head=(0, 1), grip=(16, 49), pole=-2, hem=2, free_hand=(26, 57)), 220),
            (P(body=(-1, 3), head=(0, 1), grip=(16, 49), pole=-2, hem=1, free_hand=(26, 57), flag_wave=1), 200),
            (P(body=(0, 1), grip=(16, 45), pole=-1, hem=0), 140),
            (P(), 100)]


def marshal_volley():
    """Garrison Volley: the banner raised and waved (hold: frames 2-3, loop), then swept forward at the hero, the
    order to loose."""
    P = marshal_pose
    return [(P(), 100),
            (P(body=(1, -1), grip=(18, 34), pole=4, flag_wave=1), 140),
            (P(body=(1, -1), grip=(19, 32), pole=0, flag_wave=3), 260),
            (P(body=(1, -1), grip=(17, 32), pole=0, flag_wave=-1), 260),
            (P(body=(-2, 0), grip=(12, 30), pole=-50, smear=(6, -50), hem=1), 60),
            (P(body=(-3, 1), grip=(10, 31), pole=-58, hem=2, flag_wave=2), 260),
            (P(body=(-1, 0), grip=(14, 36), pole=-25, hem=1), 120),
            (P(body=(1, 0), hem=-1), 100)]


def marshal_charge_start():
    """Cavalry Charge, start: he crouches with the banner levelled like a lance (hold: frame 2)."""
    P = marshal_pose
    lv = dict(flag_flip=True)
    return [(P(), 100),
            (P(body=(2, 2), grip=(26, 43), pole=-88, near_bend=1, free_hand=(29, 53), hem=-1, **lv), 160),
            (P(body=(3, 3), grip=(28, 44), pole=-90, near_bend=1, free_hand=(30, 54), hem=-1, flag_wave=1, **lv), 300)]


def marshal_charge_loop():
    """Cavalry Charge, the run (loops while he crosses the arena): leaning in, a long stride, the cloth streaming."""
    # Legs stay nearly straight at contact (no extra crouch) and the swinging foot is carried ahead of the knee,
    # so no leg folds into a "<".
    near_x = [-6, 0, 5, -3]
    near_y = [0, 0, 0, -2]
    toe = [-8, 0, 8, -4]
    bob = [0, -1, 0, -1]
    lv = dict(flag_flip=True)
    out = []
    for i in range(4):
        j = (i + 2) % 4
        out.append((marshal_pose(body=(-4, bob[i]), near_foot=(25 + near_x[i], 84 + near_y[i]), near_toe=toe[i],
                                 far_foot=(30 + near_x[j], 84 + near_y[j]), far_toe=toe[j],
                                 grip=(12, 42 + bob[i]), pole=-89, free_hand=(24 - near_x[i] * 0.6, 53),
                                 hem=3, flag_wave=(i % 2) * 2, **lv), 80))
    return out


def marshal_charge_stop():
    """Cavalry Charge, the stop at the wall: heels dug in, the lance up, back to idle."""
    P = marshal_pose
    return [(P(body=(2, 2), near_foot=(22, 84), near_toe=-10, grip=(22, 40), pole=-70,
               hem=-2), 160),
            (P(body=(1, 1), grip=(18, 40), pole=-30, hem=-1), 120),
            (P(body=(1, 0)), 100)]


def marshal_ranks():
    """Form Ranks: the banner raised straight up overhead and held while the cloth flies (hold: frames 2-4, loop);
    the ghosts of his garrison answer it. Then it comes down to the floor."""
    P = marshal_pose
    return [(P(), 100),
            (P(body=(0, -1), grip=(20, 28), pole=0, flag_wave=1), 150),
            (P(body=(0, -2), head=(0, -1), grip=(20, 1), pole=0, flag_wave=2), 220),
            (P(body=(0, -2), head=(0, -1), grip=(20, 0), pole=1, flag_wave=-1), 220),
            (P(body=(0, -2), head=(0, -1), grip=(20, 0), pole=-1, flag_wave=3), 220),
            (P(body=(0, 1), grip=(17, 44), pole=0, hem=1), 140),
            (P(), 100)]


def marshal_death():
    """Death, 5 s: the blow throws him back, his knees go, he sinks onto one knee leaning on the banner, the helm
    bows and the light in the visor dims and goes out; his soul leaves the helm as a little flame and rises, and
    the empty armour fades. The last frame is empty (the game removes the boss after it).

    The kneel, side view: the front leg's thigh runs forward almost level, its shin stands upright and the sabot
    lies flat, toe forward; the back knee is on the floor, its shin lies back along the floor and the sabot shows
    behind him, toe back. The banner's butt is planted ahead of the front toe and the pole leans back to his fist, the cloth
    flying forward clear of the bowed helm; his free left fist rests on the front knee."""
    P = marshal_pose
    kneel = dict(body=(-4, 10), near_foot=(13, 84), far_foot=(48, 80), far_toe=-90, far_knee=(36, 84),
                 grip=(10, 42), pole=12, free_hand=(20, 64), hem=0)   # the free fist on the front knee
    bow = dict(head=(-1, 3), visor=0, **kneel)
    return [(P(body=(3, 1), head=(1, 0), grip=(19, 40), hem=-1, free_hand=(30, 52)), 200),
            (P(body=(0, 2), head=(1, 1), near_foot=(24, 84), grip=(17, 42), hem=0, free_hand=(27, 55)), 300),
            (P(**kneel), 900),
            (P(head=(-1, 3), visor=0.5, **kneel), 800),
            (P(wisp=2, **bow), 250),
            (P(wisp=6, **bow), 250),
            (P(wisp=10, **bow), 250),
            (P(wisp=14, **bow), 250),
            (P(wisp=19, **bow), 250),
            (P(wisp=24, **bow), 250),
            (P(alpha=0.75, **bow), 350),
            (P(alpha=0.5, **bow), 350),
            (P(alpha=0.25, **bow), 350),
            (P(alpha=0.0, **bow), 250)]

MARSHAL = ("IronMarshal", "iron_marshal", marshal_frame,
           {"idle": marshal_idle, "walk": marshal_walk, "strike": marshal_strike, "lunge": marshal_lunge,
            "standard": marshal_standard, "volley": marshal_volley, "charge_start": marshal_charge_start,
            "charge_loop": marshal_charge_loop, "charge_stop": marshal_charge_stop, "ranks": marshal_ranks,
            "death": marshal_death})



# ---------------------------------------------------------------- Mother of Murmurs (1-2), posable

# Her eight legs at rest, as in the still sprite: (hip, knee, tip). Far legs first (in shadow), near legs after; in
# each side I, II reach forward and III, IV back. The femur and the rest of the leg keep their rest lengths in every
# pose (the knee is solved, always up: a spider's patella stands above both hip and tip).
MOTHER_FAR = [((38, 52), (26, 31), (13, 81)), ((44, 52), (37, 33), (29, 81)),
              ((52, 52), (60, 33), (62, 81)), ((56, 52), (72, 31), (82, 81))]
MOTHER_NEAR = [((36, 58), (18, 37), (3, 81)), ((42, 60), (30, 41), (19, 81)),
               ((52, 60), (64, 45), (70, 81)), ((57, 58), (81, 48), (91, 81))]
# She faces us: the spider's abdomen is behind her, in the back plane, wider than she is, so it shows round her on
# both sides and over her shoulders. The faces of the lost sit on what shows of it, two high, one low.
ABDOMEN_BOX = ((20, 8), (72, 52))   # 52 wide: ~1.6x the cephalothorax (32), nearly round, as spiders are
FACES = ((27, 20), (65, 20), (67, 33))
ABDOMEN_COL = ramp("#7a4a6a", "#56324c", "#351c30")   # dusky plum: not the legs' cold violet chitin, so it reads apart
WISP_FROM = lambda x, y: (46 + (x - 75) * 2.7, y - 8)   # the lost were set by the old faces (68 / 82 / 75 across)

MOTHER_IDLE = dict(
    body=(0, 0),        # the spider: cephalothorax, stalk, abdomen and the legs' hips
    abdomen=(0, 0),     # extra shift of the abdomen (a breath, raising it to spin)
    torso=(0, 0),       # the woman from the waist up, on top of body
    head=(0, 0),        # extra shift of her head and hair
    feet=None,          # 8 tips (far I-IV, near I-IV) as offsets (dx, dy) from rest; None = all at rest
    lift={},            # raised legs, {index: (femur, tibia, metatarsus)} screen angles in degrees (0 right, 90
                        # down, 180 left, -90 up); segment lengths stay. A raised near leg is drawn over her body.
    tear=0,             # how far down her chest the tears have run this frame (0-3)
    drip=None,          # phase 0..1 of the tears falling from the faces on her abdomen to the floor; None = none
    arms=None,          # None: both palms over her eyes; else dict(near=(elbow, hand), far=(elbow, hand)), torso-local:
                        # the hands leave her face, the empty sockets show, the far arm goes behind her body
    mouth=0,            # her sob: 0 a slit, 1 open, 2 a wail
    wail=0,             # the faces on the abdomen: 0 weeping, 1 mouths open, 2 screaming
    freed=False,        # the lost have left: the faces are empty
    angry=False,        # the faces turn on the hero: a scowl (or the open scream), the tear still running
    wisps=(),           # ghost flames of the lost (abdomen-local points)
    fly=(),             # tears thrown up into the air (head-local points)
    trail=(),           # a smear behind a stabbing leg tip (floor-local polyline)
    ball=None,          # a ball of silk (floor-local centre) held or thrown by the front legs
    thread=None,        # a silk line from the spinnerets to this floor-local point
    alpha=1.0,
)


def mother_pose(**over):
    p = dict(MOTHER_IDLE)
    p.update(over)
    return p


def knee_up(hip, tip, l1, l2):
    """The knee of a spider leg: of the two places a femur l1 and the rest of the leg l2 can meet, the higher one."""
    dx, dy = tip[0] - hip[0], tip[1] - hip[1]
    d = max(1e-6, min(math.hypot(dx, dy), l1 + l2 - 0.01))
    a = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    base = math.atan2(dy, dx)
    ks = [(hip[0] + l1 * math.cos(base + s * a), hip[1] + l1 * math.sin(base + s * a)) for s in (1, -1)]
    return min(ks, key=lambda k: k[1])


def mother_frame(p, W=160, H=104, OX=33, OY=22):
    """One frame of the Mother. Local coordinates are the still sprite's (94 x 82, tips on y 81); the canvas puts
    local (0, 0) at (OX, OY): room for raised arms, a lifted abdomen and legs thrown forward."""
    from boss_sprites import HAIR, SPIDER, SPIDER_FAR, PALE_FAR, PALE_SH
    from act1 import PALE, TEAL_HI, TEAL_MID
    B, A = p["body"], add(p["body"], p["abdomen"])
    T = add(B, p["torso"])
    Hd = add(T, p["head"])
    feet = p["feet"] or [(0, 0)] * 8

    def at(o):
        return lambda x, y: (x + o[0] + OX, y + o[1] + OY)
    b, a, t, h = at(B), at(A), at(T), at(Hd)
    F = lambda x, y: (x + OX, y + OY)      # the floor does not move with her

    def leg(c, rest, off, col, angles=None):
        hip0, knee0, tip0 = rest
        l1, l2 = math.dist(hip0, knee0), math.dist(knee0, tip0)
        hip = b(*hip0)
        if angles:   # a raised leg, set by its joint angles
            fa, ta, ma = (math.radians(v) for v in angles)
            knee = (hip[0] + l1 * math.cos(fa), hip[1] + l1 * math.sin(fa))
            ankle = (knee[0] + 0.72 * l2 * math.cos(ta), knee[1] + 0.72 * l2 * math.sin(ta))
            tip = (ankle[0] + 0.3 * l2 * math.cos(ma), ankle[1] + 0.3 * l2 * math.sin(ma))
        else:
            tip = F(tip0[0] + off[0], tip0[1] + off[1])
            knee = knee_up(hip, tip, l1, l2)
            ankle = (knee[0] + (tip[0] - knee[0]) * 0.8, knee[1] + (tip[1] - knee[1]) * 0.55)
        tube(c, [hip, knee], 2.6, 2, col, 24)
        tube(c, [knee, ankle], 2, 1.4, col, 24)
        tube(c, [ankle, tip], 1.4, 0.6, col, 16)

    def torso(c):   # shoulders, a narrow waist that sinks into the spider, the neck
        c.poly([t(42, 56), t(50, 56), t(51, 47), t(53, 37), t(52, 31), t(40, 31), t(39, 37), t(41, 47)], PALE)
        c.rect(*t(43, 23), *t(48, 32), PALE)

    def hair_back(c):   # long grey hair down her back onto the spider
        c.poly([h(40, 8), h(46, 4), h(53, 8), t(56, 20), t(60, 36), t(57, 34), t(58, 47), t(53, 40), t(51, 49), t(48, 36)], HAIR)

    def fringe(c):   # over the crown and down the near side of the face
        c.poly([h(37, 14), h(39, 7), h(45, 4), h(51, 6), h(54, 12), h(53, 24), h(51, 14), h(46, 9), h(41, 11), h(39, 22), t(36, 31)], HAIR)

    def arm(c, shoulder, elbow, hand, col):   # elbow out to the side, forearm up and in, palm over the eye
        tube(c, [shoulder, elbow], 2.4, 2, col, 16)
        tube(c, [elbow, hand], 2, 1.8, col, 16)
        c.ell(hand[0] - 3, hand[1] - 4, hand[0] + 3, hand[1] + 3, col)

    def faces(d):   # the lost, on her abdomen: black mouths, blue eyes (the user's call)
        MOUTH = hexc("#07050b")
        for fx, fy in FACES:
            x, y = a(fx, fy)
            w = p["wail"]
            if p["freed"]:   # the souls are gone: an empty, faded mask
                d.ellipse([x - 4, y - 5, x + 4, y + 5], fill=hexc("#4a3d63"), outline=hexc("#2c2340"))
                continue
            d.ellipse([x - 4, y - 5, x + 4, y + 5], fill=hexc("#6e5a86"), outline=DARK)
            if p["angry"]:
                d.point([(x - 2, y - 1), (x + 2, y - 1)], fill=TEAL_HI)      # no brows (the user's call)
                d.line([(x - 2, y), (x - 2, y + 2)], fill=TEAL_MID)          # still weeping, as when calm
                if w:
                    d.ellipse([x - 1 - (w > 1), y + 2 - w, x + 1 + (w > 1), y + 3 + (w > 0)], fill=MOUTH)
                else:                                                         # a scowl, corners down
                    d.line([(x - 1, y + 2), (x + 1, y + 2)], fill=MOUTH)
                    d.point([(x - 2, y + 3), (x + 2, y + 3)], fill=MOUTH)
                continue
            d.point([(x - 2, y - 1), (x + 2, y - 1)], fill=TEAL_HI)
            d.line([(x - 2, y), (x - 2, y + 2)], fill=TEAL_MID)
            d.ellipse([x - 1 - (w > 1), y + 2 - w, x + 1 + (w > 1), y + 3 + (w > 0)], fill=MOUTH)

    def folium(d):   # a spider's abdomen pattern: a ring of pale chevrons just inside its edge
        (x0, y0), (x1, y1) = ABDOMEN_BOX
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - 4, (y1 - y0) / 2 - 4
        for k in range(22):
            ang = k * math.tau / 22
            x, y = cx + rx * math.cos(ang), cy + ry * math.sin(ang)
            tx, ty = -math.sin(ang), math.cos(ang)   # along the edge
            d.line([a(x - tx * 1.5 - math.cos(ang), y - ty * 1.5 - math.sin(ang)), a(x, y),
                    a(x + tx * 1.5 - math.cos(ang), y + ty * 1.5 - math.sin(ang))], fill=hexc("#b88aa4"))

    def drips(d):
        # Tears of the lost: a bead swells on a face's chin, stretches, falls and splashes on the floor. Two faces,
        # half a cycle apart. The faces are on the near side of the abdomen, so the falling drop passes in front of
        # the near legs (drawn after them).
        if p["drip"] is None:
            return
        for (fx, fy), shift in ((FACES[2], 0.0), (FACES[1], 0.5)):
            f = (p["drip"] + shift) % 1.0
            x, chin = a(fx - 1, fy + 6)
            floor = F(0, 81)[1]
            if f < 0.25:
                d.point((x, chin), fill=TEAL_HI)
            elif f < 0.5:
                d.line([(x, chin), (x, chin + 1)], fill=TEAL_HI)
            elif f < 0.75:
                y = chin + (floor - chin) * (0.4 + 0.5 * (f - 0.5) / 0.25)
                d.line([(x, y - 1), (x, y + 1)], fill=TEAL_HI)
            else:
                d.point([(x - 2, floor - 1), (x + 2, floor - 1)], fill=TEAL_MID)
                d.line([(x - 1, floor), (x + 1, floor)], fill=TEAL_HI)

    def effects_back(d):   # behind the near legs: the smear of a stab
        if p["trail"]:
            hi, mid, _ = RAMPS[SMEAR]
            pts = [F(*q) for q in p["trail"]]
            d.line(pts, fill=mid, width=3)
            d.line(pts, fill=hi, width=1)

    def thread(d):   # silk from the spinnerets, under her body to the front legs: behind everything
        if p["thread"]:
            d.line([a(46, 52), F(*p["thread"])], fill=hexc("#d8d4e4"))   # the spinnerets, behind her

    def ball(c):   # the silk ball, in front of the legs that hold it
        x, y = F(*p["ball"])
        c.ell(x - 3, y - 3, x + 3, y + 3, ramp("#ecebf4", "#bdb8cc", "#7f7896"))

    def airborne(d):   # over everything: tears thrown up, the lost leaving as little flames
        for x, y in p["fly"]:
            q = h(x, y)
            d.line([q, (q[0], q[1] + 1)], fill=TEAL_HI)
        for x, y in p["wisps"]:
            x, y = a(*WISP_FROM(x, y))
            sway = 1 if (int(y) // 4) % 2 else 0
            d.polygon([(x - 2, y + 2), (x + sway, y - 5), (x + 2, y + 2), (x, y + 4)], fill=GHOST)
            d.line([(x, y - 1), (x, y + 2)], fill=GHOST_HI)

    def chitin_marks(d):
        for x, y in ((40, 60), (48, 62), (56, 59)):
            d.point(b(x, y), fill=TEAL_MID)

    def mouth(d):   # a sob under the hands; open, or a wail
        m = p["mouth"]
        d.rectangle([*h(45, 24 - (1 if m == 2 else 0)), *h(46, 25 + m)], fill=DARK)

    open_ = p["arms"] is not None

    def eyes(d):   # what the hands hid: two empty sockets, tear tracks down the cheeks
        if not open_:
            return
        for x in (42, 48):
            d.rectangle([*h(x, 15), *h(x + 1, 17)], fill=DARK)
            d.line([h(x, 18), h(x, 22)], fill=TEAL_HI)

    def hand_marks(d):   # fingers when the palms cover the eyes
        if not open_:
            for x in (40, 42):
                d.line([h(x, 15), h(x, 19)], fill=PALE_SH)
            d.line([h(49, 15), h(49, 19)], fill=hexc("#5e4a5e"))

    def tears(d):   # down her chin and chest: marks of her body, so her arms cover them (the user's catch)
        k = p["tear"]
        d.line([h(43, 22), t(42, 27 + k)], fill=TEAL_HI)
        d.line([h(48, 22), t(49, 28 + k)], fill=TEAL_HI)
        for x, y in ((41, 36), (50, 37), (45, 40)):
            d.point(t(x, y + k), fill=TEAL_MID)

    if open_:
        (ne, nh), (fe, fh) = p["arms"]["near"], p["arms"]["far"]
        near_arm = lambda c: arm(c, t(41, 33), t(*ne), t(*nh), PALE)
        far_arm = lambda c: arm(c, t(51, 33), t(*fe), t(*fh), PALE_FAR)
    else:
        near_arm = lambda c: arm(c, t(41, 33), t(33, 31), h(42, 18), PALE)
        far_arm = lambda c: arm(c, t(51, 33), t(59, 31), h(50, 18), PALE_FAR)
    lift = p["lift"]
    parts = [("raw", thread),
             lambda c: c.ell(*a(*ABDOMEN_BOX[0]), *a(*ABDOMEN_BOX[1]), ABDOMEN_COL), ("raw", folium), ("raw", faces),   # behind her, behind every leg
             lambda c: [leg(c, r, feet[i], SPIDER_FAR, lift.get(i)) for i, r in enumerate(MOTHER_FAR)],
             hair_back,
             lambda c: c.ell(*b(30, 46), *b(62, 66), SPIDER), ("raw", effects_back),
             lambda c: [leg(c, r, feet[4 + i], SPIDER) for i, r in enumerate(MOTHER_NEAR) if 4 + i not in lift],
             ("raw", drips)]
    if p["ball"]:
        parts.append(ball)
    parts += [torso,
              lambda c: c.ell(*b(37, 50), *b(55, 58), SPIDER), ("raw", chitin_marks),   # chitin closes round her waist
              lambda c: c.ell(*h(38, 9), *h(52, 26), PALE), ("raw", mouth), ("raw", eyes), ("raw", tears),
              fringe]
    # The far arm is always in front of her head, hands on her face or not: moving it behind her body when the hands
    # leave the face made it jump behind her head in one frame (the user's catch on Embrace of Sorrow).
    # With the hands off her face the darker arm goes over the light one (the user's call on the Embrace's hug).
    parts += [near_arm, far_arm, ("raw", hand_marks)] if open_ else [far_arm, near_arm, ("raw", hand_marks)]
    for i in sorted(k for k in lift if k >= 4):   # a raised near leg: the spider's flank is nearer than the woman
        parts.append(lambda c, i=i: leg(c, MOTHER_NEAR[i - 4], (0, 0), SPIDER, lift[i]))
    parts.append(("raw", airborne))
    img = build(W, H, parts)
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def mother_still():
    """The still sprite (Mobs/mother_of_murmurs.png): idle frame 0."""
    return trim(mother_frame(mother_pose()))


def mother_idle():
    """Weeping: a sob lifts her shoulders, the head follows a frame later, the tears run on down her chest; the
    abdomen breathes. The spider's legs stand still."""
    P = mother_pose
    return [(P(drip=0.0), 300),
            (P(torso=(0, -1), tear=1, drip=0.25), 260),
            (P(torso=(0, -1), head=(0, -1), abdomen=(0, -1), tear=2, drip=0.5), 300),
            (P(head=(0, -1), tear=3, drip=0.75), 260)]


def mother_walk():
    """Spider gait: two sets of four legs step in turn (near I and III with far II and IV, then the others). The
    planted tips slide back under her (the game moves the boss); a stepping tip lifts and swings forward. The body
    hardly moves, the knees do the work; the woman sways 1 px."""
    dx = [-3, 0, 3, 1.5, -1, -3]          # tip x from rest: planted -3 .. +3, then swung forward
    lift = [0, 0, 0, 2, 3, 1]
    A = (4, 1, 6, 3)                        # indices in (far I-IV, near I-IV): near I, near III, far II, far IV
    frames = []
    for k in range(6):
        feet = []
        for i in range(8):
            j = k if i in A else (k + 3) % 6
            feet.append((dx[j], -lift[j]))
        frames.append((mother_pose(feet=feet, torso=(0, -1 if k in (1, 4) else 0), tear=k % 4,
                                  drip=k / 6), 110 if k in (0, 3) else 100))
    return frames


def legs(n1=(0, 0), f1=(0, 0)):
    """Tip offsets with the front pair moved: n1 = near I, f1 = far I (the others stay planted)."""
    return [f1, (0, 0), (0, 0), (0, 0), n1, (0, 0), (0, 0), (0, 0)]


def lifted_tip(i, angles, body=(0, 0)):
    """Where the tip of raised leg i ends up (local floor coordinates), for the silk ball and the smear trails."""
    hip0, knee0, tip0 = (MOTHER_FAR + MOTHER_NEAR)[i]
    l1, l2 = math.dist(hip0, knee0), math.dist(knee0, tip0)
    fa, ta, ma = (math.radians(v) for v in angles)
    x, y = hip0[0] + body[0], hip0[1] + body[1]
    x, y = x + l1 * math.cos(fa), y + l1 * math.sin(fa)
    x, y = x + 0.72 * l2 * math.cos(ta), y + 0.72 * l2 * math.sin(ta)
    return (x + 0.3 * l2 * math.cos(ma), y + 0.3 * l2 * math.sin(ma))


def arc(a, b, bulge=4, n=4):
    """A curved smear from a to b, bowed out to the front (left)."""
    return [(a[0] + (b[0] - a[0]) * k / n - bulge * math.sin(math.pi * k / n), a[1] + (b[1] - a[1]) * k / n)
            for k in range(n + 1)]


RAISE_N = (-120, 170, 130)     # near front leg reared: femur up and forward, knee high, tibia forward, tip hooked down
RAISE_F = (-110, 180, 140)     # far front leg reared
HALF_N = (-150, 150, 110)      # half raised (the first frame of a rear)
HALF_F = (-145, 155, 115)


# The moves (Docs/BossAttacks.md, BossMoves.cs): each docstring names its hold frames (Holds in BossAnimator.cs).

def mother_death():
    """Death, 4.4 s: the blow throws her back and the faces scream; her legs buckle outward and the spider sinks to
    the floor; she lowers her hands at last, her head bows; the lost leave the faces as little flames and the faces
    go empty; it all fades with the legs still splayed (the user dropped the leg curl). The last frame is empty."""
    P = mother_pose
    splay1 = [(-2, 0), (-1, 0), (1, 0), (2, 0), (-3, 0), (-2, 0), (2, 0), (3, 0)]
    splay2 = [(-6, 0), (-3, 0), (3, 0), (6, 0), (-8, 0), (-5, 0), (5, 0), (8, 0)]
    flat = [(-9, 0), (-5, 0), (5, 0), (9, 0), (-12, 0), (-7, 0), (7, 0), (12, 0)]
    # Limp arms: elbows out past her sides (or the arms melt into her body), hands in her lap.
    limp = dict(near=((33, 41), (41, 50)), far=((58, 41), (51, 50)))
    down = dict(body=(0, 12), torso=(-1, 1), head=(-1, 3), arms=limp, mouth=1)
    wisps = [[(68, 22), (82, 22), (75, 33)], [(67, 15), (83, 14), (75, 26)], [(68, 7), (82, 6), (76, 18)],
             [(66, -1), (84, -3), (75, 9)], [(67, -10), (83, -12), (76, 0)], [(68, -20), (82, -22), (75, -10)]]
    return [(P(body=(2, -1), torso=(2, -1), head=(1, 0), mouth=2, wail=2), 200),
            (P(body=(0, 3), torso=(1, 0), mouth=2, wail=2, feet=splay1), 300),
            (P(body=(0, 7), torso=(0, 1), head=(0, 1), mouth=1, wail=1, feet=splay2,
               arms=dict(near=((34, 32), (38, 26)), far=((58, 32), (54, 26)))), 300),
            (P(feet=flat, **down), 800),
            (P(feet=flat, wisps=wisps[0], **down), 250),
            (P(feet=flat, wisps=wisps[1], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[2], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[3], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[4], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[5], freed=True, **down), 250),
            (P(feet=flat, freed=True, alpha=0.66, **down), 350),
            (P(feet=flat, freed=True, alpha=0.33, **down), 350),
            (P(feet=flat, freed=True, alpha=0.12, **down), 350),
            (P(feet=flat, freed=True, alpha=0.0, **down), 250)]


def rage(frames):
    """The faces on her abdomen are angry from the wind-up to the recovery; the first and last frames stay calm so
    the attack starts from idle and goes back to it."""
    return [(dict(p, angry=0 < i < len(frames) - 1), ms) for i, (p, ms) in enumerate(frames)]


def mother_strike():
    """Her plain blow: the near front leg rears, knee high, and stabs down into the floor in front of her.
    Hold: frame 2."""
    P = mother_pose
    hold = lifted_tip(4, RAISE_N, (3, -2))
    return [(P(), 120),
            (P(body=(2, -1), lift={4: HALF_N}), 220),
            (P(body=(3, -2), torso=(1, 0), lift={4: RAISE_N}), 160),
            (P(body=(-1, 0), feet=legs(n1=(-8, -12)), trail=arc(hold, (-5, 69))), 60),
            (P(body=(-3, 1), torso=(-1, 0), feet=legs(n1=(-12, 0))), 190),
            (P(body=(-3, 1), torso=(-1, 0), feet=legs(n1=(-13, 0))), 120),
            (P(body=(-1, 0), feet=legs(n1=(-5, -4))), 110),
            (P(body=(1, 0)), 100)]


def mother_flurry():
    """Leg Flurry: both front legs rear, the near one stabs, rears again, then the far one stabs.
    Holds: frame 2 (before the first blow), frame 6 (before the second)."""
    P = mother_pose
    hn = lifted_tip(4, RAISE_N, (3, -2))
    hf = lifted_tip(0, RAISE_F, (2, -2))
    return [(P(), 100),
            (P(body=(2, -1), lift={4: HALF_N, 0: HALF_F}), 160),
            (P(body=(3, -2), lift={4: RAISE_N, 0: RAISE_F}), 200),
            (P(body=(0, -1), feet=legs(n1=(-8, -12)), lift={0: RAISE_F}, trail=arc(hn, (-5, 69))), 60),
            (P(body=(-2, 0), feet=legs(n1=(-12, 0)), lift={0: RAISE_F}), 180),
            (P(body=(1, -1), lift={4: HALF_N, 0: RAISE_F}), 150),
            (P(body=(2, -2), lift={4: RAISE_N, 0: RAISE_F}), 200),
            (P(body=(-1, -1), feet=legs(f1=(-8, -12)), lift={4: HALF_N}, trail=arc(hf, (5, 69))), 60),
            (P(body=(-3, 1), torso=(-1, 0), feet=legs((2, -6), (-12, 0))), 180),
            (P(body=(-1, 0), feet=legs((-2, -3), (-4, -3))), 120),
            (P(body=(1, 0)), 100)]


def mother_rain():
    """Weeping Rain: she throws her head back and wails at the sky, her tears flying up (they come down on the
    marks as the strikes). Hold: frames 2-3, loop."""
    P = mother_pose
    up = dict(torso=(1, -2), head=(2, -2), mouth=2)
    return [(P(), 100),
            (P(torso=(1, -1), head=(1, -1), mouth=1), 160),
            (P(fly=[(44, 2), (48, 0)], **up), 260),
            (P(fly=[(43, -2), (49, -4), (46, 0)], **up), 260),
            (P(torso=(0, -3), head=(1, -3), mouth=2, fly=[(40, -6), (45, -9), (50, -7), (47, -3)]), 60),
            (P(body=(0, 1), torso=(0, -3), head=(1, -4), mouth=2,
               fly=[(36, -12), (41, -16), (46, -18), (51, -15), (56, -11), (44, -8), (49, -9)]), 200),
            (P(torso=(0, -1), head=(0, -1), mouth=1, fly=[(33, -20), (40, -24), (47, -26), (54, -23), (60, -18)]), 160),
            (P(torso=(0, -1)), 120),
            (P(torso=(0, 1)), 100)]


def mother_snare():
    """Silk Snare: the abdomen rises and spins, the front legs rear with a ball of silk between their tips, then
    throw it down along the floor at the hero. Hold: frame 2."""
    P = mother_pose
    up = {4: (-125, 165, 100), 0: (-115, 172, 105)}
    half = {4: HALF_N, 0: HALF_F}
    b2 = lifted_tip(4, up[4], (2, 1))
    b1 = lifted_tip(4, half[4], (1, 1))
    return [(P(), 100),
            (P(body=(1, 1), abdomen=(2, -4), lift=half, thread=b1), 160),
            (P(body=(2, 1), abdomen=(3, -6), lift=up, ball=(b2[0], b2[1] + 2), thread=b2), 260),
            (P(body=(-1, 1), abdomen=(2, -4), feet=legs((-8, -12), (-10, -12)), ball=(-6, 66), thread=(-6, 66),
               trail=arc(b2, (-6, 66))), 60),
            (P(body=(-3, 2), abdomen=(1, -2), feet=legs((-10, 0), (-12, -2)), ball=(-4, 77), thread=(-4, 77)), 180),
            (P(body=(-3, 2), abdomen=(1, -2), feet=legs((-10, 0), (-12, 0))), 120),
            (P(body=(-1, 1), abdomen=(1, -1), feet=legs((-3, -3), (-3, -3))), 110),
            (P(body=(1, 0)), 100)]


def mother_embrace():
    """Embrace of Sorrow: for once her hands leave her face - the sockets are empty - she opens her arms wide, lunges
    and closes them on the hero, then covers her eyes again. Hold: frames 2-3, loop."""
    P = mother_pose
    wide = dict(near=((30, 24), (22, 14)), far=((62, 24), (70, 14)))
    wider = dict(near=((29, 23), (21, 12)), far=((63, 23), (71, 12)))
    return [(P(), 100),
            (P(arms=dict(near=((33, 30), (38, 24)), far=((59, 30), (54, 24))), mouth=1), 160),
            (P(body=(1, -1), torso=(1, -1), arms=wide, mouth=2), 300),
            (P(body=(1, -1), torso=(1, -2), arms=wider, mouth=2), 300),
            (P(body=(-3, 0), torso=(-2, 0), arms=dict(near=((28, 30), (18, 30)), far=((58, 28), (30, 26))), mouth=2), 60),
            (P(body=(-4, 1), torso=(-3, 1), arms=dict(near=((27, 34), (16, 36)), far=((50, 26), (22, 30))), mouth=2), 200),
            (P(body=(-4, 1), torso=(-3, 2), arms=dict(near=((28, 35), (20, 38)), far=((50, 27), (24, 33))), mouth=1), 160),
            (P(body=(-1, 0)), 140),
            (P(body=(1, 0)), 100)]


def mother_call():
    """Call the Lost: she lifts her hands to the sky, the faces on her abdomen scream and the lost rise out of them
    as little flames (the game brings them in as despair wisps). Hold: frames 2-4, loop."""
    P = mother_pose
    half = dict(near=((32, 26), (34, 16)), far=((60, 26), (58, 16)))
    up = dict(near=((33, 20), (35, 4)), far=((59, 20), (57, 4)))
    return [(P(), 100),
            (P(arms=half, mouth=1, wail=1), 150),
            (P(arms=up, mouth=2, wail=2, wisps=[(68, 24), (82, 24)]), 220),
            (P(arms=up, mouth=2, wail=2, wisps=[(68, 18), (82, 18), (75, 30)]), 220),
            (P(arms=up, mouth=2, wail=1, wisps=[(68, 12), (82, 12), (75, 24)]), 220),
            (P(arms=up, torso=(0, -1), mouth=2, wail=2, wisps=[(64, 0), (86, -2), (75, 8)]), 140),
            (P(arms=half, mouth=1, wisps=[(60, -12), (90, -14)]), 120),
            (P(), 100)]


MOTHER = ("MotherOfMurmurs", "mother_of_murmurs", mother_frame,
          {"idle": mother_idle, "walk": mother_walk, "death": mother_death,
           # every attack: the faces on her abdomen turn angry (rage)
           **{name: (lambda f=f: rage(f())) for name, f in (
               ("strike", mother_strike), ("flurry", mother_flurry), ("rain", mother_rain), ("snare", mother_snare),
               ("embrace", mother_embrace), ("call", mother_call))}})


# ---------------------------------------------------------------- Grave Gnawer (1-1), posable

# A blind pale grub as long as a cart, fat on what the kingdom throws into the pit. Side view, facing left.
# Segments from the head (0) to the tail (8): centre x, half width, half height, bottom y (local, floor at y 55).
# The three thoracic segments (1-3) stand a little off the floor on three pairs of short legs; the abdomen drags.
GNAW_SEGS = [(16, 12, 13, 46), (29, 9, 14, 46), (40, 9, 16, 47), (50, 10, 18, 49), (59, 10, 18, 53),
             (70, 10, 17, 54), (80, 9, 14, 54), (89, 8, 11, 54), (96, 6, 8, 54)]
GNAW_LEGS = [1, 2, 3]            # segments that carry a pair of legs
GNAW_LEG = (6, 7)                # femur, tibia
GNAW_FLOOR = 55

GNAWER_IDLE = dict(
    segs=None,     # per segment (dx, dy, dw, dh): shift and swelling, None = rest
    feet=None,     # six leg tips (near 1-3, far 1-3): (dx, lift) from rest
    maw=0.0,       # 0 closed ring, 1 wide open
    glow=1.0,      # the violet light in the throat
    sink=0,        # px below the floor (burrowing): everything under the floor line is cut off
    bones=None,    # spat bones in the air: (x, y, angle) local
    dirt=None,     # clods of earth: (x, y) local
    trail=None,    # a swing trail behind the head: polyline, local (not used: a neon line read as a stray beam)
    ghost=None,    # smear: where the head was on its way into the blow, as head offsets (dx, dy); drawn as the head
                   # itself stretched along the path, in its own pale colour
    suck=None,     # dust drawn into the maw: phase 0..1, None = none
    motes=None,    # the abyss light leaving her (death): violet motes (x, y) local
    smear="lines", # how `ghost` is shown (the user picked speed lines): "body" the head stretched, "none", "lines" speed lines, "echo" faded copies
    alpha=1.0,
)

# How much each segment follows the head when the front half rears, lunges or squashes (head 1 .. tail 0).
GNAW_FOLLOW = [1.0, 0.85, 0.65, 0.45, 0.25, 0.1, 0.0, 0.0, 0.0]


def gnaw_shape(rear=0, back=0, lunge=0, squash=0, swell=None, sag=None):
    """Segment offsets for a pose: rear = px the head rises (the thorax follows less and less), back = px the front
    pulls back (+) before a blow, lunge = px it throws forward (-), squash = px the front is flattened on impact,
    swell = {segment: px} a bulge (a bone coming up the throat, a swallow), sag = {segment: px} lost height only
    (an emptied skin going slack: shrinking the length too broke the tail into separate beads)."""
    segs = []
    for i, f in enumerate(GNAW_FOLLOW):
        up = rear * f * (1.15 - 0.15 * f)
        w = (swell or {}).get(i, 0)
        h = round((sag or {}).get(i, 0))
        segs.append((round(back * f + lunge * f), -round(up) + round(squash * f), w + round(squash * f * 0.6),
                     w - round(squash * f) - h))
    return segs


def gnawer_pose(**over):
    p = dict(GNAWER_IDLE)
    p.update(over)
    return p


def gnawer_frame(p, W=150, H=72, OX=38, OY=16):
    """One frame of the Gnawer. Layers: far legs (a step darker) - segments from the tail to the head, each with the
    junk stuck in it and its spots - the maw on the head's front - near legs."""
    from boss_concepts import maw as _unused  # noqa: F401  (the still sprite's round maw, redrawn here in profile)
    from act1 import PALE, VIOLET
    from world import GLOW_HI, VIO
    from boss_sprites import PALE_SH
    LEGC = ramp("#7a6896", "#54456f", "#362b50")    # chitin legs, a little lighter than the abyss flesh
    LEGF = VIO                                        # the far side, a step into shadow
    segs = p["segs"] or [(0, 0, 0, 0)] * len(GNAW_SEGS)
    feet = p["feet"] or [(0, 0)] * 6
    L = lambda x, y: (x + OX, y + OY)

    def seg_box(i):
        cx, rx, ry, bot = GNAW_SEGS[i]
        dx, dy, dw, dh = segs[i]
        rx, ry = rx + dw, ry + dh
        cx, bot = cx + dx, bot + dy + p["sink"]
        return cx - rx, bot - 2 * ry, cx + rx, bot

    def seg(i):
        def draw(t):
            x0, y0, x1, y1 = seg_box(i)
            t.ell(*L(x0, y0), *L(x1, y1), PALE)
        return draw

    def leg_tip(k):
        i = GNAW_LEGS[k % 3]
        cx, _, _, _ = GNAW_SEGS[i]
        dx, lift = feet[k]
        follow = segs[i][0] if abs(segs[i][0]) > 2 else 0   # a lunge or pull-back: the legs step along with it
        return L(cx - 4 + dx + follow + (2 if k >= 3 else 0), GNAW_FLOOR - lift)

    def leg(k, col):
        def draw(t):
            i = GNAW_LEGS[k % 3]
            x0, y0, x1, y1 = seg_box(i)
            hip = L((x0 + x1) / 2 + (2 if k >= 3 else 0), y1 - 3)
            tip = leg_tip(k)
            if tip[1] - hip[1] > sum(GNAW_LEG) - 1:      # reared off the floor: the legs hang, folded forward
                tip = (hip[0] - 4, hip[1] + 9)
            knee = knee_up(hip, tip, *GNAW_LEG)
            tube(t, [hip, knee], 1.5, 1.1, col, 16)
            tube(t, [knee, tip], 1.0, 0.5, col, 16)
        return draw

    def junk(i):
        # what it swallowed and could not digest, stuck in its back: an iron cage staple, a thigh bone, a rib
        x0, y0, x1, y1 = seg_box(i)
        cx = (x0 + x1) / 2
        if i == 3:
            return lambda t: (t.rect(*L(cx - 4, y0 - 11), *L(cx - 3, y0 + 3), IRON),
                              t.rect(*L(cx + 2, y0 - 11), *L(cx + 3, y0 + 3), IRON),
                              t.rect(*L(cx - 4, y0 - 12), *L(cx + 3, y0 - 11), IRON))
        if i == 5:
            return lambda t: (t.line([L(cx - 2, y0 + 3), L(cx + 2, y0 - 10)], BONE, 2),
                              t.ell(*L(cx, y0 - 13), *L(cx + 5, y0 - 8), BONE))
        if i == 6:
            return lambda t: t.line([L(cx - 1, y0 + 3), L(cx + 4, y0 - 7)], BONE, 2)
        return None

    def spots(i):
        x0, y0, x1, y1 = seg_box(i)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        pts = {2: [(1, -3)], 3: [(-2, 4)], 4: [(1, -4), (-3, 6)], 5: [(2, 3)], 6: [(-1, -2)], 7: [(1, 2)]}.get(i, [])
        return lambda d: [d.point(L(cx + a, cy + b), fill=VIOLET) for a, b in pts]

    def mouth(d):
        # the round lamprey mouth on the front of the head, seen from the side: a narrow upright oval of teeth
        x0, y0, x1, y1 = seg_box(0)
        cy = (y0 + y1) / 2 + 1
        rx, ry = 3 + 2 * p["maw"], 8 + 2 * p["maw"]
        cx = x0 + rx - 1
        d.ellipse([*L(cx - rx, cy - ry), *L(cx + rx, cy + ry)], fill=DARK)
        for k in range(12):
            a = k * math.tau / 12
            ox, oy = cx + math.cos(a) * (rx - 0.5), cy + math.sin(a) * (ry - 1)
            ix, iy = cx + math.cos(a) * max(0.5, rx - 2.5), cy + math.sin(a) * (ry - 4)
            d.line([L(ox, oy), L(ix, iy)], fill=BONE)
        if p["glow"] > 0:
            g = 1 + p["maw"]
            d.ellipse([*L(cx - g, cy - 2 - g), *L(cx + g, cy + 2 + g)], fill=VIOLET)
            if p["glow"] >= 1:
                d.point(L(cx - 1, cy - 2), fill=GLOW_HI)

    def body(t):
        # one soft volume: the segments from the first thoracic one to the tail, so it shades and outlines as one
        for i in range(1, len(GNAW_SEGS)):
            x0, y0, x1, y1 = seg_box(i)
            t.ell(*L(x0, y0), *L(x1, y1), PALE)

    def folds(d):
        # the creases between segments: a dark line where the next segment tucks under, a light one on its lip
        for i in range(1, len(GNAW_SEGS) - 1):
            a, b = seg_box(i), seg_box(i + 1)
            x = (a[2] + b[0]) / 2 + 1
            top, bot = max(a[1], b[1]) + 3, min(a[3], b[3]) - 2
            if bot - top < 4:
                continue
            d.line([L(x, top), L(x - 1, bot)], fill=PALE_SH)
            d.line([L(x + 1, top + 1), L(x, bot - 1)], fill=PALE[0])

    parts = [leg(k, LEGF) for k in (3, 4, 5)]
    style = p["smear"] if p["ghost"] else "none"
    if style == "lines":   # under the body: they show only in the empty air the head came through
        def lines(d):
            # three straight speed lines behind the head, along the way it came, in the shadow tone of its own skin
            x0, y0, x1, y1 = seg_box(0)
            gx, gy = p["ghost"][0]
            n = math.hypot(gx, gy) or 1
            ux, uy = gx / n, gy / n
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if abs(uy) > abs(ux):      # a blow from above: the lines stand in the air over the head
                for off, ln in ((-7, 14), (0, 20), (7, 12)):
                    sx, sy = cx + ux * 12 - uy * off, cy + uy * 12 + ux * off
                    d.line([L(sx, sy), L(sx + ux * ln, sy + uy * ln)], fill=PALE_SH, width=1)
            else:                      # a lunge along the floor: the body is behind the head, so they run over its back
                for k, (dx0, ln) in enumerate(((2, 14), (6, 20), (3, 12))):
                    sx, sy = x0 + 6 + dx0, y0 - 2 - 3 * k
                    d.line([L(sx, sy), L(sx + ux * ln, sy + uy * ln * 0.5)], fill=PALE_SH, width=1)
        parts.append(("raw", lines))
    parts += [body, ("raw", folds)]
    for i in range(1, len(GNAW_SEGS)):
        parts.append(("raw", spots(i)))
    for i in (6, 5, 3):
        parts.append(junk(i))
    if style == "body":
        def smear(t):
            x0, y0, x1, y1 = seg_box(0)
            for gx, gy in p["ghost"]:
                t.ell(*L(x0 + gx + 2, y0 + gy + 2), *L(x1 + gx - 2, y1 + gy - 2), PALE)
        parts.append(smear)
    parts += [seg(0), ("raw", mouth)]

    def effects(d):
        SM = RAMPS[ramp("#efe2ff", "#b46bff", "#6e3aa8")]   # ramp() gives the mid colour; the shades are in RAMPS
        if p["trail"]:
            pts = [L(*q) for q in p["trail"]]
            d.line(pts, fill=SM[2], width=5)
            d.line(pts, fill=SM[1], width=3)
            d.line(pts, fill=SM[0], width=1)
        BN = RAMPS[BONE]
        for x, y, a in p["bones"] or []:
            # a gnawed thigh bone: a shaft with a knob at each end, outlined so it reads against the dark
            dx, dy = 3.5 * math.cos(math.radians(a)), 3.5 * math.sin(math.radians(a))
            ends = (L(x - dx, y - dy), L(x + dx, y + dy))
            d.line(ends, fill=OUT, width=3)
            for q in ends:
                d.ellipse([q[0] - 1.5, q[1] - 1.5, q[0] + 1.5, q[1] + 1.5], fill=OUT)
            d.line(ends, fill=BN[1], width=1)
            for q in ends:
                d.rectangle([q[0] - 1, q[1] - 1, q[0], q[1]], fill=BN[0])
        for x, y in p["motes"] or []:
            d.rectangle([L(x, y), L(x + 1, y + 1)], fill=VIOLET)
            d.point(L(x, y), fill=GLOW_HI)
        for x, y in p["dirt"] or []:
            d.rectangle([L(x - 1, y - 1), L(x + 1, y + 1)], fill=hexc("#3e3028"))
            d.rectangle([L(x - 1, y - 1), L(x, y)], fill=hexc("#6e5848"))
            d.point(L(x - 1, y - 1), fill=hexc("#9a8270"))
        if p["suck"] is not None:
            x0, y0, x1, y1 = seg_box(0)
            mx, my = x0 + 2, (y0 + y1) / 2 + 1
            for j, (sx, sy) in enumerate(((-30, -8), (-34, 6), (-26, 14), (-38, -2), (-22, -14), (-40, 10), (-18, 4))):
                f = (p["suck"] + j * 0.37) % 1.0
                a, b = L(mx + sx * (1 - f), my + sy * (1 - f)), L(mx + sx * (1 - f) * 0.8, my + sy * (1 - f) * 0.8)
                d.line([a, b], fill=hexc("#8a8290"), width=1)          # a streak of grit pulled toward the maw
                d.point(b, fill=hexc("#cbbf9f"))

    parts.append(("raw", effects))
    parts += [leg(k, LEGC) for k in (0, 1, 2)]
    img = build(W, H, parts)
    if style == "echo":
        # faded copies of the head on its way into the blow, fainter the further back, under the whole body
        back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gs = p["ghost"]
        for j, (gx, gy) in enumerate(gs):
            x0, y0, x1, y1 = seg_box(0)
            one = build(W, H, [lambda t, gx=gx, gy=gy: t.ell(*L(x0 + gx, y0 + gy), *L(x1 + gx, y1 + gy), PALE)])
            a = 0.25 + 0.3 * (j + 1) / len(gs)
            one.putalpha(one.getchannel("A").point(lambda v, a=a: int(v * a)))
            back.alpha_composite(one)
        back.alpha_composite(img)
        img = back
    if p["sink"]:
        floor = OY + GNAW_FLOOR
        img.paste((0, 0, 0, 0), (0, floor + 1, W, H))
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def gnawer_still():
    """The still sprite (Mobs/grave_gnawer.png): idle frame 0."""
    return trim(gnawer_frame(gnawer_pose()))


def gnawer_idle():
    """Breathing: a slow swell runs from the tail to the head, the throat light pulses, the legs stay planted."""
    P = gnawer_pose
    n = len(GNAW_SEGS)
    frames = []
    for k in range(4):
        segs = []
        for i in range(n):
            w = math.sin(math.tau * (k / 4 + (n - 1 - i) / n))
            segs.append((0, 0, 0, round(max(0.0, w))))
        frames.append((P(segs=segs, glow=1.0 if k in (1, 2) else 0.5), 300 if k in (0, 2) else 260))
    return frames


def gnawer_walk():
    """Crawl: a wave of contraction runs from the tail to the head (a segment bunches up, rises and swells as it
    passes, then stretches forward), and the three pairs of legs step in two tripods (near I and III with far II,
    then the others). Planted tips slide back under her at the game's speed."""
    P = gnawer_pose
    n = len(GNAW_SEGS)
    dx = [-3, 0, 3, 1.5, -1, -3]
    lift = [0, 0, 0, 2, 3, 1]
    A = (0, 2, 4)                       # near I, near III, far II
    frames = []
    for k in range(6):
        segs = []
        for i in range(n):
            ph = math.tau * (k / 6 - (n - 1 - i) / n)
            hump = max(0.0, math.cos(ph))
            segs.append((round(-1.5 * math.sin(ph)), -round(2 * hump), 0, round(hump)))
        feet = [(dx[k if j in A else (k + 3) % 6], lift[k if j in A else (k + 3) % 6]) for j in range(6)]
        frames.append((P(segs=segs, feet=feet), 100))
    return frames


def gnawer_strike():
    """Her plain bite: the front half rears and pulls back, the maw opening; she throws the head forward along the
    floor and the ring of teeth snaps shut. Hold: frame 2."""
    P, S = gnawer_pose, gnaw_shape
    return [(P(), 120),
            (P(segs=S(rear=7, back=4), maw=0.3), 200),
            (P(segs=S(rear=12, back=6), maw=0.8), 200),
            (P(segs=S(rear=1, lunge=-9), maw=1.0, ghost=[(13, -10), (9, -6), (5, -3)]), 60),
            (P(segs=S(lunge=-10, squash=1), maw=0.0), 180),
            (P(segs=S(lunge=-8)), 120),
            (P(segs=S(lunge=-3)), 110),
            (P(segs=S(back=1)), 100)]


def gnawer_spit():
    """Bone Spit: she rears, a bulge of bones works up her throat into the head, and she retches them up with the
    maw wide. Hold: frames 2-3, loop. The bones themselves are not in the frames: the game throws them as objects
    (fx/bone.png) in an arc from her maw to the marks, and they hurt only where they land."""
    P, S = gnawer_pose, gnaw_shape
    spit = high = None
    return [(P(), 100),
            (P(segs=S(rear=14, back=3), maw=0.3), 160),
            (P(segs=S(rear=20, back=4, swell={2: 2, 3: 1}), maw=0.4), 260),
            (P(segs=S(rear=21, back=4, swell={0: 1, 1: 2}), maw=0.5), 260),
            (P(segs=S(rear=18, lunge=-2), maw=1.0, bones=spit), 60),
            (P(segs=S(rear=16, lunge=-1), maw=0.7, bones=high), 200),
            (P(segs=S(rear=6), maw=0.2), 160),
            (P(segs=S(rear=1)), 100)]


def gnawer_burrow():
    """Burrow, the dive: she rears, then drives her head into the floor and pours in after it, clods flying.
    Hold: frame 2 (reared). The game hides her when the frames end; she comes up again with 'emerge'."""
    P, S = gnawer_pose, gnaw_shape
    clods = [(4, 50), (-2, 46), (10, 44), (16, 49)]
    return [(P(), 80),
            (P(segs=S(rear=8, back=3), maw=0.3), 140),
            (P(segs=S(rear=12, back=4), maw=0.5), 200),
            (P(segs=S(rear=-8, lunge=-4), sink=2, dirt=clods), 90),
            (P(segs=S(rear=-20, lunge=-5), sink=6, dirt=[(x - 3, y - 6) for x, y in clods]), 90),
            (P(segs=S(rear=-30, lunge=-6), sink=18, dirt=[(x - 5, y - 9) for x, y in clods[:3]]), 90),
            (P(segs=S(rear=-30, lunge=-6), sink=34, dirt=[(x - 6, y - 7) for x, y in clods[:2]]), 90)]


def gnawer_emerge():
    """Burrow, the rise: she bursts up through the floor under the hero, maw open, earth thrown up round her, and
    settles. No hold: the hit lands as she breaks the floor."""
    P, S = gnawer_pose, gnaw_shape
    clods = [(0, 44), (10, 38), (22, 42), (-6, 48), (32, 46)]
    return [(P(segs=S(rear=16), sink=30, maw=1.0, dirt=clods), 70),
            (P(segs=S(rear=16), sink=14, maw=1.0, dirt=[(x - 2, y - 10) for x, y in clods]), 80),
            (P(segs=S(rear=14), sink=4, maw=0.8, dirt=[(x - 3, y - 12) for x, y in clods]), 160),
            (P(segs=S(rear=8), maw=0.3, dirt=[(x - 4, y - 6) for x, y in clods[:3]]), 140),
            (P(segs=S(rear=2), dirt=[(x - 4, y + 2) for x, y in clods[:2]]), 120),
            (P(), 100)]


def gnawer_maw():
    """Gnawing Maw: she pulls back and her mouth opens to the full ring; dust and grit stream into it (the game drags
    the hero in for a second), then she throws herself forward and bites. Hold: frame 2."""
    P, S = gnawer_pose, gnaw_shape
    wide = dict(segs=S(rear=2, back=3, swell={0: 2}), maw=1.6)   # the ring opened past its rest size
    return [(P(), 100),
            (P(segs=S(rear=4, back=4), maw=0.4), 160),
            (P(**wide), 200),
            *[(P(**dict(wide, segs=S(rear=2, back=3, swell={0: 2 + k % 2, 1: k % 2})), suck=k / 4), 250) for k in range(4)],
            (P(segs=S(lunge=-8), maw=1.0, ghost=[(9, -2), (5, -1)]), 60),
            (P(segs=S(lunge=-9, squash=1), maw=0.0), 180),
            (P(segs=S(lunge=-4)), 120),
            (P(segs=S(back=1)), 100)]


def gnawer_quake():
    """Grave Quake: she rears as high as she can, trembling, and slams her whole front down on the floor; earth
    jumps up on both sides. Hold: frames 2-3, loop."""
    P, S = gnawer_pose, gnaw_shape
    clods = [(-4, 50), (6, 46), (16, 48), (-12, 52), (28, 50), (36, 52)]
    return [(P(), 100),
            (P(segs=S(rear=14, back=2), maw=0.2), 160),
            (P(segs=S(rear=26, back=3), maw=0.3), 300),
            (P(segs=S(rear=27, back=4), maw=0.3), 300),
            (P(segs=S(rear=4, lunge=-2), maw=0.6, ghost=[(5, -22), (4, -15), (2, -9)]), 60),
            (P(segs=S(lunge=-3, squash=3), dirt=clods), 200),
            (P(segs=S(lunge=-2, squash=1), dirt=[(x + (1 if x > 10 else -1), y - 6) for x, y in clods]), 160),
            (P(segs=S(lunge=-1), dirt=[(x + (2 if x > 10 else -2), y) for x, y in clods[:3]]), 120),
            (P(), 100)]


def gnawer_bone():
    """The spat bone (fx/bone.png): a gnawed thigh bone, centred on an 11 x 11 canvas so it spins round its middle."""
    def bone(t):
        t.line([(3, 5), (7, 5)], BONE, 2)
        for x in (2, 8):
            t.ell(x - 1.5, 3, x + 0.5, 5, BONE)
            t.ell(x - 1.5, 5, x + 0.5, 7, BONE)
    return build(11, 11, [bone])


def gnawer_death():
    """Death, 4.4 s: she rears with the maw wide, whips her head down into the floor, rears once more, weaker, and
    collapses, the little legs curling up under her. Then she goes slack like an emptied skin, from the tail up, the
    violet light of the abyss leaves her maw as motes and goes out, and she fades. The last frame is empty."""
    P, S = gnawer_pose, gnaw_shape
    curl = [(-5, 0)] * 6                   # limp legs splayed forward on the floor (curled up they read as blobs)
    half = [(-2, 1)] * 6
    slack = lambda k: {i: -k * (0.5 + 0.5 * (i - 3) / 5) for i in range(3, 9)} | {0: -min(k, 2) / 2, 1: -k / 3, 2: -k / 2.5}
    flat = lambda k, **o: P(segs=S(squash=3, lunge=-2, sag={i: -v for i, v in slack(k).items()}), feet=curl, **o)
    mouth = (-2, 44)                       # where the maw rests on the floor (local)
    rise = lambda n: [(mouth[0] + a, mouth[1] - n * 5 - b) for a, b in ((0, 0), (4, 3), (-3, 5), (2, 8))]
    clods = [(-4, 50), (6, 47), (14, 50)]
    return [(P(segs=S(rear=14, back=5), maw=1.4), 200),
            (P(segs=S(rear=-4, lunge=-3, squash=2), maw=0.6, dirt=clods), 300),
            (P(segs=S(rear=8, back=2), maw=1.0, feet=half), 300),
            (P(segs=S(squash=3, lunge=-2), maw=0.4, feet=curl, dirt=[(x - 2, y - 4) for x, y in clods]), 900),
            (flat(2, maw=0.3, glow=0.5, motes=rise(0)[:2]), 300),
            (flat(4, maw=0.3, glow=0.5, motes=rise(1)), 300),
            (flat(6, maw=0.2, glow=0.0, motes=rise(2)), 300),
            (flat(6, maw=0.2, glow=0.0, motes=rise(3)[1:]), 250),
            (flat(6, maw=0.2, glow=0.0, motes=rise(4)[2:]), 250),
            (flat(6, maw=0.2, glow=0.0, alpha=0.66), 350),
            (flat(6, maw=0.2, glow=0.0, alpha=0.33), 350),
            (flat(6, maw=0.2, glow=0.0, alpha=0.12), 350),
            (flat(6, maw=0.2, glow=0.0, alpha=0.0), 250)]


# ---------------------------------------------------------------- Echo Wyrm (1-3), posable

# A blind cave serpent that hunts by sound. Cobra pose, side view, facing left: the back two thirds lie on the floor
# and run back to a thin tail, the front third rears up in an S with the belly forward, under a big wedge head.
# Behind the head an echo hood: a fan of membrane on long ribs (a cobra's hood), the far half behind the neck, the
# near half over it. Snake anatomy kept: belly scutes (one wide plate per vertebra) on the ventral side, small dorsal
# scales with a row of dark blotches down the back (each with a violet resonance spot), the thickest girth at mid
# body, the head wider than the neck, the mouth line rising at the back, two front fangs, a forked tongue.
WYRM_FLOOR = 106
WYRM_SPINE = ((182, 97), (172, 103), (154, 100.5), (132, 95.5), (108, 94.5), (88, 94.5), (70, 90), (60, 78),
              (63, 62), (73, 50), (74, 38), (68, 31))

WYRM_IDLE = dict(
    spine=WYRM_SPINE,   # control points of the centre line, tail tip first, neck end last
    slide=0.0,          # px the skin has slid along the body (scales and blotches travel with it as it crawls)
    head=(0, 0),        # extra shift of the head
    tilt=0.0,           # head tilt in degrees (+ = snout down, - = snout up)
    jaw=0.0,            # 0 shut .. 1 wide open
    tongue=0.0,         # 0 in .. 1 flicked all the way out
    hood=0.5,           # 0 laid flat .. 1 spread wide
    hump=None,          # (phase 0..1, height px): humps running tail -> head along the part on the floor (crawl)
    lines=None,         # (dx, dy): the way the head just moved fast; speed lines trail behind it (the smear)
    burst=None,         # (radius px, "lance" | "shriek"): sound waves from the mouth
    dust=0,             # dust kicked up where the head hit the floor: 0 none, 1, 2 (bigger, settling)
    flash=False,        # the resonance spots flare (the echo of Coil Strike)
    motes=0,            # px the resonance spots' light has risen off the body as motes (dying)
    glow=1.0,           # brightness of the violet spots and teal pits
    alpha=1.0,
)

WYRM_SKIN = ramp("#7a7294", "#565070", "#36324a")
WYRM_BELLY = ramp("#a8a2bc", "#7e7896", "#56506e")
WYRM_HOOD = ramp("#7fd0dc", "#3f8ea2", "#215a6a")
WYRM_HOOD_FAR = ramp("#4a94a4", "#29606e", "#163c48")


def wyrm_pose(**over):
    """A pose: the rest pose with some keys changed."""
    p = dict(WYRM_IDLE)
    p.update(over)
    return p


def spline(pts, n=16):
    """Catmull-Rom curve through the points."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def wyrm_girth(u):
    """Radius at u (0 tail tip .. 1 neck end): a thin tail swelling to the mid body, a little narrower at the neck."""
    if u < 0.42:
        return 1 + 10.5 * (u / 0.42) ** 0.7
    if u < 0.74:
        return 11.5
    return 11.5 - 3 * (u - 0.74) / 0.26


def spine_len(spine):
    c = spline(spine)
    return sum(math.dist(c[i - 1], c[i]) for i in range(1, len(c)))


def wyrm_samples(spine):
    """The centre line resampled every px: (x, y, r, tangent tail->head, back normal, arc length). The girth goes by
    the length from the tail tip against the rest pose, so a pose that sways the raised part leaves the tail alone."""
    c = spline(spine)
    acc = [0.0]
    for i in range(1, len(c)):
        acc.append(acc[-1] + math.dist(c[i - 1], c[i]))
    tot, out, j = acc[-1], [], 0
    base = WYRM_LEN
    s = 0.0
    while s <= tot:
        while j < len(c) - 2 and acc[j + 1] < s:
            j += 1
        f = (s - acc[j]) / ((acc[j + 1] - acc[j]) or 1)
        x = c[j][0] + (c[j + 1][0] - c[j][0]) * f
        y = c[j][1] + (c[j + 1][1] - c[j][1]) * f
        dx, dy = c[j + 1][0] - c[j][0], c[j + 1][1] - c[j][1]
        n = math.hypot(dx, dy) or 1
        tx, ty = dx / n, dy / n
        out.append((x, y, wyrm_girth(min(1.0, s / base)), (tx, ty), (-ty, tx), s))
        s += 1
    return out


WYRM_LEN = spine_len(WYRM_SPINE)
WYRM_RISE = 104     # arc length (px from the tail tip) where the body leaves the floor


# Offsets of the raised part's control points (7 .. 11, the neck end last) at full lunge and full slam.
WYRM_LUNGE = ((-4, 4), (-14, 10), (-26, 14), (-34, 18), (-38, 22))     # the neck thrown forward and down, head level
WYRM_SLAM = ((-4, 8), (-12, 22), (-22, 38), (-30, 52), (-34, 63))      # the whole front laid on the floor, chin down


def wyrm_spine(sway=0.0, rise=0.0, lunge=0.0, slam=0.0, tail=(0, 0)):
    """The rest spine with the raised part swayed forward (sway < 0) or back and lifted (rise), more toward the head,
    thrown forward (lunge 0..1) or brought down onto the floor (slam 0..1); the part on the floor stays put.
    tail moves the tail tip."""
    pts = [list(q) for q in WYRM_SPINE]
    for k, (i, w) in enumerate(zip(range(7, 12), (0.15, 0.4, 0.65, 0.85, 1.0))):
        pts[i][0] += sway * w + WYRM_LUNGE[k][0] * lunge + WYRM_SLAM[k][0] * slam
        pts[i][1] += -rise * w + WYRM_LUNGE[k][1] * lunge + WYRM_SLAM[k][1] * slam
    pts[0][0] += tail[0]
    pts[0][1] += tail[1]
    return tuple(tuple(q) for q in pts)


def wyrm_frame(p, W=192, H=112, OX=40, OY=34):
    """One frame, drawn on W x H and laid on a canvas OX wider on the left (the lunge reaches past the old snout) and
    OY taller on top (the rear and the shriek), feet still on the bottom row."""
    q = dict(p)
    q["spine"] = tuple((x + OX, y + OY) for x, y in p["spine"])
    return wyrm_draw(q, W + OX, H + OY)


def wyrm_draw(p, W, H):
    S = wyrm_samples(p["spine"])
    n = len(S)
    if p["hump"]:
        # humps along the floor part, fading out at the tail tip and where the body rises
        ph, h = p["hump"]
        out = []
        for x, y, r, tg, bk, s in S:
            fade = min(1.0, max(0.0, (s - 8) / 16), max(0.0, (WYRM_RISE - 6 - s) / 16))
            b = max(0.0, math.sin(math.tau * (x / 40 + ph))) ** 2
            out.append((x, y - h * b * fade, r, tg, bk, s))
        S = out
    hx, hy = S[-1][0] + p["head"][0], S[-1][1] + p["head"][1]
    ANCHOR = (39, 19)                       # back-bottom of the skull, on the neck's end
    HS = 1.25                               # head scale: a big head on a thinner neck

    def Hd(x, y):
        x, y = rot((x, y), ANCHOR, -p["tilt"])
        return (hx + (x - ANCHOR[0]) * HS, hy + (y - ANCHOR[1]) * HS)

    hinge = (36, 19)
    J = lambda x, y: Hd(*rot((x, y), hinge, -18 * p["jaw"]))   # a modest gape: the mouth stays a slot
    glow = p["glow"]
    mix = lambda a, b, f: tuple(int(a[i] + (b[i] - a[i]) * min(1.0, f)) for i in range(3)) + (255,)

    # the hood: a fan on the neck's back a little below the head
    hk = S[max(0, n - 10)]
    hc = (hk[0] + hk[4][0] * 4, hk[1] + hk[4][1] * 4)
    reach = 14 + 11 * p["hood"]

    def fan(a0, a1, r, ribs=7):
        pts = [hc]
        for k in range(2 * ribs - 1):
            a = math.radians(a0 + (a1 - a0) * k / (2 * ribs - 2))
            rr = r if k % 2 == 0 else r * 0.8
            pts.append((hc[0] + math.cos(a) * rr, hc[1] + math.sin(a) * rr))
        return pts

    def hood_far(t):
        t.poly([(x + 3, y - 2) for x, y in fan(-135, 35, reach + 2)], WYRM_HOOD_FAR)

    def hood_near(t):
        t.poly(fan(-118, 22, reach), WYRM_HOOD)

    def hood_ribs(d):
        for k in range(7):
            a = math.radians(-118 + 140 * k / 6)
            tip = (hc[0] + math.cos(a) * (reach - 1), hc[1] + math.sin(a) * (reach - 1))
            d.line([(hc[0] + math.cos(a) * 5, hc[1] + math.sin(a) * 5), tip], fill=hexc("#215a6a"))
            d.point(tip, fill=mix(hexc("#3f8ea2"), hexc("#d8fbff"), glow))

    def body(t):
        for x, y, r, *_ in S:
            t.ell(x - r, y - r, x + r, y + r, WYRM_SKIN)

    def belly(t):
        for x, y, r, _, (bx, by), s in S[int(n * 0.06):]:
            o, rr = r * 0.62, r * 0.4
            t.ell(x - bx * o - rr, y - by * o - rr, x - bx * o + rr, y - by * o + rr, WYRM_BELLY)

    def skin(d):
        sl = p["slide"]
        for x, y, r, (tx, ty), (bx, by), s in S[int(n * 0.08):]:
            k = int(math.floor(s - sl))
            # belly scutes: a line across the plate every 3 px
            if k % 3 == 0:
                d.line([(x - bx * (r * 0.32), y - by * (r * 0.32)), (x - bx * (r - 1.5), y - by * (r - 1.5))],
                       fill=hexc("#56506e"))
            # dorsal scales: sparse dark ticks in staggered rows on the flank
            if k % 4 == 0 and r > 6:
                for f in ((0.05, 0.5) if (k // 4) % 2 else (0.28, 0.72)):
                    d.point((x + bx * r * f - tx, y + by * r * f - ty), fill=hexc("#3a3550"))
            # blotches down the back, each with a resonance spot
            if k % 12 == 0 and r > 5:
                cx, cy = x + bx * r * 0.42, y + by * r * 0.42
                d.polygon([(cx - tx * 3, cy - ty * 3), (cx + bx * 2, cy + by * 2), (cx + tx * 3, cy + ty * 3),
                           (cx - bx * 2, cy - by * 2)], fill=hexc("#28243a"))
                if p["flash"]:
                    d.line([(cx - 1, cy), (cx + 1, cy)], fill=hexc("#c58cff"))
                    d.line([(cx, cy - 1), (cx, cy + 1)], fill=hexc("#c58cff"))
                    d.point((cx, cy), fill=hexc("#f0dcff"))
                else:
                    d.point((cx, cy), fill=mix(hexc("#3a3550"), hexc("#c58cff"), glow))
                if p["motes"]:
                    # the light leaves each spot as a mote that rises and drifts a little, fading as it goes
                    m = p["motes"]
                    drift = (1 if (k // 12) % 2 else -1) * round(m / 8)
                    col = hexc("#f0dcff") if m < 10 else hexc("#c58cff") if m < 18 else hexc("#8a5ad0")
                    mx_, my_ = round(cx + drift), round(cy - m)
                    if m < 18:   # a small cross of light, shrinking to a point as it fades
                        d.line([(mx_ - 1, my_), (mx_ + 1, my_)], fill=hexc("#8a5ad0"))
                        d.line([(mx_, my_ - 1), (mx_, my_ + 1)], fill=hexc("#8a5ad0"))
                    d.point((mx_, my_), fill=col)

    # head: upper head down to the mouth line, the lower jaw hinged at the back
    # a rounded snout, a high crown and a wide back of the head (the jaw muscles), the jaw corner low at the back
    upper = [(0, 14), (2, 10), (8, 7), (16, 4), (26, 3), (34, 5), (40, 9), (43, 14), (42, 19), (36, 20), (28, 19),
             (12, 19), (3, 19)]
    lower = [(38, 19), (4, 19), (2, 21), (6, 24), (20, 26), (34, 26), (41, 23)]

    def mouth(d):
        if p["jaw"] > 0.05:
            d.polygon([Hd(36, 19), Hd(3, 19), J(4, 20), J(34, 20)], fill=hexc("#1c1424"))
            d.line([J(8, 20), J(32, 21)], fill=hexc("#8a3a6a"))          # the gums of the lower jaw

    def tongue(d):
        if p["tongue"] > 0.05:
            L = 4 + 10 * p["tongue"]
            a, b = Hd(1, 20), Hd(1 - L, 20)
            d.line([a, b], fill=hexc("#b0407a"))
            d.line([b, Hd(-2 - L, 18)], fill=hexc("#b0407a"))
            d.line([b, Hd(-2 - L, 22)], fill=hexc("#b0407a"))

    def head_marks(d):
        # mouth line, rising at the back
        if p["jaw"] <= 0.05:
            d.line([Hd(3, 19), Hd(30, 19), Hd(37, 17)], fill=hexc("#1c1828"))
        # upper lip scales with the glowing sound pits between them
        for x in range(6, 31, 5):
            d.line([Hd(x, 15), Hd(x, 18)], fill=hexc("#8a84a0"))
            d.point(Hd(x + 2, 17), fill=mix(hexc("#3a3550"), hexc("#9fe0e8"), glow))
        # big head plates on top, the brow scale over the blind eye, the milky eye, the nostril
        d.line([Hd(12, 6), Hd(14, 10)], fill=hexc("#3a3550"))
        d.line([Hd(19, 4), Hd(21, 9)], fill=hexc("#3a3550"))
        d.line([Hd(36, 7), Hd(38, 12)], fill=hexc("#3a3550"))
        d.line([Hd(19, 8), Hd(29, 8)], fill=hexc("#9a94ae"))
        d.ellipse([Hd(21, 9), Hd(25, 13)], fill=hexc("#b9c2d6"), outline=hexc("#5e6680"))
        d.point(Hd(22, 10), fill=hexc("#eef2fa"))
        d.point(Hd(3, 13), fill=hexc("#1c1828"))
        # chin plates
        d.line([J(8, 24), J(32, 25)], fill=hexc("#8a84a0"))
        # two front fangs over the lower lip
        for fx, ln in ((5, 5), (10, 3)):
            d.polygon([Hd(fx, 19), Hd(fx + 2, 19), Hd(fx + 1, 19 + ln)], fill=BONE)

    def lines(d):
        # three speed lines trailing behind the head the way it came, under everything (they show in the empty air)
        dx, dy = p["lines"]
        m = math.hypot(dx, dy) or 1
        ux, uy = -dx / m, -dy / m                 # back along the motion
        for (hx0, hy0), ln in (((6, 0), 16), ((16, -2), 24), ((26, 0), 12)):   # from the air over the head
            sx, sy = Hd(hx0, hy0)
            d.line([(sx + ux * 4, sy + uy * 4), (sx + ux * (4 + ln), sy + uy * (4 + ln))], fill=hexc("#6e6888"))

    def burst(d):
        # sound waves: arcs in front of the mouth (a lance), or rings broken into dashes all round the head (a shriek)
        r, kind = p["burst"]
        mx, my = Hd(2, 19)
        for k, rr in enumerate((r, r * 0.65, r * 0.35)):
            if rr < 3:
                continue
            col = hexc("#d8fbff") if k == 0 else hexc("#7fd0dc") if k == 1 else hexc("#3f8ea2")
            if kind == "lance":
                d.arc([mx - rr, my - rr * 0.8, mx + rr, my + rr * 0.8], 140, 220, fill=col)
            else:
                for a in range(0, 360, 36):
                    d.arc([mx + 10 - rr, my - 6 - rr, mx + 10 + rr, my - 6 + rr], a + k * 12, a + 22 + k * 12, fill=col)

    def dust(t):
        sx, _ = Hd(10, 26)
        big = p["dust"]
        for dx, r in ((-10, 4), (-2, 6), (8, 5), (18, 3)):
            rr = r + 2 * (big - 1)
            t.ell(sx + dx * (0.8 + 0.3 * big) - rr, H - 1 - rr * 1.4, sx + dx * (0.8 + 0.3 * big) + rr, H - 1, SMOKE)

    parts = [("raw", lines)] if p["lines"] else []
    parts += [hood_far, body, belly, ("raw", skin), hood_near, ("raw", hood_ribs),
             ("raw", mouth), lambda t: t.poly([J(*q) for q in lower], WYRM_SKIN),
             lambda t: t.poly([Hd(*q) for q in upper], WYRM_SKIN), ("raw", head_marks), ("raw", tongue)]
    if p["dust"]:
        parts.append(dust)
    if p["burst"]:
        parts.append(("raw", burst))
    img = build(W, H, parts)
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def wyrm_idle():
    """Breathing and listening: the raised part rises 1 px and sways back on the in-breath, the hood swells with it,
    and once a cycle the tongue flicks out twice (fast frames). The part on the floor stays still."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(), hood=0.5), 300),
            (P(spine=sp(sway=1, rise=1), hood=0.6, glow=0.8), 280),
            (P(spine=sp(sway=1.5, rise=1.5), hood=0.65, glow=0.6), 280),
            (P(spine=sp(sway=1, rise=1), hood=0.6, tongue=1.0, glow=0.8), 90),
            (P(spine=sp(sway=1, rise=1), hood=0.6, tongue=0.3), 90),
            (P(spine=sp(sway=0.5, rise=0.5), hood=0.55, tongue=0.9), 90),
            (P(spine=sp(), hood=0.5), 260)]


def wyrm_walk():
    """Crawl: humps run along the part on the floor from the tail to the head, the raised part rocks forward with each
    push and the head bobs 1 px, the tail tip drags and flicks. The scales stay with the body (the whole sprite moves)."""
    P, sp = wyrm_pose, wyrm_spine
    frames = []
    for k in range(6):
        a = math.sin(math.tau * k / 6)
        frames.append((P(spine=sp(sway=-1.5 * a, rise=round(0.5 + 0.5 * a), tail=(0, -round(1 + a))),
                         hump=(k / 6, 3), hood=0.45), 100))
    return frames


def wyrm_strike():
    """The plain bite: the neck draws back into a tight S, the hood rises, the mouth opens; the head is thrown forward
    and down, the jaw snaps shut on the hit. Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=4, rise=2), jaw=0.2, hood=0.6), 120),
            (P(spine=sp(sway=10, rise=5), tilt=-6, jaw=0.5, hood=0.8), 200),
            (P(spine=sp(sway=13, rise=7), tilt=-8, jaw=0.8, hood=0.9), 220),
            (P(spine=sp(lunge=0.75), tilt=4, jaw=1.0, hood=0.9, lines=(-38, 22)), 60),
            (P(spine=sp(lunge=1.0), tilt=8, jaw=0.0, hood=0.8), 180),
            (P(spine=sp(lunge=0.7), tilt=5, hood=0.7), 120),
            (P(spine=sp(lunge=0.3), tilt=2, hood=0.6), 110),
            (P(spine=sp(sway=1), hood=0.5), 100)]


def wyrm_lance():
    """Sound Lance: it rears a little, the hood spreads wide and the spots pulse while it draws breath (the shot's
    telegraph), then the head jerks forward and a lance of sound leaves the open mouth; the game flies the shot.
    Hold: frames 2-3, loop."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=2, rise=3), hood=0.8, jaw=0.2), 140),
            (P(spine=sp(sway=4, rise=5), tilt=-6, hood=1.0, jaw=0.5), 180),
            (P(spine=sp(sway=4, rise=5), tilt=-6, hood=1.0, jaw=0.6, glow=0.5), 150),
            (P(spine=sp(sway=4, rise=5), tilt=-6, hood=0.95, jaw=0.6, glow=1.0), 150),
            (P(spine=sp(lunge=0.25), tilt=0, hood=1.0, jaw=1.0, burst=(10, "lance")), 80),
            (P(spine=sp(lunge=0.2), hood=0.9, jaw=0.8, burst=(18, "lance")), 140),
            (P(spine=sp(lunge=0.1), hood=0.7, jaw=0.3), 140),
            (P(spine=sp(), hood=0.5), 120)]


def wyrm_cave():
    """Cave-in: it rears high, chin up, then brings its whole front down on the floor, chin first, and the dust jumps
    (the rocks fall from the ceiling in the game). Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=2, rise=4), hood=0.6), 140),
            (P(spine=sp(sway=5, rise=13), tilt=-10, hood=0.8, jaw=0.2), 180),
            (P(spine=sp(sway=6, rise=16), tilt=-14, hood=0.9, jaw=0.3), 200),
            (P(spine=sp(slam=0.6), tilt=6, hood=0.7, lines=(-20, 40)), 60),
            (P(spine=sp(slam=1.0), tilt=0, hood=0.5, dust=1), 200),
            (P(spine=sp(slam=0.9), hood=0.5, dust=2), 160),
            (P(spine=sp(slam=0.4, rise=2), hood=0.5), 160),
            (P(spine=sp(sway=1), hood=0.5), 120)]


def wyrm_coil():
    """Coil Strike: it sinks low and draws the neck into a tight coil aimed along the floor, strikes low and far, and
    its resonance spots flare - the echo of the blow, which the game repeats a second later on the same span.
    Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=5, rise=-4), tilt=3, hood=0.6), 140),
            (P(spine=sp(sway=8, rise=-8), tilt=6, hood=0.7, jaw=0.3), 180),
            (P(spine=sp(sway=8, rise=-8), tilt=6, hood=0.8, jaw=0.4, glow=0.6), 200),
            (P(spine=sp(lunge=0.7, slam=0.2), tilt=6, jaw=1.0, hood=0.8, lines=(-40, 30)), 60),
            (P(spine=sp(lunge=0.9, slam=0.3), tilt=8, jaw=0.0, hood=0.8), 180),
            (P(spine=sp(lunge=0.6, slam=0.2), tilt=5, hood=1.0, flash=True), 150),
            (P(spine=sp(lunge=0.2), tilt=2, hood=0.7, flash=True), 140),
            (P(spine=sp(sway=1), hood=0.5), 120)]


def wyrm_shriek():
    """Deafening Shriek: it rears tall and folds the hood as it draws a long breath (the telegraph), then throws the
    head back and screams, hood flung wide, rings of sound around its head (the game's ring stuns). Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=2, rise=5), hood=0.7), 140),
            (P(spine=sp(sway=5, rise=12), tilt=4, hood=0.35, jaw=0.2), 200),
            (P(spine=sp(sway=6, rise=15), tilt=6, hood=0.25, jaw=0.3, glow=0.5), 200),
            (P(spine=sp(sway=0, rise=16), tilt=-18, hood=1.2, jaw=1.2, burst=(12, "shriek")), 80),
            (P(spine=sp(sway=0, rise=16), tilt=-18, hood=1.2, jaw=1.2, burst=(22, "shriek")), 160),
            (P(spine=sp(sway=1, rise=14), tilt=-14, hood=1.1, jaw=0.9, burst=(32, "shriek")), 160),
            (P(spine=sp(sway=1, rise=5), tilt=-4, hood=0.7, jaw=0.3), 160),
            (P(spine=sp(), hood=0.5), 140)]


def wyrm_death():
    """Death, about 5 s: it rears back with a last open-mouthed shriek, sways, and the raised part falls on the floor,
    chin down, tongue out, the hood folded; the violet light leaves its spots as motes rising off the body, then the
    body fades. Last frame empty."""
    P, sp = wyrm_pose, wyrm_spine
    dead = dict(spine=sp(slam=1.0), tilt=10, jaw=0.5, hood=0.0, tongue=0.4)
    return [(P(spine=sp(sway=7, rise=5), tilt=-10, jaw=1.0, hood=1.1, flash=True, burst=(10, "shriek")), 200),
            (P(spine=sp(sway=3, rise=2), tilt=-4, jaw=0.6, hood=0.8), 300),
            (P(spine=sp(slam=0.5), tilt=8, jaw=0.4, hood=0.4, lines=(-20, 40)), 200),
            (P(spine=sp(slam=1.0), tilt=12, jaw=0.6, hood=0.1, dust=1), 250),
            (P(**dead, dust=2), 900),
            (P(**dead, glow=0.7, motes=3), 300),
            (P(**dead, glow=0.4, motes=9), 300),
            (P(**dead, glow=0.1, motes=16), 300),
            (P(**dead, glow=0.0, motes=24), 300),
            (P(**dead, glow=0.0, alpha=0.75), 300),
            (P(**dead, glow=0.0, alpha=0.5), 300),
            (P(**dead, glow=0.0, alpha=0.25), 300),
            (P(**dead, alpha=0.0), 300)]


def wyrm_still():
    """The still sprite (Mobs/echo_wyrm.png): idle frame 0."""
    return trim(wyrm_frame(wyrm_pose(tongue=0.6)))

# ---------------------------------------------------------------- The Jailer (2-1? act 1 dungeon), posable

# A heavy giant of a jailer, side view facing left: a bucket helm with a red-eyed slit sunk low between hunched
# shoulders, a big gut under a rust tunic and a leather apron to the knees, short thick legs in wide boots, long bare
# arms with leather bracers. The near fist holds a chain that hangs to a hook on the floor; the key ring hangs at the
# near hip. Planes: far leg, far arm and shoulder (one step darker), body (tunic, apron, belt, keys, helm), near leg's
# boot under the apron, near arm, chain under the fist's fingers.
JLEG = (10.5, 10.5)        # thigh, shin (hip to ankle 21 px: short legs)
JARM = (16, 15)            # upper arm, forearm: long arms, the hanging fist below the hip

JAILER_IDLE = dict(
    body=(0, 0),           # shift of everything from the hips up
    head=(0, 0),           # extra shift of the helm
    near_foot=(26, 86), far_foot=(40, 86),   # ankles; the boot sits under them
    near_toe=0, far_toe=0,
    near_hand=(24, 61),    # the fist with the chain, hanging at the side in front of the hip
    far_hand=(42, 65),     # hanging at the far side, hidden behind his bulk (the user: it must not show in the stance)
    hook=None,             # where the hook's eye is when it is thrown or lies somewhere; None = hanging from the fist
    hang=None,             # the hanging hook's eye, set by jailer_chain (a pendulum); None = straight down
    hook_turn=0,           # a held hook's turn round its eye (180: gripped point up above the fists)
    near_knee=None, far_knee=None,   # set a knee by hand (kneeling: on the floor), else IK
    fall=0,                # falling on his back: the whole figure tipped back (degrees, clockwise) round the hips,
                           # set down so its lowest point is on the floor (the death)
    floor_hook=None,       # the hook let go, lying on the floor at x (his fist is empty, no chain from it)
    flat=False,            # lying on his back: the back pressed flat (no hump of the far shoulder)
    sh_shift=(0, 0),       # the near shoulder moved off its place (lying: dropped towards the floor)
    air_hook=None,         # the hook let go, in flight: (x, y of its eye, turn in degrees, the way the chain trails)
    sag=0,                 # how far the chain sags below the straight line from fist to hook (px)
    keys=0,                # key ring swing (deg, + = back)
    ring="belt",           # where the key ring is: "belt", "hand" (hanging from the near fist), or (x, y) the end of
                           # its chain swung from the near fist (the flail)
    ring_back=False,       # the swung key ring is behind him (drawn before the body)
    leg_front=False,       # the near leg is lifted in front of the gut and apron (a stamp): drawn over them
    near_bend=0, far_bend=0,   # force an elbow's side (+1 back/down, -1 forward/up); 0 = by the hand's height
    dust=None,             # (x, size 1|2): dust kicked up on the floor at x
    lines=(),              # speed lines: ((x0, y0), (x1, y1)) in the figure's coordinates, under everything
    eyes=1.0,              # the red light in the slit
    alpha=1.0,
)

JAILER_FOREARM0 = None   # set after jailer_elbow: the rest pose's forearm angle
FLESH_FAR = ramp("#b07a62", "#7e5444", "#52342a")
LEATHER_FAR = ramp("#6a4430", "#46291a", "#2c1810")
TUNIC = ramp("#a0563a", "#743620", "#4a2012")
APRON = ramp("#7a5034", "#56351f", "#371f12")
HELM = ramp("#a4a8b4", "#6c707e", "#444652")
from act2 import FLESH


def jailer_pose(**over):
    """A pose: the rest pose with some keys changed."""
    p = dict(JAILER_IDLE)
    p.update(over)
    return p


def jailer_elbow(sh, hand):
    """The elbow of an arm seen side on, facing left: of the two IK solutions, the one where the forearm folds
    forward from the upper arm (clockwise on screen), as a human elbow bends; the other one is a broken arm."""
    best = None
    for bend in (-1, 1):
        el = ik(sh, hand, JARM[0], JARM[1], bend)
        a1 = math.atan2(el[1] - sh[1], el[0] - sh[0])
        a2 = math.atan2(hand[1] - el[1], hand[0] - el[0])
        flex = (math.degrees(a2 - a1) + 180) % 360 - 180
        if best is None or flex > best[0]:
            best = (flex, el)
    return best[1]


_el0 = jailer_elbow((33, 40), (24, 61))
JAILER_FOREARM0 = math.degrees(math.atan2(61 - _el0[1], 24 - _el0[0]))


def jailer_arm_audit(sh, hand):
    """(flex, upper arm angle, reach) of an arm: flex 0-150 is a human elbow, the upper arm angle is 90 hanging,
    180 forward, 270 straight up, under 50 is pulled too far back; reach over 1 means the arm is stretched."""
    el = jailer_elbow(sh, hand)
    a1 = math.degrees(math.atan2(el[1] - sh[1], el[0] - sh[0])) % 360
    a2 = math.degrees(math.atan2(hand[1] - el[1], hand[0] - el[0])) % 360
    flex = (a2 - a1 + 180) % 360 - 180
    return flex, a1, math.dist(sh, hand) / (JARM[0] + JARM[1])


JCHAIN = 15        # fist centre to the hook's eye: two rings between, at 9 and 13


def jailer_forearm(p):
    """The near forearm's turn from its rest angle (degrees, clockwise): the fist and its fingers turn with it, so a
    raised fist has its fingers up (the user's catch: the fingers never turned)."""
    B = p["body"]
    sh, nh = (33 + B[0], 40 + B[1]), p["near_hand"]
    el = jailer_elbow(sh, nh)
    return math.degrees(math.atan2(nh[1] - el[1], nh[0] - el[0])) - JAILER_FOREARM0


def jailer_chain(frames, loop=False):
    """The hanging hook as a pendulum: the eye is pulled by gravity, keeps its speed, and stays JCHAIN from the fist,
    stepped every 20 ms between the frames with the fist moving in between. So the hook lags when the fist jerks,
    swings on after it stops and hangs straight at rest, in every animation alike. A thrown hook (pose "hook") sets
    the eye where it is and the swing goes on from there. Looping animations are run twice, the second pass kept."""
    G, KEEP, STEP = 0.5, 0.86, 20
    def centre(p):
        return p["near_hand"]
    c0 = centre(frames[0][0])
    eye, prev = (c0[0], c0[1] + JCHAIN), (c0[0], c0[1] + JCHAIN)
    out = []
    for rnd in range(2 if loop else 1):
        out = []
        last = frames[-1][0] if loop and rnd == 0 else frames[0][0]
        for p, ms in frames:
            a, b = centre(last), centre(p)
            n = max(1, round(ms / STEP))
            for k in range(1, n + 1):
                c = (a[0] + (b[0] - a[0]) * min(1, 2 * k / n), a[1] + (b[1] - a[1]) * min(1, 2 * k / n))  # the fist gets there early in the frame
                v = ((eye[0] - prev[0]) * KEEP, (eye[1] - prev[1]) * KEEP)
                prev = eye
                eye = (eye[0] + v[0], eye[1] + v[1] + G)
                d = math.dist(eye, c) or 1
                if d > JCHAIN:   # a chain pulls but never pushes: closer than its length it is slack and the hook falls
                    eye = (c[0] + (eye[0] - c[0]) * JCHAIN / d, c[1] + (eye[1] - c[1]) * JCHAIN / d)
            if p["hook"] is not None:
                eye = prev = (p["hook"][0], p["hook"][1] - 3)
            out.append((dict(p, hang=eye), ms))
            last = p
    if not loop:   # the last frame is the rest pose the idle loop starts from: the hook hangs still there
        p, ms = out[-1]
        out[-1] = (dict(p, hang=None), ms)
    return out


def jailer_frame(p, W=150, H=122, OX=40, OY=30):   # H: the soles on the last row (the game sets the bottom on the floor)

    def L(x, y):
        return (x + OX, y + OY)

    B = p["body"]
    Hh = add(B, p["head"])
    # lying on his back, the gut settles under its own weight: the front of the body (torso, apron, belt) is pressed
    # towards the back, a little more than half as deep, so his head and legs stay at its middle, not behind it
    sq = (lambda x: x if x >= 30 else 30 - (30 - x) * 0.55) if p["flat"] else (lambda x: x)
    b = lambda x, y: L(sq(x) + B[0], y + B[1])
    h = lambda x, y: L(x + Hh[0], y + Hh[1])
    near_sh, far_sh = add((33, 40), add(B, p["sh_shift"])), (45 + B[0], 39 + B[1])
    near_hip, far_hip = (28 + B[0], 65 + B[1]), (40 + B[0], 65 + B[1])
    nh, fh = p["near_hand"], p["far_hand"]

    def leg(t, hip, foot, toe, col, boot, knee=None):
        knee = knee or ik(hip, foot, JLEG[0], JLEG[1], -1)
        slab(t, L(*hip), L(*knee), 11, 10, col)
        slab(t, L(*knee), L(*foot), 10, 9, boot)
        # a wide square-toed boot with a tall shaft: its top always goes up under the apron's hem, so no background
        # shows between the toe and the apron (the user's catch: a pixel of nothing between boot and body)
        shape = [(-9, -9), (4, -9), (5, 3), (-10, 3), (-11, 1)]
        t.poly([L(*rot((foot[0] + x, foot[1] + y), foot, toe)) for x, y in shape], boot)

    def arm(t, sh, hand, skin, bracer, bend):
        el = jailer_elbow(sh, hand)
        slab(t, L(*sh), L(*el), 12, 10, skin)       # a heavy upper arm, thicker at the shoulder
        slab(t, L(*el), L(*hand), 10, 9, skin)
        # the bracer: the lower two thirds of the forearm
        a = (el[0] + (hand[0] - el[0]) * 0.3, el[1] + (hand[1] - el[1]) * 0.3)
        slab(t, L(*a), L(*hand), 11, 10, bracer)
        return el

    turn = jailer_forearm(p)   # the near fist turns with the forearm

    def fist(t, hand, skin, turn=0.0):
        cx, cy = rot((hand[0], hand[1] + 1.5), hand, turn)
        t.ell(*L(cx - 5, cy - 4.5), *L(cx + 5, cy + 4.5), skin)

    # Hanging, the chain is two rings from the fist to the hook's eye, which swings as a pendulum (jailer_chain sets
    # "hang"; at rest it hangs straight down): rings and hook lie along the chain, the hook turned with it.
    if p["hook"] is None:
        eye = p["hang"] or (nh[0], nh[1] + JCHAIN)
        dx, dy = eye[0] - nh[0], eye[1] - nh[1]
        dd = math.hypot(dx, dy) or 1
        ux, uy = dx / dd, dy / dd
        f = dd / JCHAIN   # slack: the rings close up
        hang = [(nh[0] + ux * 9 * f, nh[1] + uy * 9 * f), (nh[0] + ux * 13 * f, nh[1] + uy * 13 * f)]
        hook_at, hook_turn = (eye[0], eye[1] + 3), math.degrees(math.atan2(uy, ux)) - 90
    else:
        hook_at, hook_turn = p["hook"], p["hook_turn"]

    def chain_pts():
        # a sagging line from the fist to the top of the hook's eye, sampled every 3 px (one link each)
        (x0, y0), (x1, y1) = (nh[0], nh[1] + 2), (hook_at[0], hook_at[1] - 3)
        n = max(2, int(math.dist((x0, y0), (x1, y1)) / 3))
        return [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n + p["sag"] * math.sin(math.pi * k / n)) for k in range(n + 1)]

    def links(d, pts):
        for k, (x, y) in enumerate(pts):
            x, y = (round(v) for v in L(x, y))
            if k % 2 == 0:   # links face us and edge on, in turn; whole pixels, so a link never breaks up
                d.ellipse([x - 1, y - 2, x + 1, y + 2], outline=hexc("#b6bac6"))
                d.point((x - 1, y - 1), fill=hexc("#e4e6ee"))
            else:
                d.line([(x, y - 2), (x, y + 2)], fill=hexc("#7a7e8c"))

    def chain(d):
        if p["hook"] is None:
            # two clear rings, the lower one a shade darker where it threads through the upper
            flat = abs(ux) > abs(uy)   # a chain swung out sideways: the rings lie along it
            for k, (x, y) in enumerate(hang):
                x, y = (round(v) for v in L(x, y))
                box = [x - 2, y - 1, x + 2, y + 1] if flat else [x - 1, y - 2, x + 1, y + 2]
                d.ellipse(box, outline=hexc("#b6bac6") if k == 0 else hexc("#9a9eaa"))
                d.point((x - 1, y - 1), fill=hexc("#e4e6ee"))
        elif math.dist(nh, (hook_at[0], hook_at[1] - 3)) > 8:   # a hook held in the fist has no chain showing
            links(d, chain_pts()[1:-1])

    def hook(t):
        hx, hy = hook_at
        # the eye on top, the shank down, the curve up and forward to a barbed point; turned round the eye so the
        # shank lies along the chain
        pts = [(hx - 1, hy - 3), (hx + 2, hy - 3), (hx + 2, hy + 3), (hx - 1, hy + 6), (hx - 6, hy + 5), (hx - 8, hy + 1),
               (hx - 6, hy - 2), (hx - 5, hy + 2), (hx - 2, hy + 2), (hx - 1, hy)]
        t.poly([L(*rot(q, (hx, hy - 3), hook_turn)) for q in pts], IRON)

    ring = p["ring"]
    if ring == "belt":
        ring_c = (38 + B[0], 68 + B[1])
    elif ring == "hand":
        ring_c = (nh[0] - 1, nh[1] + 9)
    else:
        ring_c = ring

    def ring_chain(d):
        if isinstance(ring, tuple):   # the key ring's own short chain from the fist
            (x0, y0), (x1, y1) = nh, ring
            n = max(2, int(math.dist(nh, ring) / 3))
            links(d, [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(1, n)])

    def keyring(d, at=None):
        cx, cy = L(*(at or ring_c))
        a = math.radians(p["keys"] + p["fall"])   # drawn turned with him: still straight down
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], outline=hexc("#b38f2e"))
        d.ellipse([cx - 3, cy - 4, cx + 3, cy + 3], outline=hexc("#eed878"))
        for k, off in enumerate((-0.35, 0.0, 0.4)):
            s0 = (cx + math.sin(a + off) * 4, cy + math.cos(a + off) * 4)
            s1 = (s0[0] + math.sin(a + off * 0.5) * 6, s0[1] + math.cos(a + off * 0.5) * 6)
            d.line([s0, s1], fill=hexc("#eed878"))
            d.point((s1[0] - 1, s1[1]), fill=hexc("#eed878"))
            d.point((s1[0] - 1, s1[1] - 2), fill=hexc("#b38f2e"))

    def torso(t):
        # a gut forward, shoulders low under the helm's rim (they ran up its sides), the tunic down to the hips
        back = [b(44, 33), b(51, 38), b(53, 44), b(51, 58), b(46, 68)]
        if p["flat"]:   # lying on his back: his weight presses the back flat against the floor, no hump
            back = [b(44, 33), b(47, 37), b(48, 44), b(48, 58), b(46, 68)]
        t.poly([b(22, 37), b(32, 33)] + back + [b(24, 70), b(12, 64), b(8, 52), b(11, 40), b(17, 34)], TUNIC)

    def apron(t):
        # its hem never goes through the floor: kneeling, it rests on the floor and bunches (the hem rises)
        hem = min(80, 88 - B[1])
        t.poly([b(11, 40), b(22, 36), b(33, 40), b(35, 60), b(35, hem), b(10, hem), b(6, min(63, hem)), b(7, 50)], APRON)

    def belt(t):
        t.poly([b(12, 60), b(46, 62), b(46, 66), b(12, 64)], LEATHER)
        t.rect(*b(24, 59), *b(30, 66), IRON)

    def helm(t):
        # a flat-topped bucket, slightly wider at the bottom, a riveted band, a lip at the bottom edge
        # small for the body: the head of a big man looks small on him
        t.poly([h(20, 15), h(38, 15), h(40, 33), h(18, 33)], HELM)
        t.rect(*h(17, 32), *h(41, 35), HELM)

    def helm_marks(d):
        x, y = h(4, 3)
        # profile, facing left: the slit only at the front, one eye
        d.rectangle([x + 15, y + 19, x + 22, y + 20], fill=DARK)
        if p["eyes"] > 0:
            d.point([(x + 17, y + 19), (x + 18, y + 19)], fill=EYE_RED)
        if p["eyes"] >= 1:
            d.point([(x + 17, y + 20)], fill=hexc("#ff9aa8"))
        d.line([(x + 16, y + 15), (x + 34, y + 15)], fill=hexc("#444652"))
        for rx in (17, 22, 27, 32):
            d.point((x + rx, y + 16), fill=hexc("#c8ccd6"))
        d.line([(x + 15, y + 24), (x + 26, y + 24)], fill=hexc("#444652"))   # breathing holes row
        for rx in (16, 19):
            d.point((x + rx, y + 26), fill=DARK)
        d.line([(x + 30, y + 17), (x + 30, y + 29)], fill=hexc("#444652"))   # the side seam

    def body_marks(d):
        # tunic folds over the gut, apron stitching and old stains (each through b, so they keep to the body when
        # it is pressed flat lying down; the back's folds go with the hump)
        d.line([b(40, 40), b(44, 54)], fill=hexc("#4a2012"))
        if not p["flat"]:
            d.line([b(48, 36), b(50, 50)], fill=hexc("#4a2012"))
        for k in range(46, 78, 4):
            d.point(b(34, k), fill=hexc("#8a6040"))
        for sx, sy in ((18, 52), (20, 53), (26, 70), (27, 72), (16, 74)):
            d.point(b(sx, sy), fill=hexc("#3a1810"))

    def fingers(d):   # three finger creases across the knuckles, turned with the forearm
        for k in (-2, 0, 2):
            a = L(*rot((nh[0] - 4, nh[1] + k + 1), nh, turn))
            b = L(*rot((nh[0] - 1, nh[1] + k + 1), nh, turn))
            d.line([(round(a[0]), round(a[1])), (round(b[0]), round(b[1]))], fill=hexc("#5c3828"))

    def bend_of(sh, hand, forced):
        return forced or (-1 if hand[1] < sh[1] - 4 else +1)   # raised: elbow forward and up; lowered: back

    def lines(d):
        for a, c in p["lines"]:
            d.line([L(*a), L(*c)], fill=hexc("#8a8296"))

    def dust(t):
        x, size = p["dust"]
        for dx, r in ((-9, 3), (-3, 5), (4, 4), (10, 3)):
            rr = r + 2 * (size - 1)
            cx = x + dx * (0.8 + 0.4 * size)
            t.ell(*L(cx - rr, 88 - rr * 1.3), *L(cx + rr, 88), SMOKE)

    near_arm = lambda t: arm(t, near_sh, nh, FLESH, LEATHER, bend_of(near_sh, nh, p["near_bend"]))
    near_fist = lambda t: fist(t, nh, FLESH, turn)
    far_leg = lambda t: leg(t, far_hip, p["far_foot"], p["far_toe"], LEATHER_FAR, LEATHER_FAR, p["far_knee"])
    near_leg = lambda t: leg(t, near_hip, p["near_foot"], p["near_toe"], LEATHER, LEATHER, p["near_knee"])
    back_ring = isinstance(ring, tuple) and p["ring_back"]
    parts = [("raw", lines)] if p["lines"] else []
    if back_ring:
        parts += [("raw", ring_chain), ("raw", keyring)]
    parts += [far_leg,
             (lambda t: None) if p["flat"] else lambda t: arm(t, far_sh, fh, FLESH_FAR, LEATHER_FAR, bend_of(far_sh, fh, p["far_bend"])),
             (lambda t: None) if p["flat"] else lambda t: fist(t, fh, FLESH_FAR),   # lying, the far arm is under him
             (lambda t: None) if p["leg_front"] else near_leg,
             (lambda t: None) if p["flat"] else lambda t: t.ell(*L(far_sh[0] - 6, far_sh[1] - 5), *L(far_sh[0] + 6, far_sh[1] + 5), LEATHER_FAR),
             torso, apron, belt, ("raw", body_marks)] + ([("raw", keyring)] if ring == "belt" else []) + [
             helm, ("raw", helm_marks),
             near_arm, ("raw", chain), hook]
    if isinstance(ring, tuple) and not back_ring:
        parts += [("raw", ring_chain), ("raw", keyring)]
    parts += [near_fist, ("raw", fingers)]
    if p["leg_front"]:   # over the gut and apron, under the near arm
        parts.insert(parts.index(("raw", helm_marks)) + 1, near_leg)
    if ring == "hand":
        parts.append(("raw", keyring))
    if p["dust"]:
        parts.append(dust)
    if p["floor_hook"] is not None or p["air_hook"]:   # let go: no chain or hook from the fist
        parts = [q for q in parts if q is not hook and q != ("raw", chain)]
    if p["fall"]:
        # falling back: every part's outline is turned round the hips before it is drawn (turn_parts), so each part is
        # shaded, outlined and lit from above as it lies; then the figure is set down, its lowest point on the floor
        parts = [q for q in parts if q is not dust]
        # the floor is where his soles stand in the idle (not this pose's feet: lying, they are lifted off it)
        rest = JAILER_IDLE
        floor = build(W, H, [lambda t: leg(t, (40, 65), rest["far_foot"], 0, LEATHER, LEATHER)]).getbbox()[3]
        piv = L(34 + B[0], 65 + B[1])
        turned = lambda dy: (lambda q: (lambda r: (r[0], r[1] + dy))(rot(q, piv, p["fall"])))
        # his bottom: the lowest row he really rests on (a row of a pixel or two is a stray tip of a curve)
        A = build_turned(W, H, parts, turned(0)).getchannel("A")
        low = max(y for y in range(H) if sum(1 for x in range(W) if A.getpixel((x, y))) >= 5) + 1
        img = build_turned(W, H, parts, turned(floor - low))
        img.paste((0, 0, 0, 0), (0, floor, W, H))   # nothing of him goes into the floor (a heel's or a curve's tip)
    else:
        img = build(W, H, parts)
    extra = []
    if p["floor_hook"] is not None:
        def floor_hook(t):   # the hook on its side on the floor, point up, a few links trailing back to him
            x = p["floor_hook"]
            pts = [(-1, -3), (2, -3), (2, 3), (-1, 6), (-6, 5), (-8, 1), (-6, -2), (-5, 2), (-2, 2), (-1, 0)]
            t.poly([L(*rot((x + 3 + qx, 82 + qy), (x + 3, 82), -90)) for qx, qy in pts], IRON)
        def floor_links(d):
            x = p["floor_hook"]
            for k in range(4):
                cx, cy = (round(v) for v in L(x + 11 + 3 * k, 87))
                if k % 2 == 0:
                    d.ellipse([cx - 2, cy - 1, cx + 2, cy + 1], outline=hexc("#9a9eaa"))
                else:
                    d.line([(cx - 2, cy), (cx + 2, cy)], fill=hexc("#7a7e8c"))
        extra += [("raw", floor_links), floor_hook]
    if p["air_hook"]:
        def air_links(d):   # the chain flies trailing behind the hook
            x, y, _, trail = p["air_hook"]
            for k in range(1, 4):
                cx, cy = (round(v) for v in L(x + math.cos(math.radians(trail)) * 3.5 * k, y + math.sin(math.radians(trail)) * 3.5 * k))
                if k % 2:
                    d.ellipse([cx - 1, cy - 1, cx + 1, cy + 1], outline=hexc("#9a9eaa"))
                else:
                    d.point((cx, cy), fill=hexc("#7a7e8c"))
        def air_hook(t):   # the floor hook's shape, turned in flight round its eye
            x, y, ang, _ = p["air_hook"]
            pts = [(-1, -3), (2, -3), (2, 3), (-1, 6), (-6, 5), (-8, 1), (-6, -2), (-5, 2), (-2, 2), (-1, 0)]
            t.poly([L(*rot((x + qx, y + qy), (x, y), ang)) for qx, qy in pts], IRON)
        extra += [("raw", air_links), air_hook]
    if p["fall"] and p["dust"]:
        extra.append(dust)
    if extra:
        over = build(W, H, extra)
        over.alpha_composite(img)
        if p["floor_hook"] is not None:   # on the floor ahead of him: under the body
            img = over
        else:                              # in flight, or dust: over him
            img.alpha_composite(build(W, H, extra))
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def jailer_still():
    """The still sprite (Mobs/the_jailer.png): idle frame 0."""
    return trim(jailer_frame(jailer_pose()))


def jailer_idle():
    """Heavy breathing: the body sinks 1 px on the out-breath with the fists, the helm a frame behind; the hook swings
    a little and the keys clink; the eyes dim once. The boots stay planted."""
    P = jailer_pose
    return [(P(), 300),
            (P(body=(0, 1), head=(0, -1), near_hand=(24, 62), far_hand=(42, 66), keys=4), 300),
            (P(body=(0, 1), near_hand=(24, 62), far_hand=(42, 66), keys=6, eyes=0.5), 280),
            (P(head=(0, 1), keys=2), 280)]


def jailer_walk():
    """A heavy waddle: short steps, the lifted boot clears the floor by 3 px, the body drops 1-2 px on each step and
    rises as the legs pass; the fists swing against the legs, the hook drags behind the near fist, the keys swing."""
    P = jailer_pose
    frames = []
    for k in range(6):
        ph = math.tau * k / 6
        nx, fx = 26 - 5 * math.sin(ph), 40 + 5 * math.sin(ph)
        nl, fl = 3 * max(0.0, math.cos(ph)), 3 * max(0.0, -math.cos(ph))
        bob = round(1.5 * abs(math.sin(ph)))
        hx = 24 + 3 * math.sin(ph)
        frames.append((P(body=(0, bob), near_foot=(round(nx), 86 - round(nl)), far_foot=(round(fx), 86 - round(fl)),
                         near_toe=-8 if nl > 1 else 0, far_toe=-8 if fl > 1 else 0,
                         near_hand=(round(hx), 61 + bob), far_hand=(round(42 - 2 * math.sin(ph)), 65 + bob),
                         keys=round(14 * math.sin(ph + 0.6))), 110))
    return frames


def jailer_strike():
    """The plain blow: the fist comes up in front of him and on over his head, the hook swinging up behind him, and
    brings it over and down in front of him so the hook bites the floor. Hold: frame 2."""
    P = jailer_pose
    arc = (((30, 18), (8, 30)), ((24, 10), (-4, 26)), ((16, 6), (-12, 30)))
    return [(P(body=(1, 0), near_hand=(26, 54)), 120),
            (P(body=(2, -1), near_hand=(16, 36)), 200),
            (P(body=(3, -1), near_hand=(39, 9), hook=(55, 20), keys=-8), 220),
            (P(body=(-1, 0), near_hand=(12, 46), hook=(-8, 44), lines=arc), 60),
            (P(body=(-3, 1), near_hand=(8, 54), hook=(-16, 82), sag=2, dust=(-16, 1), keys=10), 180),
            (P(body=(-2, 1), near_hand=(12, 58), hook=(-14, 84), sag=3, dust=(-16, 2), keys=6), 140),
            (P(body=(-1, 0), near_hand=(20, 60), hook=(4, 84), sag=3), 120),
            (P(), 100)]


def jailer_hook():
    """Hook and Chain: he whirls the hook over his head (the telegraph), throws it straight ahead along the floor with
    the chain paying out, then hauls back (the game drags the hero). Hold: frames 2-3, loop."""
    P = jailer_pose
    whirl = (((-4, -3), (6, -7)), ((48, -5), (40, -7)))
    return [(P(near_hand=(26, 54)), 140),
            (P(body=(1, -1), near_hand=(16, 36)), 150),
            (P(body=(1, -1), near_hand=(36, 9), hook=(16, 3), lines=whirl[:1]), 120),
            (P(body=(1, -1), near_hand=(36, 9), hook=(58, 5), lines=whirl[1:]), 120),
            (P(body=(-3, 0), near_hand=(6, 46), hook=(-34, 70), lines=(((-6, 58), (-26, 64)), ((-4, 64), (-20, 70)))), 80),
            (P(body=(-3, 0), near_hand=(4, 48), hook=(-38, 84), sag=1), 160),
            (P(body=(2, 0), near_hand=(24, 54), hook=(2, 84), sag=3), 160),
            (P(), 140)]


def jailer_grates():
    """Falling Grates: he takes the hook in both fists, point up, raises it high and hooks the grates in the dark over
    his head (the telegraph), then yanks down hard, dropping into a crouch; the grates come down and he lets the hook
    drop back onto its chain. Hold: frame 2."""
    P = jailer_pose
    yank = (((30, 4), (30, 26)), ((54, 5), (54, 27)))
    up = dict(hook_turn=180)
    return [(P(near_hand=(26, 50), far_hand=(38, 52)), 140),
            (P(body=(0, -1), near_hand=(16, 36), far_hand=(36, 46)), 180),
            (P(body=(0, -2), near_hand=(38, 9), far_hand=(44, 10), hook=(41, 5), eyes=1.0, **up), 200),
            (P(body=(0, 0), near_hand=(22, 46), far_hand=(36, 50), hook=(22, 42), lines=yank, **up), 60),
            (P(body=(0, 3), near_hand=(20, 58), far_hand=(38, 58), dust=(30, 1), keys=12), 200),
            (P(body=(0, 3), near_hand=(21, 60), far_hand=(38, 60), keys=6), 160),
            (P(body=(0, 1), near_hand=(23, 62)), 140),
            (P(), 120)]


def jailer_flail():
    """Hook Flail: he swings the hook back and forth on its chain in front of him (the telegraph), then whirls it
    round himself twice at waist height - in front, behind, in front, behind - two blows. The keys stay on his belt.
    Hold: frames 2-3, loop."""
    P = jailer_pose
    front = (((-10, 50), (-26, 52)),)
    return [(P(near_hand=(26, 54)), 140),
            (P(body=(0, -1), near_hand=(16, 44), hook=(-2, 64), sag=1), 140),
            (P(body=(0, -1), near_hand=(14, 44), hook=(-20, 34), sag=1, lines=(((-6, 30), (-14, 26)),)), 130),
            (P(body=(0, -1), near_hand=(18, 46), hook=(-4, 78), sag=1, lines=(((-18, 60), (-14, 70)),)), 130),
            (P(body=(-2, 0), near_hand=(12, 50), hook=(-30, 60), lines=front), 110),
            (P(body=(2, 0), near_hand=(46, 66), hook=(82, 66)), 110),
            (P(body=(-2, 0), near_hand=(12, 50), hook=(-30, 60), lines=front), 110),
            (P(body=(2, 0), near_hand=(46, 66), hook=(82, 66)), 110),
            (P(near_hand=(26, 58), hook=(14, 82), sag=2), 140),
            (P(), 120)]


def jailer_quake():
    """Shackle Quake: he leans back and lifts his near boot a little, under the apron (the telegraph), then stamps it down; dust jumps
    both ways and the shackles bite (the game slows the hero). Hold: frame 2."""
    P = jailer_pose
    return [(P(body=(1, 0), near_foot=(24, 82)), 140),
            (P(body=(2, -1), near_foot=(20, 80), near_toe=-6, near_hand=(16, 54), far_hand=(40, 54)), 180),
            (P(body=(3, -2), near_foot=(18, 77), near_toe=-10, near_hand=(14, 52), far_hand=(40, 52)), 220),
            (P(body=(0, 0), near_foot=(21, 84), near_hand=(18, 56), lines=(((10, 64), (12, 76)), ((26, 64), (26, 76)))), 60),
            (P(body=(-1, 2), near_foot=(22, 86), near_hand=(20, 60), dust=(24, 2), keys=12), 200),
            (P(body=(0, 2), near_foot=(22, 86), near_hand=(22, 62), dust=(24, 1), keys=6), 180),
            (P(body=(0, 1)), 140),
            (P(), 120)]


def jailer_call():
    """Release the Prisoners: he lifts the hook high over his head and rattles its chain (the telegraph), then brings it
    down on the floor ahead of him with a clang - the cells open. The keys stay on his belt. Hold: frames 2-3, loop."""
    P = jailer_pose
    return [(P(near_hand=(26, 54)), 140),
            (P(body=(0, -1), near_hand=(16, 36)), 180),
            (P(body=(0, -1), near_hand=(36, 9)), 140),
            (P(body=(0, -1), near_hand=(38, 9)), 140),
            (P(body=(-2, 0), near_hand=(8, 44), hook=(-22, 70), lines=(((30, 8), (10, 30)),)), 70),
            (P(body=(-3, 1), near_hand=(6, 50), hook=(-28, 84), sag=2, dust=(-28, 1)), 200),
            (P(body=(-2, 1), near_hand=(10, 54), hook=(-26, 84), sag=3, dust=(-28, 2)), 160),
            (P(body=(0, 0), near_hand=(22, 58), hook=(2, 84), sag=3), 140),
            (P(), 120)]


def jailer_death():
    """Death, about 5 s: the blow rocks him back, he staggers a step, tips over backwards stiff as a felled tree and
    crashes onto his back with a puff of dust, the hook flung out of his fist onto the floor ahead of him; he lies
    belly up, the red light in the slit dims and goes out, and he fades. The last frame is empty (the game removes
    the boss after it). The fall turns every part's outline round the hips (pose "fall") before it is drawn; lying, he
    has a pose of his own (flat back, legs along the floor), never a standing picture turned over."""
    P = jailer_pose
    # lying, given in the standing figure's coordinates (turned 90° round the hips, its x = 49 is the floor): the back
    # pressed flat, the legs along the floor with the heels on it and the toes up, the near arm down beside him with
    # the fist on the floor, the helm laid back onto the floor
    lie = dict(fall=90, flat=True, near_foot=(43, 86), far_foot=(43, 84), near_knee=(34, 76), far_knee=(41, 74),
               near_hand=(44, 65), far_hand=(40, 62), head=(7, 1), sh_shift=(4, 0))   # knees set by hand: up a little, never under him
    down = dict(lie, floor_hook=-14)
    # the hook flies out of the fist as his arm flies up: up and forward, turning over, down onto the floor ahead
    return [(P(body=(3, -1), head=(1, -1), near_hand=(28, 54), keys=-10), 200),
            (P(body=(4, 0), head=(2, -1), near_hand=(26, 46), near_foot=(30, 86), keys=12), 250),
            (P(body=(4, 0), head=(2, -2), near_hand=(18, 40), fall=20, keys=-14, air_hook=(10, 22, 40, 40)), 150),
            (P(body=(4, 0), head=(1, -1), near_hand=(18, 44), fall=50, air_hook=(-4, 26, 130, 10)), 120),
            (P(keys=16, air_hook=(-12, 62, 220, -60), **lie), 120),
            (P(dust=(40, 2), keys=-8, **down), 160),
            (P(dust=(40, 1), keys=4, **down), 280),
            (P(**down), 900),
            (P(eyes=0.5, **down), 800),
            (P(eyes=0, **down), 700),
            (P(eyes=0, alpha=0.75, **down), 350),
            (P(eyes=0, alpha=0.5, **down), 350),
            (P(eyes=0, alpha=0.25, **down), 350),
            (P(eyes=0, alpha=0.0, **down), 250)]


JAILER = ("TheJailer", "the_jailer", jailer_frame,
          {"idle": lambda: jailer_chain(jailer_idle(), loop=True), "walk": lambda: jailer_chain(jailer_walk(), loop=True),
           "strike": lambda: jailer_chain(jailer_strike()), "hook": lambda: jailer_chain(jailer_hook()),
           "grates": lambda: jailer_chain(jailer_grates()), "flail": lambda: jailer_chain(jailer_flail()),
           "shackle": lambda: jailer_chain(jailer_quake()), "release": lambda: jailer_chain(jailer_call()),   # names of their own: BossAnimator's Holds are by name, and quake/call are the Gnawer's and the Mother's
           "death": lambda: jailer_chain(jailer_death())})

WYRM = ("EchoWyrm", "echo_wyrm", wyrm_frame,
        {"idle": wyrm_idle, "walk": wyrm_walk, "strike": wyrm_strike, "lance": wyrm_lance, "cave": wyrm_cave,
         "coil": wyrm_coil, "shriek": wyrm_shriek, "death": wyrm_death})

GNAWER = ("GraveGnawer", "grave_gnawer", gnawer_frame,
          {"idle": gnawer_idle, "walk": gnawer_walk, "strike": gnawer_strike, "spit": gnawer_spit,
           "burrow": gnawer_burrow, "emerge": gnawer_emerge, "maw": gnawer_maw, "quake": gnawer_quake,
           "death": gnawer_death})


# ---------------------------------------------------------------- output

# The game's copies (Assets/Resources/Art/Bosses/<folder>/<anim>/<anim>_N.png): each frame is laid on a wider canvas
# with the body's centre column in the middle, so the importer's bottom-centre pivot sits under his feet and the
# sprite flips round the body, not round the banner. CENTRE is the body's column on the drawing canvas.
# ---------------------------------------------------------------- Eyeless Sovereign (1-5), posable

# The hollow seer-king (concept C, the user's pick: Art/Concepts/EyelessSovereign/sovereign2_C_detailed.png). He
# faces us, floats with his robe frayed into smoke, the crown worn over a deep violet hood, a stole with a sewn
# weeping eye, a sceptre whose gem is an eye he stole in gold claws (his left hand, our right); his right hand (our
# left) is the open magic hand. Local coordinates are the concept's (96 x 116, floor on y 115, body column x 48).
SOV_FLOOR = 115
SX = 48

SOV_IDLE = dict(
    body=(0, 0),         # the whole figure (bob while he floats)
    head=(0, 0),         # hood, face and crown on the body
    grip=(75, 62),       # the fist on the sceptre, out to the side (the user's call)
    staff=0,             # sceptre tilt: 0 upright, never 1-9 (a rigid rod gets a step), positive leans the top right
    free=(28, 66),       # the open hand
    free_elbow=None,     # set an elbow by hand (raised arm); local, on the body
    grip_elbow=(64, 50), # the sceptre arm's elbow close to the body (the user's call)
    wave=0.0,            # phase of the frayed hem and its smoke (0..1)
    glow=0,              # the stolen eye: 0 at rest, 1 flaring, 2 blazing (with rays)
    palm=0,              # magic over the open palm: 0 none, 1 a spark, 2 a flame
    crown=None,          # the crown off his head: (x, y, angle) local, None = on his head
    crown_glow=0,        # Crown of Whispers: a violet ring of light round the crown (0, 1, 2)
    stole_eye=0,         # the eye sewn on his stole: 0 sewn shut, 1 open and glowing (Open Eyes)
    staff_front=False,   # the sceptre arm crosses in front of the body (a swing across)
    smear=None,          # the gem's path through a swing: local points, drawn as a violet trail behind the sceptre
    trail=0,             # gliding: the hem and its smoke trail behind him (px at the hem, + = to the right)
    ash=0.0,             # crumbling to ash from the top (0 whole .. 1 gone)
    pile=0.0,            # the heap of ash on the floor (0 none .. 1 full)
    alpha=1.0,
)


def sov_pose(**over):
    p = dict(SOV_IDLE)
    p.update(over)
    return p


def sov_frame(p, W=128, H=150, OX=16, OY=34):   # H: the floor on the last row; room above for a raised sceptre
    from sovereign import CORPSE, SOCKET, BLOOD
    from world import CRIM, GOLD, GLOW_HI
    HOOD = ramp("#5a4a7a", "#3a2e56", "#221a36")
    ROBE_DEEP = ramp("#3e3258", "#271e3a", "#150f22")   # the robe under the sleeves, a step darker so arms read apart
    GOLD_SH, EMBR = hexc("#b38f2e"), hexc("#c8a84a")
    HOOD_IN, FOLD, FOLD_HI = hexc("#120c1c"), hexc("#2a2140"), hexc("#6a5a8e")
    CHEEK, BONE_HI, SMOKE_V, VIOLET = hexc("#7a7084"), hexc("#e4dce6"), hexc("#6e5a90"), hexc("#b46bff")
    B, Hd = p["body"], add(p["body"], p["head"])

    def at(o):
        return lambda x, y: (x + o[0] + OX, y + o[1] + OY)
    b, h = at(B), at(Hd)
    F_ = at((0, 0))
    C, w = SX, p["wave"]
    sw = lambda k: math.sin(math.tau * (w + k))        # the hem's stir, per point

    sh_l, sh_r = b(C - 13, 36), b(C + 13, 36)
    hl, hr = b(*p["free"]), b(*p["grip"])
    el = b(*p["free_elbow"]) if p["free_elbow"] else ik(sh_l, hl, 17, 17, -1)
    er = b(*p["grip_elbow"]) if p["grip_elbow"] else ik(sh_r, hr, 17, 17, 1)
    top, butt = pole_axis((hr[0] - 0.5, hr[1]), p["staff"], 32, 26)

    HEM = [(21, 86, 0), (15, 92, .1), (12, 99, .2), (7, 94, .3), (2, 104, .4), (-3, 96, .5), (-8, 101, .6),
           (-13, 93, .7), (-19, 95, .8), (-21, 86, .9)]
    hem_at = lambda i: (C + HEM[i][0] + sw(HEM[i][2]) * 0.8 + p["trail"] * (HEM[i][1] - 70) / 34,
                        HEM[i][1] + sw(HEM[i][2] + .25) * 1.2)   # local, stirring, trailing behind a glide
    RD = RAMPS[ROBE_DEEP]
    CRIM_R = RAMPS[CRIM]
    HOOD_R = RAMPS[HOOD]

    def robe(c):
        c.poly([b(C - 14, 36), b(C + 14, 36), b(C + 19, 70)] + [b(*hem_at(i)) for i in range(len(HEM))]
               + [b(C - 19, 70)], ROBE_DEEP)

    def robe_marks(d):
        # Light from the top left. The robe is a cylinder hanging from the shoulders: pipe folds run from under the
        # arms and the clasp down to the hem's points, narrow at the top and widening as they fall. Each fold: a lit
        # ridge on its left, a wedge of shadow in the valley on its right; the valleys end in the hem's notches.
        for (tx, ty), notch in (((-12, 46), 7), ((-6, 52), 5), ((4, 52), 3), ((12, 48), 1)):
            nx, ny = hem_at(notch)
            d.polygon([b(C + tx, ty), b(nx + 1.5, ny - 1), b(nx - 1.5, ny - 1)], fill=RD[2])
        for (tx, ty), tip in (((-15, 46), 8), ((-9, 52), 6), ((-1, 54), 4), ((9, 50), 2)):
            x1, y1 = hem_at(tip)
            d.line([b(C + tx, ty), b(x1 - 1, y1 - 3)], fill=RD[0])
        # the core shadow down the robe's right side, where it turns away from the light
        d.polygon([b(C + 14, 40), b(C + 18, 70), b(C + 20, 86), b(C + 16, 88), b(C + 14, 70), b(C + 11, 44)], fill=RD[2])
        # smoke off the frayed hem: dithered wisps that drift down and fade, moving with the wave
        for k, (x, y) in enumerate(((-17, 97), (-15, 100), (-10, 104), (-6, 99), (-1, 107), (3, 106), (5, 110), (9, 101),
                                    (13, 103), (16, 96), (18, 99), (-12, 108), (11, 108), (-3, 112), (7, 113))):
            dy = ((w + k * 0.37) % 1.0) * 3
            yy = y + dy
            if yy < SOV_FLOOR - 1:
                d.point(b(C + x + sw(k * .13) + p["trail"] * 1.5, yy), fill=SMOKE_V if yy < 106 else hexc("#4a3d63"))

    def stole(c):
        s = sw(.3) * 0.6
        c.poly([b(C - 6, 39), b(C + 6, 39), b(C + 8 + s, 84), b(C + 4 + s, 88), b(C + s, 85), b(C - 4 + s, 88), b(C - 8 + s, 84)], CRIM)

    def stole_marks(d):
        s = sw(.3) * 0.6
        # its right side turns away from the light: a shadow strip inside the gold edge (drawn under the edge)
        d.polygon([b(C + 2, 41), b(C + 4, 41), b(C + 6 + s, 83), b(C + 4 + s, 86), b(C + 3 + s, 84)], fill=CRIM_R[2])
        d.line([b(C - 6, 40), b(C - 8 + s, 84)], fill=GOLD)
        d.line([b(C + 5, 40), b(C + 7 + s, 84)], fill=GOLD)
        d.line([b(C - 8 + s, 84), b(C - 4 + s, 88), b(C + s, 85), b(C + 4 + s, 88), b(C + 8 + s, 84)], fill=GOLD)
        ey = 64   # a sewn eye, its pupil torn out, weeping
        d.line([b(C - 4, ey), b(C - 2, ey - 2), b(C + 1, ey - 2), b(C + 3, ey)], fill=EMBR)
        d.line([b(C - 4, ey), b(C - 2, ey + 2), b(C + 1, ey + 2), b(C + 3, ey)], fill=EMBR)
        if p["stole_eye"]:   # Open Eyes: the sewn eye opens, a violet iris, light leaking from it
            d.ellipse([b(C - 2, ey - 1), b(C + 1, ey + 1)], fill=VIOLET)
            d.point([b(C - 1, ey), b(C, ey)], fill=SOCKET)
            d.point(b(C - 2, ey - 1), fill=GLOW_HI)
            for k in (-6, 6):
                d.point(b(C - 0.5 + k, ey), fill=VIOLET)
        else:
            d.point([b(C - 1, ey), b(C, ey)], fill=SOCKET)
        d.line([b(C - 0.5, ey + 3), b(C - 0.5, ey + 7)], fill=hexc("#8e2236"))
        for y in (74, 79):
            d.line([b(C - 3, y), b(C + 2, y)], fill=hexc("#8e2236"))

    def sleeve(c, sh, e, hnd):
        slab(c, sh, e, 7, 7, HOOD)
        slab(c, e, hnd, 7, 11, HOOD)

    def sleeve_shadow(d, sh, e, hnd):
        # The side of each sleeve towards the body is in shadow (the user's call): one even strip along the inner
        # edge, filled as a polygon so it does not step like two offset lines did.
        mid_x = b(C, 0)[0]
        for (ax, ay), (bx, by), w0, w1 in ((sh, e, 7, 7), (e, hnd, 7, 11)):
            n = math.hypot(bx - ax, by - ay) or 1
            nx, ny = -(by - ay) / n, (bx - ax) / n
            if (mid_x - (ax + bx) / 2) * nx < 0:   # point the normal at the body
                nx, ny = -nx, -ny
            q = lambda x, y, w, k: (x + nx * (w / 2 - k), y + ny * (w / 2 - k))
            d.polygon([q(ax, ay, w0, 1), q(bx, by, w1, 1), q(bx, by, w1, 3), q(ax, ay, w0, 3)], fill=hexc("#221a36"))

    def sleeve_marks(d, e, hnd, side):
        dx, dy = hnd[0] - e[0], hnd[1] - e[1]
        n = math.hypot(dx, dy) or 1
        ux, uy, nx, ny = dx / n, dy / n, -dy / n, dx / n
        cx, cy = hnd[0] - ux * 2.5, hnd[1] - uy * 2.5
        d.line([(cx + nx * 4, cy + ny * 4), (cx - nx * 4, cy - ny * 4)], fill=GOLD)   # cuff, inside the sleeve edge
        mx, my = e[0] + dx * 0.45, e[1] + dy * 0.45
        d.line([(mx + nx * 2 * side, my + ny * 2 * side), (mx + ux * 5 + nx * 3 * side, my + uy * 5 + ny * 3 * side)], fill=FOLD)
        d.point((e[0], e[1] - 1), fill=FOLD_HI)

    # The sceptre is one rigid metal piece: rod, binding, spike, cup, claws and eye are all drawn upright round the
    # rod's axis and turned together by one transform (`Turned`), like the Marshal's spearhead. Drawing the rod as a
    # slanted polygon of its own let it rasterize half a pixel off the head, and the head looked bent (the user's catch).
    TS = lambda q: rot(q, top, p["staff"])
    LEN = 58   # top to butt (32 above the fist, 26 below)

    def staff(c):
        t = Turned(c, TS)
        x, y = top
        t.poly([(x - 1, y), (x + 1, y), (x + 1, y + LEN), (x - 1, y + LEN)], GOLD)
        t.poly([(x - 1.5, y + LEN), (x + 1.5, y + LEN), (x, y + LEN + 4)], GOLD)     # the butt's spike

    def cage(c):   # gold claws holding the stolen eye
        t = Turned(c, TS)
        x, y = top
        t.poly([(x - 5, y - 1), (x + 5, y - 1), (x + 2, y + 3), (x - 2, y + 3)], GOLD)
        t.ell(x - 4, y - 9, x + 4, y - 1, BONE)

    def eye_marks(d):
        t = Turned(d, TS)
        x, y = top
        t.ellipse([x - 2, y - 7, x + 2, y - 3], fill=VIOLET)
        t.point([(x - 0.5, y - 5), (x + 0.5, y - 5)], fill=SOCKET)
        t.point((x - 2, y - 7), fill=GLOW_HI)
        for gx, gy in ((-5, -8), (5, -8), (-6, -4), (6, -4)):
            t.line([(x + gx * 0.6, y - 1), (x + gx, y + gy)], fill=GOLD_SH)
        ex, ey = TS((x, y - 5))   # the light is round: only its centre follows the eye
        if p["glow"]:
            r = 7 + 2 * p["glow"]
            d.ellipse([ex - r, ey - r, ex + r, ey + r], outline=VIOLET)
        if p["glow"] > 1:
            for ang in range(0, 360, 45):
                a = math.radians(ang)
                d.line([(ex + 12 * math.cos(a), ey + 12 * math.sin(a)), (ex + 15 * math.cos(a), ey + 15 * math.sin(a))], fill=GLOW_HI)

    def staff_marks(d):   # the grip binding under the cage
        t = Turned(d, TS)
        x, y = top
        for g in (6, 10, 14, 18):
            t.line([(x - 1, y + g), (x + 1, y + g)], fill=GOLD_SH)

    def hood(c):
        c.poly([b(C - 13, 38), h(C - 11, 20), h(C - 8, 12), h(C - 4, 8), h(C + 3, 8), h(C + 8, 12), h(C + 10, 20), b(C + 12, 38), b(C, 42)], HOOD)

    def hood_marks(d):
        d.polygon([h(C - 7, 15), h(C + 6, 15), h(C + 7, 27), h(C + 4, 33), h(C - 5, 33), h(C - 8, 27)], fill=HOOD_IN)
        d.line([h(C - 7, 15), h(C - 8, 27), h(C - 5, 34)], fill=EMBR)
        d.line([h(C + 6, 15), h(C + 7, 27), h(C + 4, 34)], fill=EMBR)
        d.polygon([h(C + 8, 13), h(C + 10, 20), b(C + 12, 37), b(C + 8, 39), h(C + 8, 27), h(C + 7, 15)], fill=HOOD_R[2])
        d.line([h(C - 9, 14), h(C - 11, 22), b(C - 12, 34)], fill=HOOD_R[0])
        d.line([h(C - 3, 9), h(C + 2, 9)], fill=HOOD_R[0])
        d.line([b(C - 5, 36), b(C - 1, 41), b(C + 4, 36)], fill=FOLD)

    def face(c):
        c.poly([h(C - 5, 15), h(C + 4, 15), h(C + 5, 22), h(C + 3, 28), h(C, 31), h(C - 3, 31), h(C - 6, 28), h(C - 6, 22)], CORPSE)

    def face_marks(d):
        d.line([h(C - 6, 15), h(C + 5, 15)], fill=HOOD_IN)
        for x in (C - 4, C + 1):
            d.rectangle([h(x, 18), h(x + 2, 20)], fill=SOCKET)
            d.point(h(x + 1, 17), fill=CHEEK)
        d.line([h(C - 3, 21), h(C - 3, 27)], fill=BLOOD)
        d.line([h(C + 2, 21), h(C + 2, 25)], fill=BLOOD)
        d.point(h(C + 2, 27), fill=BLOOD)
        d.line([h(C - 5, 24), h(C - 4, 26)], fill=CHEEK)
        d.line([h(C + 4, 24), h(C + 3, 26)], fill=CHEEK)
        d.point([h(C - 0.5, 22), h(C - 0.5, 23)], fill=CHEEK)
        d.line([h(C - 2, 28), h(C + 1, 28)], fill=SOCKET)
        d.point(h(C - 1, 29), fill=CHEEK)

    def clasp(c):
        c.ell(*b(C - 3, 37), *b(C + 2, 42), GOLD)

    def clasp_marks(d):
        d.point([b(C - 1, 39), b(C, 39)], fill=VIOLET)
        d.line([b(C - 11, 38), b(C - 3, 40)], fill=GOLD_SH)
        d.line([b(C + 2, 40), b(C + 10, 38)], fill=GOLD_SH)

    def fist(c):
        x, y = hr
        c.ell(x - 2, y - 2, x + 2, y + 1, CORPSE)

    def palm(c):     # palm and fingers as one shape, shaded and outlined together (loose finger lines read as noise)
        x, y = hl
        c.poly([(x - 2.5, y - 2), (x + 2.5, y - 2), (x + 3, y + 2), (x + 2, y + 6), (x - 1, y + 6), (x - 3, y + 3)], CORPSE)

    def hand_marks(d):
        x, y = hr
        d.line([(x - 2, y - 1), (x + 2, y - 1)], fill=CHEEK)
        d.point([(x - 2, y + 1), (x, y + 1), (x + 2, y + 1)], fill=CHEEK)
        x, y = hl
        for fx in (-1, 1):                         # the gaps between three fingers, in the skin's shadow
            d.line([(x + fx, y + 3), (x + fx, y + 5)], fill=CHEEK)
        if p["palm"]:
            r = p["palm"]
            d.ellipse([x - r, y - 5 - 2 * r, x + r, y - 4], fill=VIOLET)
            d.point((x, y - 5 - r), fill=GLOW_HI)

    def crown_at(c, at_):
        c.poly([at_(C - 9, 10), at_(C + 8, 10), at_(C + 8, 13), at_(C - 9, 13)], GOLD)
        for x, t in ((-8, 4), (-4, 6), (-0.5, 9), (3, 6), (7, 4)):
            c.poly([at_(C + x - 1.5, 11), at_(C + x + 1.5, 11), at_(C + x, 10 - t)], GOLD)

    def crown_marks(d, at_):
        d.point([at_(C - 1, 11), at_(C, 11)], fill=VIOLET)
        d.point([at_(C - 6, 11), at_(C + 5, 11)], fill=hexc("#c8213c"))
        d.line([at_(C - 9, 13), at_(C + 8, 13)], fill=GOLD_SH)
        if p["crown_glow"]:
            cx, cy = at_(C - 0.5, 6)
            r = 9 + 3 * p["crown_glow"]
            d.ellipse([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6], outline=VIOLET)
            if p["crown_glow"] > 1:
                for k in range(0, 360, 60):
                    a = math.radians(k)
                    d.point((cx + (r + 3) * math.cos(a), cy + (r + 3) * 0.6 * math.sin(a)), fill=GLOW_HI)

    def smear(d):   # the stolen eye's light left along the swing (weapon magic keeps a coloured trail)
        pts = [b(*q) for q in p["smear"]]
        d.line(pts, fill=hexc("#6e2fbf"), width=2)
        d.line(pts[len(pts) // 2:], fill=VIOLET, width=1)   # brighter near the gem

    # The sceptre is always in front of him, nothing of his covers it but the fist that holds it (the user's call).
    # Its arm stays beside him unless it swings across (`staff_front`).
    arm_r = [lambda c: sleeve(c, sh_r, er, hr), ("raw", lambda d: (sleeve_shadow(d, sh_r, er, hr), sleeve_marks(d, er, hr, 1)))]
    items = [robe, ("raw", robe_marks), stole, ("raw", stole_marks),
             lambda c: sleeve(c, sh_l, el, hl), ("raw", lambda d: (sleeve_shadow(d, sh_l, el, hl), sleeve_marks(d, el, hl, -1)))]
    body = [hood, ("raw", hood_marks), face, ("raw", face_marks), clasp, ("raw", clasp_marks)]
    items += body + arm_r if p["staff_front"] else arm_r + body
    items += [palm]
    if p["smear"]:
        items += [("raw", smear)]
    items += [staff, ("raw", staff_marks), cage, ("raw", eye_marks), fist, ("raw", hand_marks)]
    if p["crown"] is None:
        items += [lambda c: crown_at(c, h), ("raw", lambda d: crown_marks(d, h))]
    img = build(W, H, items)
    if p["ash"] > 0:
        img = sov_crumble(img, p["ash"], OY)
    extra = []
    if p["pile"] > 0:   # the heap of ash under where he hung
        pw, ph = 6 + 22 * p["pile"], 1 + 6 * p["pile"]
        extra.append(lambda c: c.poly([F_(C - pw, SOV_FLOOR), F_(C - pw * 0.6, SOV_FLOOR - ph * 0.7), F_(C - pw * 0.15, SOV_FLOOR - ph),
                                       F_(C + pw * 0.3, SOV_FLOOR - ph * 0.9), F_(C + pw * 0.7, SOV_FLOOR - ph * 0.5),
                                       F_(C + pw, SOV_FLOOR)], ASH))
    if p["crown"] is not None:   # off his head: drawn where it is, turned as a shape
        cx, cy, ang = p["crown"]
        def ca(x, y):
            q = rot((x - C, y - 10), (-0.5, 1.5), ang)
            return (q[0] + cx + OX, q[1] + cy + OY)
        extra += [lambda c: crown_at(c, ca), ("raw", lambda d: crown_marks(d, ca))]
        if cy >= 106 and p["pile"] > 0:   # landed: ash heaped over the foot of its band
            AR = RAMPS[ASH]
            extra.append(("raw", lambda d: [d.point(ca(x, 13), fill=AR[(int(x) // 2) % 2]) for x in range(C - 9, C + 9, 2)]))
    if extra:
        top = build(W, H, extra)
        img.alpha_composite(top)
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


ASH = ramp("#9a929e", "#6c6474", "#443e4c")


def sov_crumble(img, ash, OY):
    """He crumbles from the top down: everything above the line is gone, a ragged band at the line turns to ash, and
    ash falls from it, thinner the further it falls (deterministic: the same frame always comes out the same)."""
    import random
    from PIL import ImageDraw as _D
    px = img.load()
    W, H = img.size
    cut = OY - 6 + ash * (SOV_FLOOR + 8)
    rnd = random.Random(7)
    lo, hi = W, 0
    for y in range(H):
        for x in range(W):
            if px[x, y][3]:
                lo, hi = min(lo, x), max(hi, x)
    edge = [cut + rnd.uniform(-2, 2) for _ in range(W)]
    tones = [hexc("#9a929e"), hexc("#6c6474"), hexc("#443e4c")]
    for x in range(W):
        for y in range(H):
            if not px[x, y][3]:
                continue
            if y < edge[x]:
                px[x, y] = (0, 0, 0, 0)
            elif y < edge[x] + 3 and (x + y) % 2 == 0:   # the crumbling band: ash, dithered
                px[x, y] = tones[(x * 7 + y) % 3]
    d = _D.Draw(img)
    for k in range(70):   # falling ash
        x = rnd.uniform(lo, hi)
        fall = rnd.uniform(0, 1) ** 2 * 40
        y = cut + 2 + fall
        if y < OY + SOV_FLOOR - 1 and rnd.random() > fall / 50:
            d.point((x + fall * 0.15, y), fill=tones[k % 3])
    return img


def sov_still():
    """The still sprite (Mobs/eyeless_sovereign.png): idle frame 0."""
    return trim(sov_frame(sov_pose()))


def sov_idle():
    """He floats: the whole figure rises and sinks 1 px, the hem and its smoke stir."""
    bob = (0, -1, -1, 0)
    return [(sov_pose(wave=k / 4, body=(0, bob[k])), 260) for k in range(4)]


def sov_gem(grip, staff):
    """Where the stolen eye is (local) for a fist at `grip` and a sceptre tilt: for the trail of a swing."""
    top, _ = pole_axis((grip[0] - 0.5, grip[1]), staff, 32, 26)
    a = math.radians(staff)
    return (top[0] + 5 * math.sin(a), top[1] - 5 * math.cos(a))


def sov_walk():
    """He glides, never steps: leaning a pixel into the way he goes (left), the hem and its smoke trailing behind."""
    bob = (0, -1, 0, 1)
    return [(sov_pose(wave=k / 4 * 2, body=(-1, bob[k]), head=(-1, 0), trail=3, free=(28, 67), grip=(75, 63)), 120)
            for k in range(4)]


def sov_strike():
    """Sceptre blow (hold 2): the sceptre rises behind his shoulder, the eye flares, then sweeps down across him to his
    front (left), leaving a violet trail; then back to rest."""
    up = dict(grip=(75, 30), grip_elbow=(72, 44), staff=30, glow=1)
    mid, hit = dict(grip=(55, 46), staff=-50), dict(grip=(40, 62), staff=-100)

    def arc(a, b, t0=0.0, n=8):   # the gem's own path between two poses, sampled: a smooth curve, never a polyline
        return [sov_gem((a["grip"][0] + (b["grip"][0] - a["grip"][0]) * t, a["grip"][1] + (b["grip"][1] - a["grip"][1]) * t),
                        a["staff"] + (b["staff"] - a["staff"]) * t) for t in (t0 + (1 - t0) * k / n for k in range(n + 1))]
    g = [arc(up, mid, 0.4), arc(mid, hit, 0.0)]
    return [
        (sov_pose(grip=(76, 56), grip_elbow=(67, 47), staff=15), 120),
        (sov_pose(grip=(76, 40), grip_elbow=(70, 46), staff=25, body=(1, -1)), 140),
        (sov_pose(body=(1, -2), **up), 260),                                              # hold
        (sov_pose(grip=(55, 46), grip_elbow=(64, 46), staff=-50, glow=2, staff_front=True, smear=g[0], body=(0, -1)), 60),
        (sov_pose(grip=(40, 62), grip_elbow=(54, 52), staff=-100, glow=2, staff_front=True, smear=g[1], body=(-2, 1), head=(-1, 1)), 200),
        (sov_pose(grip=(44, 64), grip_elbow=(56, 54), staff=-90, glow=1, staff_front=True, body=(-1, 1)), 140),
        (sov_pose(grip=(68, 64), grip_elbow=(62, 52), staff=-20), 140),
        (sov_pose(grip=(76, 61), staff=0, body=(0, -1)), 120),
    ]


def sov_gaze():
    """Stolen Gaze (hold 2-3): the sceptre goes up over his head, the eye blazes and stares (the beams are the
    game's); the free hand opens to the side."""
    hi = dict(grip=(71, 16), grip_elbow=(68, 26), free=(20, 50), free_elbow=(26, 46), palm=1)
    return [
        (sov_pose(grip=(74, 50), grip_elbow=(66, 44), glow=1), 140),
        (sov_pose(grip=(72, 30), grip_elbow=(68, 36), free=(24, 58), glow=1, body=(0, -1)), 140),
        (sov_pose(glow=2, body=(0, -2), **hi), 200),                                      # hold
        (sov_pose(glow=1, body=(0, -3), **hi), 200),                                      # hold
        (sov_pose(glow=2, body=(0, -3), **dict(hi, free=(18, 66), free_elbow=None, palm=0)), 240),
        (sov_pose(grip=(73, 44), grip_elbow=(66, 44), glow=1, body=(0, -1)), 160),
        (sov_pose(), 160),
    ]


def sov_blind():
    """Gaze of the Blind (hold 2-3): the free hand rises over his head, violet fire in the palm, and is flung down to
    send the blows onto their marks."""
    up = dict(free=(22, 14), free_elbow=(26, 26))
    return [
        (sov_pose(free=(24, 56), palm=1), 140),
        (sov_pose(free=(20, 34), free_elbow=(24, 46), palm=1, body=(0, -1)), 140),
        (sov_pose(palm=2, body=(0, -2), glow=1, **up), 200),                               # hold
        (sov_pose(palm=1, body=(0, -2), glow=1, **up), 200),                               # hold
        (sov_pose(free=(16, 60), free_elbow=(20, 46), palm=2, body=(0, 1), head=(0, 1)), 80),
        (sov_pose(free=(20, 72), palm=0, body=(0, 1)), 220),
        (sov_pose(free=(26, 68)), 160),
    ]


def sov_grasp():
    """Grasp of the Blind (hold 2): he rises, lifts the sceptre and drives its butt down at the floor ahead; the free
    hand claws low (the hands from the floor are the game's)."""
    return [
        (sov_pose(grip=(75, 56), grip_elbow=(66, 46)), 120),
        (sov_pose(grip=(74, 44), grip_elbow=(66, 42), body=(0, -2), free=(26, 60)), 140),
        (sov_pose(grip=(74, 38), grip_elbow=(66, 40), body=(0, -4), free=(24, 56), palm=1, glow=1), 260),   # hold
        (sov_pose(grip=(73, 74), grip_elbow=(66, 58), body=(0, 4), head=(0, 1), free=(18, 78), free_elbow=(24, 60), palm=2, glow=2), 60),
        (sov_pose(grip=(73, 74), grip_elbow=(66, 58), body=(0, 4), head=(0, 1), free=(18, 78), free_elbow=(24, 60), palm=1, glow=1), 240),
        (sov_pose(grip=(75, 66), body=(0, 2), free=(24, 70)), 160),
        (sov_pose(), 160),
    ]


def sov_whispers():
    """Crown of Whispers (hold 2-3): both arms spread wide, the crown lights up, a ring of whispers bursts round him
    (the push is the game's)."""
    wide = dict(free=(12, 46), free_elbow=(24, 42), grip=(84, 48), grip_elbow=(72, 42), staff=15)
    return [
        (sov_pose(free=(22, 60), grip=(78, 58), crown_glow=1), 140),
        (sov_pose(body=(0, -1), crown_glow=1, palm=1, **wide), 160),
        (sov_pose(body=(0, -2), crown_glow=2, palm=1, **wide), 200),                       # hold
        (sov_pose(body=(0, -2), crown_glow=1, palm=1, **wide), 200),                       # hold
        (sov_pose(body=(0, -4), head=(0, -1), crown_glow=2, palm=2, glow=2,
                  **dict(wide, free=(8, 40), free_elbow=(22, 38), grip=(88, 42), grip_elbow=(74, 38), staff=20)), 260),
        (sov_pose(body=(0, -1), free=(22, 62), grip=(78, 58)), 160),
        (sov_pose(), 160),
    ]


def sov_eyes():
    """Open Eyes (hold 2-4, the summon): palms turned out low at his sides, the eye sewn on his stole opens and the
    sceptre's eye blazes."""
    open_ = dict(free=(16, 62), free_elbow=(24, 50), grip=(80, 60), grip_elbow=(70, 50))
    return [
        (sov_pose(free=(22, 64), grip=(78, 61)), 140),
        (sov_pose(palm=1, glow=1, **open_), 160),
        (sov_pose(palm=1, glow=1, stole_eye=1, body=(0, -1), **open_), 200),               # hold
        (sov_pose(palm=2, glow=2, stole_eye=1, body=(0, -2), **open_), 200),               # hold
        (sov_pose(palm=1, glow=1, stole_eye=1, body=(0, -1), **open_), 200),               # hold
        (sov_pose(palm=2, glow=2, stole_eye=1, body=(0, -3), head=(0, -1), **open_), 240),
        (sov_pose(stole_eye=1, free=(24, 64), grip=(77, 61)), 160),
        (sov_pose(), 160),
    ]


def sov_death():
    """Crumbles to ash where he hangs (the user's call): a recoil, the eye goes out, he sags, then turns to ash from
    the crown down, the crown drops onto the heap of ash, and it all fades."""
    sag = dict(body=(0, 3), head=(0, 2), grip=(74, 66), free=(27, 70))
    frames = [(sov_pose(body=(2, -1), head=(1, -1), glow=2), 200),
              (sov_pose(glow=1, **sag), 300),
              (sov_pose(**sag), 900)]
    # the crown is lifted off the crumbling head before the ash line reaches it (or it would crumble too), drops onto
    # the heap, bounces once and settles tilted on its top
    # it lands level on the top of the heap with its band sunk a pixel into the ash: tilted, half of it hung in the
    # air over the heap's slope (the user's catch)
    fall = {0: (48, 15, 0), 1: (48, 21, 8), 2: (48, 44, 20), 3: (47, 78, 30), 4: (45, 107, 0), 5: (45, 104, -8),
            6: (45, 107, 0), 7: (45, 107, 0)}
    for k in range(8):
        ash = 0.1 + 0.9 * (k + 1) / 8
        frames.append((sov_pose(ash=ash, pile=(k + 1) / 8, crown=fall.get(k), **sag), 250))
    rest = dict(ash=1.0, pile=1.0, crown=(45, 107, 0), **sag)
    frames += [(sov_pose(**rest), 700)]
    frames += [(sov_pose(alpha=a, **rest), 300) for a in (0.7, 0.4, 0.15)]
    frames += [(sov_pose(alpha=0.0, **rest), 300)]
    return frames


SOVEREIGN = ("EyelessSovereign", "eyeless_sovereign", sov_frame,
             {"idle": sov_idle, "walk": sov_walk, "strike": sov_strike, "gaze": sov_gaze, "blind": sov_blind,
              "grasp": sov_grasp, "whispers": sov_whispers, "eyes": sov_eyes, "death": sov_death})


# ---------------------------------------------------------------- Ashen Stag (2-1), posable

# A great red deer burnt to charcoal (concept B, the user's pick: Art/Concepts/Bosses/stag2_B_detailed.png). Profile,
# facing left. Glowing cracks follow his muscles, a heart smoulders through the chest, his antlers burn at the tips.
# Local coordinates are the concept's (floor on y 106). Every body-attached point goes through BT (body shift and
# tilt about `pivot`), head-attached ones through HT (BT and the head's own turn about the poll); legs are solved from
# the body to hooves set on the floor (IK: the front knee folds forward, the hock always points back).
STAG_FLOOR = 106
# leg: (top on the body, joint, fetlock, hoof) at rest; the shoulder/hip above `top` is hidden under the body
STAG_LEGS = {
    "near_front": ((42, 58), (41, 72), (42, 86), (41, 98), (39, 102), -1),
    "near_hind": ((84, 58), (87, 67), (95, 84), (92, 98), (90, 102), 1),
}
STAG_FAR = {"far_front": ("near_front", 7), "far_hind": ("near_hind", -7)}
STAG_ANTLERS = [
    ([(22, 13), (26, 4), (32, -6), (40, -14), (46, -22)], 1.7, 1.0),  # main beam, up and back
    ([(24, 9), (17, 5), (11, 5)], 1.1, 0.6),                           # brow tine, forward over the face
    ([(27, 2), (20, -3), (15, -3)], 1.0, 0.6),                         # bez tine
    ([(33, -7), (29, -15), (28, -21)], 1.0, 0.6),                      # trez
    ([(42, -16), (50, -18), (56, -22)], 0.9, 0.5),                     # crown, back
    ([(44, -19), (43, -27)], 0.9, 0.5),                                # crown, up
]
STAG_TIPS = [(11, 5), (15, -3), (28, -21), (56, -22), (43, -27), (46, -22)]
STAG_POLL = (24, 24)        # where the head turns on the neck

STAG_IDLE = dict(
    body=(0, 0),         # shift of the body (and everything on it)
    tilt=0,              # the body's turn about `pivot` (deg): + the front goes down, - it rises (rearing)
    pivot=(90, 102),     # local point the body turns about (the hind hooves when rearing)
    head=(0, 0),         # extra shift of the head
    nod=0,               # the head's turn about the poll (deg, + = muzzle down)
    feet=None,           # per leg {name: (dx, lift)} from the rest hoof
    tail=0,              # the tail tuft flicks up (px)
    breathe=0,           # the barrel swells (px)
    glow=1,              # the cracks and heart: 0 dim, 1 glowing, 2 blazing
    flame=1.0,           # size of the flames on the antler tips
    flick=0.0,           # flame and spark phase (0..1)
    trail=None,          # speed lines behind him (a charge): length px
    burst=0,             # Falling Embers: a spray of embers flung up off the antlers (0 none, 1)
    antlers=None,        # the death: the antlers off his head, (dx, dy, deg) about their base; "rest" as a 4th item
                         # lays them on the floor (lowest point on it)
    burn=0.0,            # the death: fire takes him (0 .. 1)
    alpha=1.0,
)


def stag_pose(**over):
    p = dict(STAG_IDLE)
    p.update(over)
    return p


def stag_frame(p, W=150, H=170, OX=22, OY=63):   # H: the floor on the last row, room above for rearing and antlers
    from act2 import CHAR, EMB, EMB_HI
    COAL = ramp("#6e6474", "#4a4250", "#2a2430")         # charcoal coat: a step over the dark arenas so he reads
    COAL_F = ramp("#4e4656", "#322c38", "#1c1820")
    ANT = ramp("#7a6e68", "#4a4048", "#2a2430")
    ANT_F = ramp("#4e4650", "#2e2834", "#18141c")
    FIRE = ramp("#fff2b0", "#ffb04a", "#e0561c")
    EMB_DK, SMOKE_C, SMOKE_F = hexc("#a83a14"), hexc("#5a5260"), hexc("#3e3844")
    CR, FR = RAMPS[COAL], RAMPS[FIRE]
    bx, by = p["body"]
    piv = (p["pivot"][0] + OX, p["pivot"][1] + OY)

    def BT(x, y):
        return rot((x + bx + OX, y + by + OY), piv, -p["tilt"])   # facing left: - tilt lifts the front (rearing)

    def HT(x, y):
        q = rot((x + p["head"][0], y + p["head"][1]), STAG_POLL, -p["nod"])   # + nod: muzzle down, antlers forward
        return BT(*q)

    F = lambda x, y: (x + OX, y + OY)
    feet = p["feet"] or {}

    base = HT(23, 14)
    if p["antlers"]:
        adx, ady, aang = p["antlers"][:3]
        def AT(x, y):
            q = rot(HT(x, y), base, aang)
            return (q[0] + adx, q[1] + ady)
        if len(p["antlers"]) > 3:   # lying: the main beam level on the floor (tines up), sunk a pixel into the ash
            b0, b1 = HT(*STAG_ANTLERS[0][0][0]), HT(*STAG_ANTLERS[0][0][-1])
            aang = -math.degrees(math.atan2(b1[1] - b0[1], b1[0] - b0[0]))
            low = max(AT(x, y)[1] for x, y in STAG_ANTLERS[0][0]) + STAG_ANTLERS[0][1]
            sh_ = OY + STAG_FLOOR + 1 - low
            AT0 = AT
            AT = lambda x, y: (AT0(x, y)[0], AT0(x, y)[1] + sh_)
    else:
        AT = HT

    def solve(name, dx_far=0):
        top0, j0, fet0, hoof0, _, bend = (STAG_LEGS[name][1], STAG_LEGS[name][2], STAG_LEGS[name][3],
                                            STAG_LEGS[name][4], None, STAG_LEGS[name][5])
        sh0 = STAG_LEGS[name][0]
        key = name if not dx_far else [k for k, v in STAG_FAR.items() if v[0] == name and v[1] == dx_far][0]
        dx, lift = feet.get(key, (0, 0))
        hoof = F(hoof0[0] + dx_far + dx, hoof0[1] - lift)
        fold = min(1.0, lift / 10)
        fet = (hoof[0] + (fet0[0] - hoof0[0]) + 3 * fold * (1 if bend < 0 else 0), hoof[1] + (fet0[1] - hoof0[1]) + fold)
        top = BT(top0[0] + dx_far, top0[1])
        l1, l2 = math.dist(top0, j0), math.dist(j0, fet0)
        j = ik(top, fet, l1, l2, bend)
        return BT(sh0[0] + dx_far, sh0[1]), top, j, fet, hoof, fold

    def draw_leg(c, name, col, dx_far=0):
        sh, top, j, fet, hoof, fold = solve(name, dx_far)
        wide = (7, 5, 3.5, 3, 2.6) if "front" in name else (9, 6, 3.5, 3, 2.6)
        for (a, b), (w0, w1) in zip(zip((sh, top, j, fet), (top, j, fet, hoof)), zip(wide, wide[1:])):
            slab(c, a, b, w0, w1, col)

    def draw_hoof(c, name, col, dx_far=0):
        _, _, _, fet, hoof, fold = solve(name, dx_far)
        ang = math.degrees(math.atan2(hoof[1] - fet[1], hoof[0] - fet[0])) - math.degrees(math.atan2(4, -2))
        pts = [(-3, -4), (1, -4), (2, 0), (-4, 0)]
        c.poly([rot((hoof[0] + x + 0.5, hoof[1] + y + 4), (hoof[0], hoof[1]), ang) for x, y in pts], col)

    def legs_far(c):
        draw_leg(c, "near_front", COAL_F, 7)
        draw_leg(c, "near_hind", COAL_F, -7)

    def hooves_far(c):
        draw_hoof(c, "near_front", hexc("#1c1820") and RAMPS[COAL_F][1] and COAL_F, 7)
        draw_hoof(c, "near_hind", COAL_F, -7)

    def legs_near(c):
        draw_leg(c, "near_front", COAL)
        draw_leg(c, "near_hind", COAL)

    def hooves_near(c):
        draw_hoof(c, "near_front", CHAR)
        draw_hoof(c, "near_hind", CHAR)

    def antler(c, col, off):
        for pts, r0, r1 in STAG_ANTLERS:
            tube(c, [AT(x + off[0], y + off[1]) for x, y in pts], r0 * (0.9 if off[0] else 1), r1 * (0.9 if off[0] else 1), col, 24)

    def body(c):   # barrel, shoulder, haunch and neck in one part: no seam where the neck meets the shoulder
        t = Turned(c, lambda q: BT(*q))
        s = p["breathe"]
        t.poly([(36, 46), (48, 37), (58, 39 - s), (68, 41 - s), (82, 40), (92, 41), (98, 45), (101, 50), (102, 56),
                (100, 62), (95, 67), (87, 69), (78, 68 + s), (68, 70 + s), (56, 71 + s), (44, 69), (36, 62)], COAL)
        t.ell(32, 42, 52, 70, COAL)        # shoulder mass
        t.ell(80, 42, 102, 68, COAL)       # haunch
        tl = p["tail"]
        t.poly([(98, 45), (104, 43 - tl), (102, 51 - tl * 0.5)], COAL)
        c.poly([BT(34, 62), BT(30, 50), BT(22, 36), HT(18, 26), HT(28, 20), BT(38, 30), BT(50, 40), BT(46, 56)], COAL)

    def ruff(c):   # the shaggy mane under the throat
        c.poly([HT(18, 30), BT(26, 32), BT(32, 42), BT(36, 54), BT(33, 62), BT(31, 56), BT(28, 63), BT(26, 54), BT(23, 58),
                BT(22, 48), BT(18, 50), BT(19, 40)], COAL_F)

    def head(c):
        t = Turned(c, lambda q: HT(*q))
        t.ell(10, 12, 28, 26, COAL)
        t.poly([(12, 14), (0, 20), (-2, 24), (0, 27), (10, 28), (18, 26)], COAL)   # long muzzle
        t.poly([(26, 14), (35, 8), (37, 11), (30, 18)], COAL)                        # ear, laid back

    g = p["glow"]
    core, rim, hot = ((EMB_DK, hexc("#6a2410"), EMB) if g == 0 else (EMB, EMB_DK, EMB_HI) if g == 1 else (EMB_HI, EMB, hexc("#fffbe0")))

    def crack(d, T, pts, hotspot=True):
        q = [T(*pt) for pt in pts]
        for a, b in zip(q, q[1:]):   # the rim a pixel to the right, then the hot core
            d.line([(a[0] + 1, a[1]), (b[0] + 1, b[1])], fill=rim)
        d.line(q, fill=core)
        if hotspot:
            d.point(q[len(q) // 2], fill=hot)

    def body_marks(d):
        for pts in (((44, 44), (47, 50), (46, 56), (48, 62)), ((54, 48), (58, 53), (62, 52), (66, 57), (70, 56)),
                    ((58, 61), (64, 64), (70, 63)), ((84, 46), (88, 51), (87, 57), (90, 62)), ((94, 50), (97, 56)),
                    ((30, 38), (33, 44), (32, 50))):
            crack(d, BT, pts)
        cx, cy = BT(40, 58)    # the heart smoulders through the chest
        r = 3 + (g > 1)
        d.ellipse([cx - r, cy - r + 1, cx + r, cy + r], fill=rim)
        d.ellipse([cx - 2, cy - 1, cx + 1, cy + 2], fill=core)
        d.point((cx - 1, cy), fill=hot)
        for x, y in ((40, 39), (44, 38), (48, 38), (52, 38), (60, 40), (66, 41), (74, 41), (80, 40), (88, 41), (94, 43), (30, 27), (34, 33)):
            d.point(BT(x, y + 1), fill=CR[0])          # lit charred ridge along the back and neck
        for x, y in ((50, 37), (56, 38), (70, 40), (84, 39)):
            d.line([BT(x, y), BT(x - 1, y - 2)], fill=CR[1])   # burnt tufts off the back
        for x, y in ((22, 50), (26, 55), (29, 60), (33, 61)):
            d.line([BT(x, y), BT(x - 1, y + 3)], fill=CR[2])   # mane tufts
        d.point([BT(26, 57), BT(32, 62)], fill=core)

    def leg_marks(d):
        for name in ("near_front", "near_hind"):
            sh, top, j, fet, hoof, _ = solve(name)
            a, b = (top, j) if "front" in name else (j, fet)
            d.line([(a[0] + (b[0] - a[0]) * 0.3, a[1] + (b[1] - a[1]) * 0.3), (a[0] + (b[0] - a[0]) * 0.65, a[1] + (b[1] - a[1]) * 0.65)], fill=core)
            d.point(j, fill=CR[0])                                  # the knee / hock catches the light
            d.line([(hoof[0] - 1, hoof[1] + 1), (hoof[0] - 1, hoof[1] + 4)], fill=hexc("#0c0a10"))   # split hoof
        for name, dxf in (("near_front", 7), ("near_hind", -7)):
            sh, top, j, fet, hoof, _ = solve(name, dxf)
            a, b = (top, j) if "front" in name else (j, fet)
            d.line([(a[0] + (b[0] - a[0]) * 0.35, a[1] + (b[1] - a[1]) * 0.35), (a[0] + (b[0] - a[0]) * 0.6, a[1] + (b[1] - a[1]) * 0.6)], fill=rim)

    def head_marks(d):
        crack(d, HT, ((24, 28), (27, 33)))
        d.line([HT(2, 21), HT(10, 16)], fill=CR[0])                    # lit ridge down the muzzle
        d.point([HT(13, 18), HT(14, 18)], fill=hot)                    # the eye, a coal
        d.point(HT(12, 18), fill=core)
        d.point(HT(0, 23), fill=core)                                  # glowing nostril
        d.line([HT(1, 26), HT(8, 27)], fill=hexc("#140e1c"))
        ex, ey = HT(14, 15)                                            # a thread of smoke off the eye, rising
        for k in range(4):
            d.point((ex + (k % 2) - (p["flick"] > 0.5), ey - 3 * k), fill=SMOKE_C if k < 2 else SMOKE_F)

    def antler_marks(d):
        for pts, r0, r1 in STAG_ANTLERS:                               # ember pocks along the antlers
            for k in range(1, len(pts) - 1):
                if (pts[k][0] * 3 + pts[k][1]) % 10 < 7:
                    d.point(AT(*pts[k]), fill=core)

    def flames(d):   # fire rises: the tongues stand up in the world, whatever the head does
        for i, (x, y) in enumerate(STAG_TIPS):
            tx, ty = AT(x, y)
            if ty > OY + STAG_FLOOR - 2:   # a tip in the ash does not burn
                continue
            ph = (p["flick"] + i * 0.37) % 1.0
            lean = (-1, 0, 1, 0)[int(ph * 4)]
            hgt = p["flame"] * (5 + (1 if ph < 0.5 else 0))
            if hgt <= 0:
                continue
            d.polygon([(tx - 2, ty + 1), (tx + 2, ty + 1), (tx + 2, ty - 1), (tx + 1 + lean, ty - hgt * 0.7), (tx + lean * 1.5, ty - hgt),
                       (tx - 0.5 + lean, ty - hgt * 0.5), (tx - 2, ty - 2)], fill=FR[2])
            d.polygon([(tx - 1, ty + 1), (tx + 1, ty + 1), (tx + 1, ty - 1), (tx + lean * 0.5, ty - hgt * 0.7), (tx - 1, ty - 1)], fill=FR[1])
            d.line([(tx, ty), (tx, ty - 1)], fill=FR[0])
        # sparks: they come off the burning tips, the cracks along the back and the heart, drift up swaying, and cool
        # from white-hot to dark red before they go out (the user asked for more of them)
        src = [AT(*t) for t in STAG_TIPS] + [BT(x, y) for x, y in ((48, 38), (58, 40), (70, 41), (84, 40), (94, 43), (40, 56), (32, 40))]
        for i in range(22):
            ph = (p["flick"] + i * 0.618) % 1.0
            if ph > 0.92:
                continue
            ox, oy = src[(i * 5) % len(src)]
            rise = ph * (14 + (i % 4) * 4)
            x = ox + math.sin(ph * math.tau + i) * (1 + i % 2) + (i % 3) - 1
            col = FR[0] if ph < 0.25 else EMB if ph < 0.55 else EMB_DK if ph < 0.8 else hexc("#6a2410")
            d.point((x, oy - 3 - rise), fill=col)
            if ph < 0.15 and i % 3 == 0:   # a fresh one is a pair of pixels
                d.point((x, oy - 2 - rise), fill=EMB)
        if p["burst"]:   # embers flung up off the antlers, big and hot, fanning out
            for i in range(14):
                tx, ty = AT(*STAG_TIPS[i % len(STAG_TIPS)])
                a = math.radians(-90 + (i - 7) * 11)
                r = 8 + (i * 7) % 13 + 6 * p["burst"]
                x, y = tx + r * math.cos(a), ty + r * math.sin(a)
                d.rectangle([x, y, x + 1, y + 1], fill=FR[1] if i % 3 else FR[0])
                d.point((x - math.cos(a) * 2, y - math.sin(a) * 2), fill=EMB_DK)

    def speed(d):   # a charge: straight lines in his own shadow tone in the air behind him (above the back)
        n = p["trail"]
        for k, (y, x0) in enumerate(((44, 104), (54, 106), (64, 104))):
            a = BT(x0, y)
            d.line([a, (a[0] + n - 4 * k, a[1])], fill=CR[2])

    ants = [lambda c: antler(c, ANT_F, (10, 2)), lambda c: antler(c, ANT, (0, 0)), ("raw", antler_marks)]
    figure = [legs_far, hooves_far, legs_near, hooves_near, body, ("raw", body_marks), ruff, head, ("raw", head_marks), ("raw", leg_marks)]
    if p["trail"]:
        figure.insert(0, ("raw", speed))
    if p["antlers"] or p["burn"]:   # the death: the body burns, the antlers are drawn on their own and are left
        img = build(W, H, figure)
        img = stag_burn(img, p["burn"], p["flick"], OY + STAG_FLOOR, OX + 66, BT(40, 58))
        img.alpha_composite(build(W, H, ants + [("raw", flames)]))
    else:
        img = build(W, H, ants[:1] + figure[:4] + figure[4:] + ants[1:] + [("raw", flames)])
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def stag_burn(img, burn, flick, floor, cx, heart):
    """He burns up from inside (the user's call; not a horizontal line eating him top-down, the user turned that
    down). A burn field over his pixels: distance from the smouldering heart, plus lumpy noise, plus a little height
    (fire climbs). Where the field is under the burn level he is gone; just above it the edge glows white-yellow-
    orange; a bit further the coat turns to scattered coals. Holes open in the chest and spread through him, the legs
    go last. Pixel flames stand on every burning edge that faces up, and smoke rises. A heap of ash grows below."""
    import numpy as np
    FW, FY, FO, FR_, FD = (hexc("#fffbe0"), hexc("#ffe08a"), hexc("#ffb04a"), hexc("#e0561c"), hexc("#a83a14"))
    COALS = [hexc("#6a2410"), hexc("#a83a14"), hexc("#ff8a3a"), hexc("#ffe08a")]
    SMOKE = [hexc("#4a4250"), hexc("#3a3440")]
    a = np.array(img)
    H, W = a.shape[:2]
    op = a[..., 3] > 0
    d0 = None
    if op.any():
        # lumpy value noise: a coarse random grid, bilinear (deterministic)
        g = np.array([[((gx * 92837111) ^ (gy * 689287499)) % 1000 / 1000 for gx in range(W // 7 + 2)] for gy in range(H // 7 + 2)])
        yy, xx = np.mgrid[0:H, 0:W]
        fx, fy = xx / 7, yy / 7
        x0, y0 = fx.astype(int), fy.astype(int)
        tx, ty = fx - x0, fy - y0
        noise = (g[y0, x0] * (1 - tx) * (1 - ty) + g[y0, x0 + 1] * tx * (1 - ty) + g[y0 + 1, x0] * (1 - tx) * ty
                 + g[y0 + 1, x0 + 1] * tx * ty)
        ys = np.nonzero(op.any(axis=1))[0]
        top = ys[0]
        dist = np.hypot(xx - heart[0], yy - heart[1])
        f = 0.35 * dist / dist[op].max() + 0.5 * noise + 0.15 * (yy - top) / max(1, floor - top)
        f = (f - f[op].min()) / (f[op].max() - f[op].min())
        L = -0.06 + 1.12 * max(0.0, (burn - 0.08) / 0.92)     # the burn level: 0 untouched .. past 1 all gone
        lum = a[..., :3].astype(int).sum(axis=2)
        coal = op & (f < L + 0.35) & ((((xx * 73856093) ^ (yy * 19349663)) % 997) / 997 < 0.55)
        for y, x in zip(*np.nonzero(coal)):
            a[y, x, :3] = COALS[min(3, int(lum[y, x] / 200))][:3]
        band = op & (f >= L) & (f < L + 0.07)
        k = np.clip(((f - L) / 0.07 * 4).astype(int), 0, 3)
        for y, x in zip(*np.nonzero(band)):
            a[y, x, :3] = (FY, FO, FR_, FD)[k[y, x]][:3]
        a[op & (f < L), 3] = 0
        d0 = band
    out = Image.fromarray(a)
    d = ImageDraw.Draw(out)
    if d0 is not None and burn > 0.08:
        left = a[..., 3] > 0
        rnd = random.Random(int(flick * 1000) + 7)
        size = 1.0 if burn < 0.85 else max(0.35, (1.0 - burn) / 0.15)
        for y, x in zip(*np.nonzero(d0 & left)):
            if y == 0 or left[y - 1, x]:
                continue                                    # flames stand only on edges that face up
            n = 0.6 * math.sin(x * 0.45 + y * 0.3 + flick * 9.1) + 0.4 * math.sin(x * 1.1 - flick * 13.7)
            h = int((1 + 9 * max(0.0, n + 0.2) ** 1.2) * size + rnd.random() * 1.5)
            for kk in range(h):
                t = kk / max(1, h)
                col = FY if t < 0.4 else FO if t < 0.7 else FR_ if t < 0.9 else FD
                if h > 7 and t < 0.3:
                    col = FW
                d.point((x, y - 1 - kk), fill=col)
            if h > 7 and rnd.random() < 0.3:                # a bit of flame breaking off the tip
                yb = y - h - 2 - rnd.random() * 4
                d.point((x, yb), fill=FO)
                d.point((x, yb - 1), fill=FR_)
            if rnd.random() < 0.12:                          # smoke over the fire
                d.point((x + rnd.choice((-1, 0, 1)), y - h - 4 - rnd.random() * 10), fill=SMOKE[rnd.random() < 0.5])
    # the heap of embers and ash on the floor, growing
    hw, hh = 6 + 34 * min(1.0, burn * 1.3), 1 + 6 * min(1.0, burn * 1.3)
    d.polygon([(cx - hw, floor), (cx - hw * 0.5, floor - hh * 0.8), (cx, floor - hh), (cx + hw * 0.5, floor - hh * 0.7), (cx + hw, floor)],
              fill=hexc("#3a3440"), outline=hexc("#140e1c"))
    for k2 in range(int(14 * burn)):
        x = cx - hw * 0.8 + (k2 * 37 % 100) / 100 * hw * 1.6
        d.point((x, floor - 1 - (k2 % 3)), fill=(COALS[2], COALS[1], COALS[3])[(k2 + int(flick * 8)) % 3])
    return out


def stag_antler_fall(pose, frames, start, OX=22, OY=63):
    """The antlers falling with physics: a rigid body (the beam and tines as points) knocked off the head with a
    small push, under gravity, turning; it hits the floor with a corner, bounces, slides and settles on its side.
    Returns one antlers=(dx, dy, deg) per frame (rotation about their base on the head), (0, 0, 0) before start."""
    bx, by = pose["body"]

    def BT(x, y):
        return rot((x + bx + OX, y + by + OY), (pose["pivot"][0] + OX, pose["pivot"][1] + OY), -pose["tilt"])

    def HT(x, y):
        return BT(*rot((x + pose["head"][0], y + pose["head"][1]), STAG_POLL, -pose["nod"]))

    pts = [HT(x + o, y + oy) for o, oy in ((0, 0), (10, 2)) for ln, _, _ in STAG_ANTLERS for x, y in ln]
    base = HT(23, 14)
    c0 = (sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts))
    rel = [(q[0] - c0[0], q[1] - c0[1]) for q in pts]
    inertia = sum(r[0] ** 2 + r[1] ** 2 for r in rel) / len(rel)
    floor = OY + STAG_FLOOR + 1.0           # sunk a pixel into the ash
    c, vx, vy, th, w = list(c0), 1.2, 0.5, 0.0, math.radians(5)   # px and rad per frame (100 ms)
    G, SUB, E = 2.4, 20, 0.3
    out = []
    for f in range(frames):
        if f < start:
            out.append((0, 0, 0))
            continue
        for _ in range(SUB):
            vy += G / SUB
            c[0] += vx / SUB
            c[1] += vy / SUB
            th += w / SUB
            cs, sn = math.cos(th), math.sin(th)
            world = [(c[0] + r[0] * cs - r[1] * sn, c[1] + r[0] * sn + r[1] * cs) for r in rel]
            lo = max(range(len(world)), key=lambda i: world[i][1])
            pen = world[lo][1] - floor
            if pen > 0:
                c[1] -= pen
                rx, ry = world[lo][0] - c[0], world[lo][1] - c[1]
                pvx, pvy = vx - w * ry, vy + w * rx                    # velocity of the contact point
                if pvy > 0:                                             # moving into the floor: impulse up
                    j = (1 + E) * pvy / (1 + rx * rx / inertia)
                    vy -= j
                    w -= rx * j / inertia
                vx *= 0.9                                               # friction on the floor
                w *= 0.93
        out.append(None)
        cs, sn = math.cos(th), math.sin(th)
        bwx, bwy = c[0] + (base[0] - c0[0]) * cs - (base[1] - c0[1]) * sn, c[1] + (base[0] - c0[0]) * sn + (base[1] - c0[1]) * cs
        out[-1] = (bwx - base[0], bwy - base[1], math.degrees(th))
    return out


def stag_idle():
    """Standing, breathing: the barrel swells, the head lifts a pixel, the flames flicker, sparks drift up."""
    br = (0, 1, 1, 0)
    return [(stag_pose(breathe=br[k], head=(0, -br[k]), flick=k / 4, tail=(0, 0, 1, 0)[k]), 240) for k in range(4)]


def stag_walk():
    """A deer's walk, four beats (left hind, left fore, right hind, right fore): each hoof stands and slides back under
    him, then lifts, the knee or hock folding, and swings forward. The body bobs at twice the beat, the head nods with
    the forelegs, the flames lean back a little."""
    n, stride = 8, 9
    offs = {"near_hind": 0.0, "near_front": 0.25, "far_hind": 0.5, "far_front": 0.75}
    frames = []
    for k in range(n):
        feet = {}
        for leg, o in offs.items():
            ph = (k / n + o) % 1.0
            if ph < 0.65:                       # stance: forward (left) to back
                dx, lift = -stride / 2 + stride * ph / 0.65, 0
            else:                               # swing: up and forward
                q = (ph - 0.65) / 0.35
                dx, lift = stride / 2 - stride * q, 5 * math.sin(q * math.pi)
            feet[leg] = (round(dx), round(lift))
        bob = (0, 1, 0, -0, 0, 1, 0, 0)[k]
        frames.append((stag_pose(feet=feet, body=(0, bob), nod=(0, 2, 3, 1, 0, 2, 3, 1)[k], head=(0, bob),
                                 flick=k / n, tail=(0, 1, 0, 0, 0, 1, 0, 0)[k]), 110))
    return frames


def stag_strike():
    """Antler jab (hold 2): the head goes down, the antlers level at the hero, he braces, then lunges forward."""
    return [
        (stag_pose(nod=10, body=(1, 0)), 120),
        (stag_pose(nod=25, body=(3, 1), feet={"near_front": (-2, 0)}, flick=0.25), 140),
        (stag_pose(nod=32, body=(4, 2), head=(2, 2), glow=2, flick=0.5), 260),                                  # hold
        (stag_pose(nod=20, body=(-6, 0), head=(-4, 0), glow=2, trail=10, flick=0.75), 60),
        (stag_pose(nod=15, body=(-7, 0), head=(-6, -1), glow=2, flick=0.0), 200),
        (stag_pose(nod=8, body=(-3, 0), flick=0.25), 140),
        (stag_pose(flick=0.5), 140),
    ]


GALLOP = [   # a rotary gallop, 4 frames: (feet, body, tilt)
    ({"near_front": (-12, 4), "far_front": (-9, 6), "near_hind": (10, 3), "far_hind": (12, 5)}, (0, -3), 0),
    ({"near_front": (-4, 0), "far_front": (0, 1), "near_hind": (-2, 7), "far_hind": (1, 9)}, (0, 0), 4),
    ({"near_front": (6, 6), "far_front": (8, 4), "near_hind": (-10, 0), "far_hind": (-8, 0)}, (0, -1), -3),
    ({"near_front": (-2, 9), "far_front": (2, 11), "near_hind": (3, 0), "far_hind": (6, 0)}, (0, -2), -2),
]


def stag_charge_start():
    """Antler Charge, wind-up (hold 2): he paws the ground with a forehoof, lowers his antlers, the cracks blaze."""
    return [
        (stag_pose(nod=10, glow=1), 140),
        (stag_pose(nod=20, feet={"near_front": (-3, 6)}, flick=0.3), 140),
        (stag_pose(nod=28, body=(2, 2), feet={"near_front": (4, 0)}, glow=2, flame=1.4, flick=0.6), 260),  # hold
        (stag_pose(nod=28, body=(-3, 1), feet={"near_hind": (3, 0), "far_hind": (4, 0)}, glow=2, flame=1.4, flick=0.9), 100),
    ]


def stag_charge_loop():
    """Antler Charge, the run: a gallop with the head low, the antlers levelled, speed lines over his back."""
    return [(stag_pose(feet=f, body=b, tilt=t, pivot=(66, 60), nod=25, glow=2, flame=1.3, trail=18, flick=k / 4), 80)
            for k, (f, b, t) in enumerate(GALLOP)]


def stag_charge_stop():
    """Antler Charge, the stop at the wall: forelegs braced out in front, hind legs under him, he sits back."""
    return [
        (stag_pose(feet={"near_front": (-10, 0), "far_front": (-8, 0), "near_hind": (4, 0), "far_hind": (6, 0)},
                   body=(4, 2), tilt=-4, pivot=(66, 60), nod=15, glow=2), 160),
        (stag_pose(feet={"near_front": (-5, 0), "far_front": (-4, 0)}, body=(2, 1), nod=8, flick=0.5), 200),
        (stag_pose(flick=0.75), 200),
    ]


def stag_embers():
    """Falling Embers (hold 2-3): he throws his head up, the antler flames roar, and he flings a spray of embers
    into the air off them (where they land is the game's)."""
    return [
        (stag_pose(nod=-5, glow=1), 140),
        (stag_pose(nod=-15, body=(2, -1), head=(0, -2), flame=1.4, flick=0.2), 160),
        (stag_pose(nod=-25, body=(3, -2), head=(0, -2), flame=1.8, glow=2, flick=0.4), 220),                   # hold
        (stag_pose(nod=-22, body=(3, -2), head=(1, -3), flame=2.0, glow=2, flick=0.7), 220),                   # hold
        (stag_pose(nod=6, body=(-1, 0), head=(-2, 1), flame=2.2, glow=2, burst=1, flick=0.0), 140),
        (stag_pose(nod=0, flame=1.3, flick=0.3), 200),
        (stag_pose(flick=0.6), 160),
    ]


def stag_toss():
    """Antler Toss (hold 2): head down low with the antlers under the hero, then a hard flick up and forward."""
    return [
        (stag_pose(nod=15), 140),
        (stag_pose(nod=30, body=(2, 2), flick=0.25), 160),
        (stag_pose(nod=38, body=(3, 3), head=(1, 3), glow=2, flick=0.5), 260),                                  # hold
        (stag_pose(nod=-25, body=(-4, -2), head=(-2, -4), glow=2, flame=1.6, flick=0.75), 70),
        (stag_pose(nod=-30, body=(-5, -3), head=(-2, -4), flame=1.5, flick=0.0), 200),
        (stag_pose(nod=-10, body=(-2, -1), flick=0.25), 160),
        (stag_pose(flick=0.5), 160),
    ]


def stag_stomp():
    """Ash Stomp (hold 2-3): he rears up on his hind legs, forelegs folded, and slams both forehooves down."""
    up = dict(pivot=(90, 102), nod=-10, glow=2)
    return [
        (stag_pose(body=(1, 1), nod=5), 140),
        (stag_pose(tilt=-12, feet={"near_front": (-2, 16), "far_front": (0, 14)}, pivot=(90, 102), nod=-5, flick=0.2), 160),
        (stag_pose(tilt=-24, feet={"near_front": (-6, 30), "far_front": (-3, 28)}, flick=0.4, **up), 220),     # hold
        (stag_pose(tilt=-26, feet={"near_front": (-8, 32), "far_front": (-2, 29)}, flick=0.7, **up), 220),     # hold
        (stag_pose(tilt=2, pivot=(90, 102), feet={"near_front": (-4, 0), "far_front": (-3, 0)}, body=(0, 3), nod=12, glow=2, flick=0.0), 70),
        (stag_pose(body=(0, 2), nod=4, flick=0.3), 200),
        (stag_pose(flick=0.6), 160),
    ]


def stag_death():
    """He burns up (the user's call): a recoil, the cracks blaze, his legs give and he sinks, then the coals spread
    through him and the fire eats him from the top down; the antlers drop off and are left lying on the heap of
    embers, still burning a little; then it all fades."""
    sink = dict(body=(0, 9), nod=15)
    frames = [(stag_pose(body=(3, 0), nod=-10, glow=2), 200),
              (stag_pose(body=(2, 3), nod=5, glow=2, flame=1.8, flick=0.3), 250),
              (stag_pose(glow=2, flame=1.8, flick=0.6, **sink), 450)]
    # the antlers drop off the burning head, turning, and land on the heap where he stood, the beam level on the
    # floor (the "rest" frames level it themselves), with a small bounce
    n = 14
    fall = stag_antler_fall(stag_pose(**sink), n + 3, 0)
    for k in range(n):
        frames.append((stag_pose(burn=0.08 + 0.92 * k / (n - 1), antlers=fall[k], glow=2,
                                 flame=max(0.6, 1.8 - k * 0.1), flick=(k * 0.37) % 1.0, **sink), 100))
    rest = dict(burn=1.0, antlers=fall[-1], glow=0, flame=0.5, **sink)
    frames += [(stag_pose(flick=f, antlers=fall[n + i], **{k: v for k, v in rest.items() if k != "antlers"}), 150)
               for i, f in enumerate((0.2, 0.55, 0.8))]
    frames += [(stag_pose(alpha=a, flick=0.3 * i, **rest), 250) for i, a in enumerate((0.7, 0.4, 0.15))]
    frames += [(stag_pose(alpha=0.0, **rest), 300)]
    return frames


def stag_still():
    """The still sprite (Mobs/ashen_stag.png): idle frame 0."""
    return trim(stag_frame(stag_pose()))


STAG = ("AshenStag", "ashen_stag", stag_frame,
        {"idle": stag_idle, "walk": stag_walk, "strike": stag_strike, "charge_start": stag_charge_start,
         "charge_loop": stag_charge_loop, "charge_stop": stag_charge_stop, "embers": stag_embers, "toss": stag_toss,
         "stomp": stag_stomp, "death": stag_death})


# ---------------------------------------------------------------- Ser Halvard (3-1), posable

# Captain of the Kingsguard, old and loyal (the user's pick: concept C, Art/Concepts/Bosses/halvard2_C.png): grey
# beard, visor raised so his face shows, worn gilded plate, the blue surcoat with the Eye, a red cloak and plume, a
# two-handed greatsword. Profile facing left. Local coordinates are the concept's (soles on y 100).
HAL_STEEL = ramp("#c8ccd8", "#8c90a2", "#5a5c70")
HAL_STEEL_F = ramp("#8e92a2", "#5e6072", "#3a3c4c")
HAL_SURCOAT = ramp("#5274bc", "#34508e", "#1e3062")
HAL_CLOAK = ramp("#a84444", "#782a30", "#4a181e")
HAL_SKIN = ramp("#e0b090", "#b07a5c", "#764a36")
HAL_BEARD = ramp("#eceaee", "#b4b0bc", "#7a7684")
HAL_BLADE = ramp("#eef2f8", "#aab0c2", "#6c7084")
HAL_GRIP = ramp("#7a5034", "#56351f", "#371f12")
HAL_GILT = ramp("#f0d27a", "#c0963e", "#7a5a24")
HAL_SMEAR = ramp("#e6ecf8", "#aeb8d0", "#7a84a0")
HAL_FLOOR = 100
HAL_ARM = (14, 14)          # upper arm, forearm
HAL_LEG = (21, 20)          # thigh, shin
HAL_BLADE_LEN = 56          # from the guard to the point

HAL_IDLE = dict(
    body=(0, 0),            # shift of everything from the hips up
    head=(0, 0),            # extra shift of the head (helm, face, beard, plume)
    grip=(22, 46),          # the centre of the grip, between the two fists
    sword=150,              # sword angle: 0 point down, + clockwise (150: forward and up, on guard)
    near_foot=(25, 95), far_foot=(46, 95),   # ankles; the sabaton sits under them
    near_toe=0, far_toe=0,  # sabaton tilt (deg, + toe down)
    near_knee=None, far_knee=None,           # set a knee by hand (kneeling), else IK
    near_bend=1, far_bend=1,                 # elbow sides (+1 down/back, -1 up/forward)
    near_elbow=None, far_elbow=None,         # set an elbow by hand (body-relative), else IK
    near_hand=None, far_hand=None,           # hands off the sword (the death), else on the grip
    sword_layer="front",    # "front": over the body, under the near arm; "over": over the near arm too;
                            # "back": behind the body (raised over the far shoulder)
    hem=0,                  # surcoat and cloak hem lag (px, + = back)
    smear=None,             # (from_deg, to_deg): a swing trail behind the blade
    streak=0,               # a thrust: lines trailing the point (px)
    alpha=1.0,
    sword_alpha=None,       # the death: the sword fades on its own (he is gone, the sword stays a little longer)
    hold="both",            # which hands are on the grip: "both", "far" (right only), "near" (left only); the free
                            # hand hangs (near: at the belt ahead of him; far: behind his hip) unless near/far_hand
    blade_scale=1.0,        # the blade foreshortened when it points at us (a side cut seen in profile)
    hsmear=None,            # (x0, x1, y): a flat band of a horizontal cut, body-relative
)


def hal_pose(**over):
    p = dict(HAL_IDLE)
    p.update(over)
    return p


def hal_frame(p, W=220, H=191, OX=100, OY=90):   # H: soles on the last row; room above and ahead for the sword
    from pixel import hexc as _h
    G_HI, G_MID, G_DK, DARK = _h("#f6dc8a"), _h("#c0963e"), _h("#7a5a24"), _h("#1a1424")
    STEEL, STEEL_F, SURCOAT, CLOAK, SKIN, BEARD, BLADE, GRIP, GILT = (HAL_STEEL, HAL_STEEL_F, HAL_SURCOAT, HAL_CLOAK,
                                                                      HAL_SKIN, HAL_BEARD, HAL_BLADE, HAL_GRIP, HAL_GILT)
    L = lambda x, y: (x + OX, y + OY)
    B = p["body"]
    Hd = add(B, p["head"])
    b = lambda x, y: L(x + B[0], y + B[1])
    h = lambda x, y: L(x + Hd[0], y + Hd[1])
    G, A = p["grip"], p["sword"]
    S = lambda x, y: L(*rot((G[0] + x, G[1] + y), G, A))   # sword-local: grip centre at 0, point down +y
    near_sh, far_sh = (37 + B[0], 28 + B[1]), (41 + B[0], 27 + B[1])
    near_hip, far_hip = (35 + B[0], 55 + B[1]), (40 + B[0], 55 + B[1])
    hand_lo = p["near_hand"] or rot((G[0], G[1] - 3.5), G, A)   # near (left) fist by the pommel
    hand_hi = p["far_hand"] or rot((G[0], G[1] + 3), G, A)      # far (right) fist by the guard
    if p["hold"] == "far":
        hand_hi, hand_lo = G, p["near_hand"] or add(B, (29, 53))
    elif p["hold"] == "near":
        hand_lo, hand_hi = G, p["far_hand"] or add(B, (43, 53))
    hem = p["hem"]
    BL = HAL_BLADE_LEN

    def knee(hip, ank, which):
        return p[which] or ik(hip, ank, HAL_LEG[0], HAL_LEG[1], -1)

    def leg(t, hip, ank, col, which):
        kn = knee(hip, ank, which)
        slab(t, L(*hip), L(*kn), 8, 7, col)
        slab(t, L(*kn), L(*ank), 7, 4, col)

    def sabaton(t, ank, col, toe):   # its own part, so the angle between the shin and the foot shows
        foot = [(-12, 4), (-9, 1), (-4, -1), (2, -2), (3, 2), (3, 5), (-12, 5)]
        t.poly([L(*rot((ank[0] + x, ank[1] + y), ank, toe)) for x, y in foot], col)

    def elbow(sh, hand, bend):   # set by hand, else the IK solution where the forearm folds forward (a human elbow)
        which = p["near_elbow"] if sh == near_sh else p["far_elbow"]
        if which:
            return add(which, B)
        best = None
        for bd in (-1, 1):
            el = ik(sh, hand, HAL_ARM[0], HAL_ARM[1], bd)
            a1 = math.atan2(el[1] - sh[1], el[0] - sh[0])
            a2 = math.atan2(hand[1] - el[1], hand[0] - el[0])
            flex = (math.degrees(a2 - a1) + 180) % 360 - 180
            if best is None or flex > best[0]:
                best = (flex, el)
        return best[1]

    def upper(t, sh, hand, col, bend):   # the rerebrace, from under the pauldron to the elbow
        el = elbow(sh, hand, bend)
        slab(t, L(*sh), L(*el), 6, 6, col)

    def arm(t, sh, hand, col, bend):     # the forearm and the couter, drawn over the pauldron
        el = elbow(sh, hand, bend)
        slab(t, L(*el), L(*hand), 6, 5, col)
        # the couter: a round cop on the elbow and its fan wing pointing back along the upper arm
        ux, uy = sh[0] - el[0], sh[1] - el[1]
        d_ = math.hypot(ux, uy) or 1
        ux, uy = ux / d_, uy / d_
        t.ell(*L(el[0] - 3, el[1] - 3), *L(el[0] + 3, el[1] + 3), col)
        t.poly([L(el[0] - uy * 3, el[1] + ux * 3), L(el[0] + ux * 5 - uy * 4, el[1] + uy * 5 + ux * 4),
                L(el[0] + ux * 5 + uy * 4, el[1] + uy * 5 - ux * 4), L(el[0] + uy * 3, el[1] - ux * 3)], col)
        # the gauntlet's flared cuff over the wrist
        ux, uy = hand[0] - el[0], hand[1] - el[1]
        d_ = math.hypot(ux, uy) or 1
        ux, uy = ux / d_, uy / d_
        c0 = (hand[0] - ux * 5, hand[1] - uy * 5)
        t.poly([L(c0[0] - uy * 4, c0[1] + ux * 4), L(c0[0] + uy * 4, c0[1] - ux * 4),
                L(hand[0] + uy * 3 - ux * 2, hand[1] - ux * 3 - uy * 2), L(hand[0] - uy * 3 - ux * 2, hand[1] + ux * 3 - uy * 2)], col)

    def fist(t, hand, col):
        t.ell(*L(hand[0] - 3.5, hand[1] - 3), *L(hand[0] + 3.5, hand[1] + 3), col)

    def poleyn(t, hip, ank, col, which):   # the knee cop with its side wing, its own part so it stands off the leg
        kn = knee(hip, ank, which)
        t.ell(*L(kn[0] - 3.5, kn[1] - 3), *L(kn[0] + 2.5, kn[1] + 3), col)
        t.poly([L(kn[0], kn[1] - 2), L(kn[0] + 5, kn[1] - 4), L(kn[0] + 6, kn[1] + 1), L(kn[0] + 1, kn[1] + 3)], col)

    def rondel(t):   # the disc guarding the back of the neck
        t.ell(*h(45, 15), *h(51, 21), GILT)

    def dagger(t):   # a rondel dagger at the back of the hip
        t.poly([b(48, 51), b(50, 51), b(53, 63), b(51, 63)], STEEL_F)
        t.poly([b(46, 49), b(51, 48), b(51, 50), b(46, 51)], GRIP)

    def clasp(t):
        t.ell(*b(41, 21), *b(46, 26), GILT)

    def cloak(t):
        t.poly([b(43, 23), b(50, 25), b(55, 50), L(58 + B[0] + hem, 95), L(53 + B[0] + hem, 92), L(49 + B[0] + hem, 96),
                L(45 + B[0] + hem, 91), b(44, 60)], CLOAK)

    def torso(t):   # breastplate bulging forward, then the backplate; the faulds below
        t.poly([b(31, 21), b(45, 20), b(50, 26), b(50, 40), b(48, 48), b(30, 48), b(27, 41), b(26, 30)], STEEL)
        t.poly([b(29, 46), b(49, 46), b(51, 57), b(28, 57)], STEEL)

    def surcoat(t):   # sleeveless, split at the front so the legs show under it
        t.poly([b(30, 28), b(46, 26), b(50, 38), b(49, 48), b(51, 58), L(53 + B[0] + hem, 71 + B[1]), L(47 + B[0] + hem, 69 + B[1]),
                L(42 + B[0] + hem, 72 + B[1]), L(37 + B[0] + hem, 69 + B[1]), L(28 + B[0] + hem * 0.5, 72 + B[1]), b(29, 58),
                b(28, 48), b(26, 38)], SURCOAT)

    def gorget(t):
        t.poly([b(33, 17), b(45, 17), b(47, 24), b(32, 25)], STEEL)

    def pauldron(t, sh, col):   # the shoulder cap and two lames: it ends above the elbow so the upper arm shows
        t.ell(*L(sh[0] - 6, sh[1] - 6), *L(sh[0] + 7, sh[1] + 5), col)
        t.poly([L(sh[0] - 6, sh[1]), L(sh[0] + 7, sh[1]), L(sh[0] + 6, sh[1] + 6), L(sh[0] - 5, sh[1] + 6)], col)

    def head(t):
        # the face under the raised visor: brow, a strong nose, the cheek; the armet open at the front
        t.poly([h(36, 5), h(31, 6), h(29, 8), h(28, 10), h(25, 13), h(27, 14), h(28, 16), h(28, 18), h(31, 20), h(37, 20)], SKIN)
        t.poly([h(34, 3), h(39, 1), h(45, 2), h(48, 7), h(48, 15), h(46, 20), h(38, 20), h(37, 14), h(37, 7), h(33, 6)], STEEL)

    def visor(t):   # raised: tipped up and back on its pivot at the temple
        t.poly([h(30, 6), h(31, 2), h(35, -1), h(42, -2), h(41, 1), h(36, 4), h(33, 7)], STEEL)

    def plume(t):
        t.poly([h(42, 0), h(47, -4), h(55, -3), h(60 + hem, 2), h(54 + hem, 1), h(49, 4)], CLOAK)

    def beard(t):   # long and grey, over the gorget onto the chest
        t.poly([h(28, 15), h(31, 16), h(35, 18), h(37, 17), h(38, 22), h(37, 28), h(34 + hem * 0.3, 34), h(32, 30), h(29, 26),
                h(27, 20)], BEARD)

    def sword(t):   # one upright shape turned as a whole (a hard steel bar: the point never bends off the blade)
        s = Turned(t, lambda q: S(*q))
        k = p["blade_scale"]
        e = 13 + (BL - 15) * k                              # foreshortened: only the straight part shrinks, the
        s.poly([(-2, 7), (2, 7), (2, 12), (3, 13), (3, e), (0.5, e + 8), (-0.5, e + 8), (-3, e),   # ricasso and the
                (-3, 13), (-2, 12)], BLADE)                 # point keep their shape
        s.rect(-1.5, -9, 1.5, 4, GRIP)                      # the long grip
        s.poly([(-9, 4), (9, 4), (10, 6), (9, 7), (-9, 7), (-10, 6)], GILT)   # the crossguard
        s.ell(-12, 3, -8, 8, GILT)                          # the quillons' curled ends
        s.ell(8, 3, 12, 8, GILT)
        s.ell(-3, -14, 3, -9, GILT)                         # the pommel

    def sword_marks(d):
        s = Turned(d, lambda q: S(*q))
        if p["blade_scale"] < 0.6:
            return
        s.line([(0, 14), (0, BL - 4)], fill=RAMPS[BLADE][2])       # the fuller
        s.line([(1, 14), (1, BL - 6)], fill=RAMPS[BLADE][1])
        s.line([(-2, 14), (-2, BL - 2)], fill=RAMPS[BLADE][0])     # the lit edge
        s.point([(3, 27), (3, 28), (-3, 40)], fill=RAMPS[BLADE][2])   # nicks from old fights
        for k in range(-8, 4, 2):
            s.line([(-1, k), (1, k + 1)], fill=RAMPS[GRIP][2])     # the grip wrap
        s.line([(-8, 5), (8, 5)], fill=G_HI)                       # the guard's lit edge
        s.point([(-10, 5), (10, 5)], fill=G_DK)
        s.point([(0, -11)], fill=G_DK)                             # the pommel's boss
        s.point([(-1, -13)], fill=G_HI)

    def smear(t):   # one frame: a band where the blade just was, only along the swing, between the guard and point
        a0, a1 = p["smear"]
        a0 = a1 + math.copysign(min(110, abs(a0 - a1)), a0 - a1)   # only the last stretch of the swing: a band, not a disc
        n = 12
        out = [rot((G[0], G[1] + 6 + BL), G, a0 + (a1 - a0) * k / n) for k in range(n + 1)]
        inn = [rot((G[0], G[1] + 6 + BL * (0.97 - 0.3 * k / n)), G, a0 + (a1 - a0) * k / n) for k in range(n, -1, -1)]
        t.poly([L(*q) for q in out + inn], HAL_SMEAR)

    def streak(d):   # a thrust: two lines trailing the point back along the blade
        ux, uy = rot((0, 1), (0, 0), A)
        nx, ny = -uy, ux
        tip = S(0, 6 + BL)
        for off, k in ((-3, 1.0), (3, 0.7)):
            a = (tip[0] - ux * 4 + nx * off, tip[1] - uy * 4 + ny * off)
            d.line([a, (a[0] - ux * p["streak"] * k, a[1] - uy * p["streak"] * k)], fill=RAMPS[HAL_SMEAR][1])

    def marks(d):
        P = lambda x, y: b(x, y)
        for k in range(8):                                            # the Eye's gold rays, then the Eye
            a = k * math.tau / 8
            d.line([P(43 + 5 * math.cos(a), 59.5 + 4 * math.sin(a)), P(43 + 6.5 * math.cos(a), 59.5 + 5.5 * math.sin(a))], fill=G_DK)
        d.ellipse([P(38, 57), P(48, 62)], fill=G_MID, outline=G_DK)
        d.ellipse([P(41, 58), P(45, 61)], fill=_h("#e8f4ff"))
        d.ellipse([P(42, 58), P(44, 61)], fill=_h("#5aa8e0"))
        d.point(P(43, 59), fill=DARK)
        d.line([P(28, 50), P(29, 58), P(28, 70)], fill=G_DK)          # the gold border down the front edge
        d.line([P(27, 38), P(28, 48)], fill=G_DK)
        d.line([P(28, 71), P(37, 68), P(42, 71), P(47, 68), (b(53, 70)[0] + hem, b(53, 70)[1])], fill=G_MID)   # gold hem
        d.line([P(30, 29), P(46, 27)], fill=G_MID)
        d.line([P(29, 48), P(49, 48)], fill=RAMPS[GRIP][1])           # the belt
        d.line([P(29, 49), P(49, 49)], fill=RAMPS[GRIP][2])
        d.rectangle([P(29, 47), P(31, 49)], fill=G_MID)
        d.line([P(30, 50), P(29, 60)], fill=RAMPS[SURCOAT][2])        # folds down the skirt
        d.line([P(45, 50), P(48, 66)], fill=RAMPS[SURCOAT][2])
        for x, y in ((47, 31), (45, 42), (32, 54), (36, 64)):
            d.point(P(x, y), fill=RAMPS[SURCOAT][0])                  # wear on the old cloth
        d.point(P(42, 70), fill=RAMPS[SURCOAT][2])                    # a tear in the hem
        for x, y in ((33, 44), (36, 45), (39, 44), (42, 45), (45, 44)):
            d.point(P(x, y), fill=G_DK)                               # embroidery along the waist
        d.line([P(30, 47), P(30, 49)], fill=G_HI)                     # the buckle's tongue
        for y in (51, 54):
            d.line([P(49, y), P(51, y + 1)], fill=RAMPS[STEEL][2])    # the faulds showing at the back
        # the cloak's folds
        d.line([b(50, 40), (b(55, 90)[0] + hem, b(55, 90)[1] - B[1])], fill=RAMPS[CLOAK][2])
        d.line([b(46, 62), (b(50, 88)[0] + hem, b(50, 88)[1] - B[1])], fill=RAMPS[CLOAK][2])

    def head_marks(d):
        P = lambda x, y: h(x, y)
        d.line([P(31, 9), P(33, 9)], fill=RAMPS[SKIN][2])      # the socket's shadow
        d.point([P(31, 10), P(32, 10)], fill=DARK)             # the eye, deep set, under a heavy white brow
        d.point(P(32, 11), fill=RAMPS[SKIN][2])
        d.line([P(30, 7), P(35, 7)], fill=RAMPS[BEARD][0])
        d.line([P(29, 8), P(31, 8)], fill=RAMPS[BEARD][1])
        d.point([P(34, 11), P(35, 12), P(34, 14)], fill=RAMPS[SKIN][2])   # crow's feet
        d.line([P(30, 13), P(30, 15)], fill=RAMPS[SKIN][2])    # the cheek line by the nose
        d.point([P(26, 13), P(27, 12)], fill=RAMPS[SKIN][0])   # the lit ridge of the nose
        d.point(P(33, 6), fill=RAMPS[SKIN][2])                 # a furrow on the brow
        d.line([P(36, 5), P(36, 19)], fill=RAMPS[STEEL][2])    # the helm's edge throws a shadow on the face
        d.line([P(38, 9), P(47, 9)], fill=G_MID)               # the helm's gilt band
        d.point([P(41, 16), P(45, 16)], fill=RAMPS[STEEL][2])  # rivets
        d.point(P(43, 5), fill=RAMPS[STEEL][2])                # a dent
        d.line([P(38, 2), P(46, 4)], fill=RAMPS[STEEL][0])     # the comb's lit ridge
        d.line([P(47, 10), P(47, 15)], fill=RAMPS[STEEL][2])

    def visor_marks(d):
        d.line([h(32, 3), h(39, 0)], fill=DARK)                # the sights
        d.line([h(31, 5), h(35, 4)], fill=G_MID)               # the gilt edge of the visor
        d.point([h(36, 2), h(38, 1)], fill=RAMPS[STEEL][2])    # breaths
        for k in range(3):                                     # the plume's feather strands
            d.line([h(48 + 3 * k, -2 + k * 0.5), h(52 + 3 * k + hem * 0.6, 1)], fill=RAMPS[CLOAK][2])

    def beard_marks(d):
        d.line([h(27, 15), h(31, 16)], fill=RAMPS[BEARD][0])   # the moustache
        d.line([h(26, 16), h(27, 18)], fill=RAMPS[BEARD][1])   # its drooping end
        d.line([h(31, 21), h(33, 31)], fill=RAMPS[BEARD][2])   # strands
        d.line([h(35, 21), h(35, 27)], fill=RAMPS[BEARD][2])
        d.line([h(29, 19), h(30, 24)], fill=RAMPS[BEARD][2])
        d.point([h(33, 19), h(32, 25), h(36, 24)], fill=RAMPS[BEARD][0])

    def far_marks(d):   # the far pauldron's lames and gilt edge
        x, y = L(*far_sh)
        d.line([(x - 5, y + 2), (x + 6, y + 2)], fill=RAMPS[STEEL_F][2])
        d.line([(x - 5, y + 5), (x + 6, y + 5)], fill=G_DK)
        fh = L(*hand_hi)
        d.line([(fh[0] - 3, fh[1]), (fh[0] + 1, fh[1])], fill=RAMPS[STEEL_F][2])   # the gauntlet's finger plates

    def pauldron_marks(d):   # lames and gilt on the near pauldron, right after it (anything nearer covers them)
        x, y = L(*near_sh)
        d.line([(x - 5, y + 2), (x + 6, y + 2)], fill=RAMPS[STEEL][2])
        d.line([(x - 5, y + 5), (x + 6, y + 5)], fill=G_MID)
        d.point((x - 3, y - 3), fill=RAMPS[STEEL][0])
        d.point([(x - 3, y + 5), (x + 1, y + 5), (x + 5, y + 5)], fill=G_HI)      # rivets on the gilt edge

    def near_marks(d):   # the couter and the gauntlet
        el = L(*elbow(near_sh, hand_lo, p["near_bend"]))
        d.point(el, fill=G_MID)                                                 # the couter's boss
        fh = L(*hand_lo)
        d.line([(fh[0] - 3, fh[1] - 1), (fh[0] + 2, fh[1] - 1)], fill=RAMPS[STEEL][2])   # the finger plates
        d.line([(fh[0] - 3, fh[1] + 1), (fh[0] + 2, fh[1] + 1)], fill=RAMPS[STEEL][2])
        d.point((fh[0] - 1, fh[1] - 2), fill=RAMPS[STEEL][0])

    def leg_marks(d):
        kn0 = knee(near_hip, p["near_foot"], "near_knee")
        kn = L(*kn0)
        d.point([(kn[0] - 1, kn[1]), (kn[0] + 4, kn[1] - 1)], fill=G_MID)            # the poleyn's boss and its wing rivet
        a = L(*p["near_foot"])
        for k in (0, 3):
            d.line([(a[0] - 8 + k, a[1] + 1 - k * 0.4), (a[0] - 3 + k, a[1] - 1 - k * 0.4)], fill=RAMPS[STEEL][2])   # sabaton lames
        d.line([(kn[0] - 2, kn[1] + 4), (a[0] - 2, a[1] - 3)], fill=RAMPS[STEEL][0])  # the greave's lit front ridge
        hp = L(*near_hip)
        d.line([((hp[0] + kn[0]) / 2 - 3, (hp[1] + kn[1]) / 2), ((hp[0] + kn[0]) / 2 + 3, (hp[1] + kn[1]) / 2)], fill=RAMPS[STEEL][2])
        fa = L(*p["far_foot"])
        d.line([(fa[0] - 7, fa[1] + 1), (fa[0] - 2, fa[1] - 1)], fill=RAMPS[STEEL_F][2])

    def hsmear(t):   # a horizontal cut seen side on: a flat band at the blade's height, thick ahead, thin behind
        x0, x1, y = p["hsmear"]
        n = 10
        top = [b(x0 + (x1 - x0) * k / n, y - 1 - 3 * k / n) for k in range(n + 1)]
        bot = [b(x0 + (x1 - x0) * k / n, y + 1 + 2 * k / n) for k in range(n, -1, -1)]
        t.poly(top + bot, HAL_SMEAR)

    far_fist = lambda t: fist(t, hand_hi, STEEL_F)
    sw = [sword, ("raw", sword_marks)] + ([] if p["hold"] == "near" else [far_fist])
    if p["hsmear"]:
        sw.insert(0, hsmear)
    if p["streak"]:
        sw.insert(0, ("raw", streak))
    if p["smear"]:
        sw.insert(0, smear)
    if p["sword_layer"] == "back":   # the blade passes behind the cloak (the user's catch), the fist stays over it
        items = [x for x in sw if x is not far_fist] + [cloak, plume] + ([far_fist] if far_fist in sw else [])
    else:
        items = [cloak, plume]
    items += [lambda t: leg(t, far_hip, p["far_foot"], STEEL_F, "far_knee"),
              lambda t: sabaton(t, p["far_foot"], STEEL_F, p["far_toe"]),
              lambda t: poleyn(t, far_hip, p["far_foot"], STEEL_F, "far_knee"),
              lambda t: upper(t, far_sh, hand_hi, STEEL_F, p["far_bend"]),
              lambda t: arm(t, far_sh, hand_hi, STEEL_F, p["far_bend"]),   # the far arm stays far: only its fist shows
              ] + ([far_fist] if p["hold"] == "near" else []) + [
              
              lambda t: leg(t, near_hip, p["near_foot"], STEEL, "near_knee"),
              lambda t: sabaton(t, p["near_foot"], STEEL, p["near_toe"]),
              lambda t: poleyn(t, near_hip, p["near_foot"], STEEL, "near_knee"), ("raw", leg_marks),
              torso, surcoat, ("raw", marks), dagger, clasp, gorget, head, ("raw", head_marks), visor, ("raw", visor_marks),
              beard, ("raw", beard_marks), lambda t: pauldron(t, far_sh, STEEL_F), ("raw", far_marks)]
    near = [lambda t: upper(t, near_sh, hand_lo, STEEL, p["near_bend"]), lambda t: pauldron(t, near_sh, STEEL),
            ("raw", pauldron_marks), lambda t: arm(t, near_sh, hand_lo, STEEL, p["near_bend"]),
            lambda t: fist(t, hand_lo, STEEL), ("raw", near_marks)]
    if p["sword_layer"] == "over":
        items += near[:3] + sw + near[3:]
    elif p["sword_layer"] == "front":
        items += sw + near
    else:
        items += near
    fade = lambda im, a: im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    if p["sword_alpha"] is not None:   # the sword lies apart (hands off it), faded on its own, over the figure
        img = build(W, H, [it for it in items if it not in sw])
        if p["alpha"] < 1:
            fade(img, p["alpha"])
        swi = build(W, H, sw[:2] if p["far_hand"] else sw)
        if p["sword_alpha"] < 1:
            fade(swi, p["sword_alpha"])
        img.alpha_composite(swi)
        return img
    img = build(W, H, items)
    if p["alpha"] < 1:
        fade(img, p["alpha"])
    return img


def hal_idle():
    """On guard, breathing: the chest rises a pixel, the fists (and so the whole rigid sword) with it, the cloak
    stirs. The sword keeps its angle (a rigid blade tilted by a degree or two reads bent)."""
    br = (0, 0, 1, 1)
    return [(hal_pose(body=(0, br[k]), grip=(22, 46 + br[k]), hem=(0, 1, 1, 0)[k]), 280) for k in range(4)]


def hal_walk():
    """A guarded advance, 6 frames: the legs pass each other under him, the sword stays levelled on the hero, the
    body bobs a pixel on the passing frames, the cloak lags."""
    n, stride, mid = 6, 14, 35
    frames = []
    for k in range(n):
        feet = {}
        for leg, o in (("near_foot", 0.0), ("far_foot", 0.5)):
            ph = (k / n + o) % 1.0
            if ph < 0.5:                          # stance: the foot slides back under him
                x, lift = mid - stride / 2 + stride * ph / 0.5, 0
            else:                                 # swing: up and forward, passing under the knee
                q = (ph - 0.5) / 0.5
                x, lift = mid + stride / 2 - stride * q, 4 * math.sin(q * math.pi)
            feet[leg] = (round(x), round(95 - lift))
        bob = (0, -1, 0, 0, -1, 0)[k]
        frames.append((hal_pose(body=(0, bob), grip=(22, 46 + bob), hem=(1, 2, 2, 1, 2, 2)[k], **feet), 110))
    return frames


def hal_strike():
    """A Zornhau-like diagonal cut from Vom Tag on the shoulder (hold 2). From the research (Slynyrd's Pixelblog 9 and
    56, ARMA on the longsword guards): the hilt rises to the collar, in front of it and not down at the chest, the
    blade back at about 45 degrees; one held anticipation; two fast 50 ms frames with the blade's band; the follow-
    through at full reach a pixel past the target, held longest for the weight; a 1 px overshoot; one recovery
    frame. He steps into the cut and his weight goes onto the front leg."""
    tag = dict(sword_layer="over", far_foot=(48, 95))
    return [
        (hal_pose(grip=(28, 36), sword=214, body=(1, 0), sword_layer="over"), 120),
        (hal_pose(grip=(31, 29), sword=224, body=(2, -1), hem=1, **tag), 150),
        (hal_pose(grip=(32, 28), sword=228, body=(3, -1), hem=1, **tag), 280),                                 # hold
        (hal_pose(grip=(22, 31), sword=165, body=(0, 0), near_foot=(21, 95), smear=(228, 165), hem=2), 50),
        (hal_pose(grip=(15, 43), sword=92, body=(-3, 1), near_foot=(18, 95), smear=(165, 92), hem=3), 50),
        (hal_pose(grip=(13, 50), sword=60, body=(-5, 3), near_foot=(17, 95), hem=4), 240),                     # follow-through
        (hal_pose(grip=(14, 51), sword=57, body=(-5, 4), near_foot=(17, 95), hem=4), 90),                      # overshoot
        (hal_pose(grip=(19, 48), sword=110, body=(-2, 2), near_foot=(21, 95), hem=2), 150),
        (hal_pose(hem=1), 150),
    ]


def hal_lunge_start():
    """Oathbound Lunge, the wind-up (hold 2): the sword drawn back level at the hip, point on the hero, he sinks onto
    his back leg; then he pushes off."""
    return [
        (hal_pose(grip=(30, 46), sword=100, body=(2, 1)), 140),
        (hal_pose(grip=(36, 48), sword=95, body=(4, 3), near_foot=(23, 95), far_foot=(50, 95), hem=1), 160),
        (hal_pose(grip=(37, 48), sword=95, body=(4, 3), near_foot=(23, 95), far_foot=(50, 95), hem=1), 260),    # hold
        (hal_pose(grip=(14, 45), sword=93, body=(-3, 2), near_foot=(17, 95), far_foot=(50, 95), streak=10, hem=3), 80),
    ]


def hal_lunge_loop():
    """Oathbound Lunge, the slide across the arena: a deep lunge, arms and blade straight out, lines off the point."""
    return [(hal_pose(grip=(6, 43), sword=93, body=(-6, 3), near_foot=(13, 95), far_foot=(52, 95), streak=s_, hem=h_), 80)
            for s_, h_ in ((20, 4), (24, 5))]


def hal_lunge_stop():
    """Oathbound Lunge, the stop: he drags the back foot up and comes back on guard."""
    return [
        (hal_pose(grip=(10, 45), sword=100, body=(-4, 3), near_foot=(15, 95), far_foot=(46, 95), hem=4), 160),
        (hal_pose(grip=(18, 45), sword=125, body=(-1, 1), near_foot=(21, 95), far_foot=(46, 95), hem=2), 200),
        (hal_pose(hem=1), 180),
    ]


def hal_sweep():
    """Kingsguard Sweep, a side cut (the user's design): he takes the sword back into his right hand alone, low behind
    his hip, the point back, the left hand free at his belt (the telegraph, hold 2-3); the left hand reaches back,
    draws it out and slices sideways at waist height in one hand: the blade swings round through us (foreshortened)
    with a flat band, the arm out at full reach; the right hand comes back to the grip on the recovery."""
    back = dict(sword_layer="back", far_foot=(49, 95))
    return [
        (hal_pose(grip=(28, 50), sword=15, body=(1, 1)), 120),
        (hal_pose(grip=(41, 52), sword=300, body=(2, 1), hold="far", hem=-1, **back), 150),
        (hal_pose(grip=(42, 52), sword=296, body=(3, 2), hold="far", hem=-1, **back), 240),                   # hold
        (hal_pose(grip=(42, 53), sword=294, body=(3, 2), hold="far", hem=-2, **back), 240),                   # hold
        (hal_pose(grip=(42, 51), sword=290, body=(3, 2), hem=-1, **back), 90),                                # the left hand takes it
        (hal_pose(grip=(38, 47), sword=272, body=(1, 1), hold="near", hem=0, **back), 50),                    # drawn out, level behind
        (hal_pose(grip=(22, 46), sword=90, body=(-3, 1), near_foot=(20, 95), hold="near",
                  hem=2, sword_layer="over"), 50),                                      # through us
        (hal_pose(grip=(7, 46), sword=90, body=(-7, 2), near_foot=(16, 95), hold="near", hem=4,
                  sword_layer="over"), 50),
        (hal_pose(grip=(6, 47), sword=92, body=(-7, 3), near_foot=(16, 95), hold="near", hem=4, sword_layer="over"), 240),
        (hal_pose(grip=(6, 48), sword=94, body=(-7, 3), near_foot=(16, 95), hold="near", hem=4, sword_layer="over"), 90),
        (hal_pose(grip=(16, 46), sword=125, body=(-3, 1), near_foot=(20, 95), hem=2), 160),
        (hal_pose(hem=1), 150),
    ]


def hal_arc():
    """Executioner's Arc (hold 2-3, the long wind-up): the deepest Vom Tag on the shoulder, he turns away and leans
    back, the blade laid far back almost level behind him; then the widest swing over the top and down in front with
    a big step, two band frames, a deep bend held, overshoot, recovery."""
    up = dict(sword_layer="over", far_foot=(50, 95))
    return [
        (hal_pose(grip=(28, 36), sword=214, body=(1, 0), sword_layer="over"), 140),
        (hal_pose(grip=(32, 27), sword=236, body=(3, -1), hem=-1, **up), 200),
        (hal_pose(grip=(34, 26), sword=246, body=(5, -1), hem=-2, **up), 300),                                 # hold
        (hal_pose(grip=(34, 27), sword=248, body=(5, 0), hem=-2, **up), 300),                                  # hold
        (hal_pose(grip=(24, 26), sword=175, body=(1, -1), near_foot=(20, 95), smear=(248, 175), hem=1), 50),
        (hal_pose(grip=(14, 42), sword=90, body=(-4, 2), near_foot=(15, 95), smear=(175, 90), hem=4), 50),
        (hal_pose(grip=(13, 53), sword=45, body=(-7, 6), near_foot=(13, 95), hem=5), 300),                     # follow-through
        (hal_pose(grip=(14, 54), sword=42, body=(-7, 7), near_foot=(13, 95), hem=5), 100),
        (hal_pose(grip=(17, 50), sword=70, body=(-4, 4), near_foot=(17, 95), hem=3), 200),
        (hal_pose(grip=(20, 47), sword=120, body=(-1, 1), near_foot=(21, 95), hem=2), 160),
        (hal_pose(hem=1), 160),
    ]


def hal_guard():
    """Guard Stance (hold 2-3): the blade upright before him like a wall, feet braced; when it ends (a blow taken,
    the counter is the game's) a short riposte cut and back on guard."""
    wall = dict(grip=(23, 41), sword=180, body=(1, 1), near_foot=(22, 95), far_foot=(50, 95))
    return [
        (hal_pose(grip=(22, 43), sword=165, body=(1, 0)), 120),
        (hal_pose(hem=1, **wall), 160),
        (hal_pose(hem=2, **wall), 260),                                                                          # hold
        (hal_pose(hem=1, **wall), 260),                                                                          # hold
        (hal_pose(grip=(17, 44), sword=120, body=(-2, 1), near_foot=(20, 95), smear=(180, 120), hem=2), 50),
        (hal_pose(grip=(14, 48), sword=78, body=(-4, 2), near_foot=(19, 95), smear=(120, 78), hem=3), 50),
        (hal_pose(grip=(13, 50), sword=70, body=(-4, 2), near_foot=(19, 95), hem=3), 200),
        (hal_pose(grip=(18, 47), sword=110, body=(-2, 1), near_foot=(21, 95), hem=2), 140),
        (hal_pose(hem=1), 150),
    ]


def hal_death():
    """He gives up his sword (the user's call): the blow rocks him, he staggers, sinks to one knee (the far knee on
    the floor, the far sabaton up on its toes behind it) leaning on the planted sword; then he lays it down before him,
    the hilt toward the prince, rests his hands on his knee and bows his head. He fades; the sword stays a moment
    longer, then it goes too."""
    kneel = dict(body=(0, 18), near_foot=(17, 95), near_knee=(16, 75), far_foot=(58, 88), far_knee=(40, 94),
                 far_toe=-70)
    rest = dict(kneel, grip=(-12, 97.5), sword=-90, near_hand=(19, 70), far_hand=(23, 69), near_bend=1, far_bend=1,
                sword_layer="over")
    return [
        (hal_pose(grip=(26, 44), sword=140, body=(3, 0), head=(1, 0), hem=-2), 200),
        (hal_pose(grip=(30, 50), sword=120, body=(4, 3), head=(1, 1), far_foot=(50, 95), hem=-1), 300),
        (hal_pose(grip=(22, 58), sword=60, body=(2, 10), near_foot=(19, 95), far_foot=(54, 94), far_knee=(44, 82),
                  far_toe=-30, head=(0, 1), hem=1), 400),
        (hal_pose(grip=(14, 42), sword=0, hem=2, **kneel), 600),                                                  # leaning on it
        (hal_pose(grip=(14, 42), sword=0, head=(-1, 2), hem=2, **kneel), 500),
        (hal_pose(grip=(4, 70), sword=-70, head=(-2, 3), hem=2, sword_layer="over",
                  **dict(kneel, body=(-5, 21))), 400),                                                             # laying it down
        (hal_pose(head=(-2, 3), hem=1, sword_alpha=1.0, **dict(rest, body=(-2, 19))), 400),
        (hal_pose(head=(-2, 5), hem=1, sword_alpha=1.0, **rest), 1000),                                            # the bow
        (hal_pose(head=(-2, 5), alpha=0.7, sword_alpha=1.0, **rest), 300),
        (hal_pose(head=(-2, 5), alpha=0.4, sword_alpha=1.0, **rest), 300),
        (hal_pose(head=(-2, 5), alpha=0.12, sword_alpha=1.0, **rest), 300),
        (hal_pose(alpha=0.0, sword_alpha=0.6, **rest), 300),
        (hal_pose(alpha=0.0, sword_alpha=0.25, **rest), 300),
        (hal_pose(alpha=0.0, sword_alpha=0.0, **rest), 300),
    ]


def hal_still():
    """The still sprite (Mobs/ser_halvard.png): idle frame 0."""
    return trim(hal_frame(hal_pose()))


HALVARD = ("SerHalvard", "ser_halvard", hal_frame,
           {"idle": hal_idle, "walk": hal_walk, "strike": hal_strike, "charge_start": hal_lunge_start,
            "charge_loop": hal_lunge_loop, "charge_stop": hal_lunge_stop, "sweep": hal_sweep, "arc": hal_arc,
            "guard": hal_guard, "death": hal_death})


# ---------------------------------------------------------------------------------------------------------------
# High Seer (3-2): the user's own drawing, snapped to the pixel grid (boss_src/high_seer_base.png, 61x108, 36 colours;
# Art/Concepts/Bosses/seer_user_drawing.webp). Per the user's PIXEL_ART_GUIDELINES the approved base frame is not
# redrawn with primitives: the animations move its own pixels (rows of the upper body, the hem, the sparks).

SEER_BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "boss_src", "high_seer_base.png")
SEER_PAD, SEER_FLOAT = 14, 3         # canvas margin left/right (room for the halo); the hem hovers 3 px
SEER_WAIST = 64                      # rows above this breathe (shoulders, arms, book); the row is the seam
SEER_HEM = 78                        # rows from here down ripple when he glides (the train only)
SEER_TRAIN_X = 49                    # columns from here back are the train
SEER_SPARK_BOX = (0, 30, 17, 48)     # x0, y0, x1, y1 of the sparks over his casting hand
SEER_SPARK_LOOP = 18                 # frames in idle and walk: the box height, so the sparks loop smoothly


def _seer_layers():
    """The base split into pieces that move: far (the casting arm: bell sleeve, hand, the dark sparks round it), book
    (the book and the near hand under it), sparks (the light ones that rise), body (the rest). Drawn far, body, book,
    so with nothing moved the frame is the base pixel for pixel."""
    base = Image.open(SEER_BASE).convert("RGBA")
    w, h = base.size
    L = {k: Image.new("RGBA", base.size) for k in ("far", "book", "sparks", "body")}
    x0, y0, x1, y1 = SEER_SPARK_BOX
    for y in range(h):
        for x in range(w):
            c = base.getpixel((x, y))
            r, g, b, a = c
            if not a:
                continue
            warm, teal = r > g + 12, g > r + 20
            if x0 <= x < x1 and y0 <= y < y1 and g > 110 and b > 100 and r < 150:   # light turquoise sparks
                k = "sparks"
            elif x < 9 and y >= 45:
                k = "book"
            elif x < 17 and 30 <= y < 37:            # the dark sparks over the hand go with it
                k = "far"
            elif x <= 22 and 37 <= y <= 45:
                k = "far"
            elif 15 <= x <= 23 and 46 <= y <= 50 and not warm and not teal and r < 235:   # the sleeve's lower edge
                k = "far"
            elif x <= 23 and 46 <= y <= 62:
                k = "book"
            else:
                k = "body"
            L[k].putpixel((x, y), c)
    return base, L


SEER_LAYERS = None


def _lean(img, root_x, tip_x, dy, dx=0):
    """Raises a piece pinned at its root column: each column moves up by dy times how far it is from the root toward
    the tip (whole columns, so no pixel is resampled); dx slides the whole piece."""
    w, h = img.size
    out = Image.new("RGBA", (w, h))
    for x in range(w):
        t = min(1.0, max(0.0, (root_x - x) / (root_x - tip_x)))
        s = round(dy * t)
        col = img.crop((x, 0, x + 1, h))
        out.alpha_composite(col, (min(w - 1, max(0, x + dx)), 0), (0, 0)) if s == 0 else \
            out.alpha_composite(col.crop((0, s, 1, h)) if s > 0 else col.crop((0, 0, 1, h + s)),
                                (min(w - 1, max(0, x + dx)), 0 if s > 0 else -s))
    return out


def _tint(img, c, t):
    """Every pixel toward colour c by t (0..1): the flash of Blink, the glow of a page."""
    if t <= 0:
        return img
    px = img.load()
    out = img.copy()
    po = out.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a:
                po[x, y] = (round(r + (c[0] - r) * t), round(g + (c[1] - g) * t), round(b + (c[2] - b) * t), a)
    return out


GLASS = [(96, 226, 206), (246, 206, 96), (226, 112, 146), (150, 140, 240)]   # stained-glass shards
LIGHT = (236, 255, 246)
SEER_EYE = (40, 52)      # the Eye on his chest (centre)
SEER_MITRE_EYE = (31, 10)
SEER_CORE = (34, 54)     # the middle of his body: the halo's centre


def _dot(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((int(x), int(y)), c + (255,) if len(c) == 3 else c)


def _glare(im, cx, cy, r, c=LIGHT, core=True):
    """A small four-point glare: a cross of length r with a bright centre."""
    for k in range(1, r + 1):
        cc = c if k < r else GLASS[0]
        for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
            _dot(im, cx + dx, cy + dy, cc)
    if core:
        _dot(im, cx, cy, (255, 255, 255))


def _shard(im, x, y, c):
    """A stained-glass shard: a diamond of four pixels, the top one lit."""
    _dot(im, x, y - 1, LIGHT)
    _dot(im, x - 1, y, c)
    _dot(im, x + 1, y, c)
    _dot(im, x, y, c)
    _dot(im, x, y + 1, tuple(v * 2 // 3 for v in c))


def _sigil(im, cx, cy, open_=1.0):
    """A watcher's eye, 9 x 5: a turquoise lens with a light iris and a dark pupil; open_ < 0.5 draws it shut (a
    lid line)."""
    rim, fill, dark = (54, 168, 156), (30, 108, 106), (16, 40, 46)
    if open_ < 0.5:
        for dx in range(-4, 5):
            _dot(im, cx + dx, cy, rim if abs(dx) < 4 else fill)
        return
    for dx in range(-2, 3):
        _dot(im, cx + dx, cy - 2, rim)
        _dot(im, cx + dx, cy + 2, rim)
    for dy in (-1, 1):
        _dot(im, cx - 3, cy + dy, rim)
        _dot(im, cx + 3, cy + dy, rim)
        for dx in range(-2, 3):
            _dot(im, cx + dx, cy + dy, fill)
    _dot(im, cx - 4, cy, rim)
    _dot(im, cx + 4, cy, rim)
    for dx in range(-3, 4):
        _dot(im, cx + dx, cy, fill)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        _dot(im, cx + dx, cy + dy, LIGHT)
    _dot(im, cx, cy, dark)


def _seer_cracks(n):
    """The first n cracks of light for the death: random walks out of his core, fixed by the seed so they only grow."""
    rng = random.Random(77)
    paths = []
    for i in range(16):
        ang = math.tau * i / 16 + rng.uniform(-0.2, 0.2)
        x, y = SEER_CORE[0] + rng.randint(-3, 3), SEER_CORE[1] + rng.randint(-10, 10)
        path = []
        for _ in range(rng.randint(8, 22)):
            ang += rng.uniform(-0.5, 0.5)
            x += math.cos(ang) * 1.3
            y += math.sin(ang) * 1.3
            path.append((round(x), round(y)))
        paths.append(path)
    return paths[:n]


def _seer_shatter(src, t):
    """Breaks the frame into glass shards (cells round fixed seeds): each shard keeps its shape, flies out from his
    core, falls and lands on the floor, and goes out whole at its own moment (no pixel noise) as t goes 0..1."""
    w, h = src.size
    px = src.load()
    pts = [(x, y) for y in range(h) for x in range(w) if px[x, y][3]]
    rng = random.Random(41)
    seeds = rng.sample(pts, 40)
    cells = [[] for _ in seeds]
    for (x, y) in pts:
        k = min(range(len(seeds)), key=lambda i: (seeds[i][0] - x) ** 2 + (seeds[i][1] - y) ** 2)
        cells[k].append((x, y))
    out = Image.new("RGBA", (w, h))
    po = out.load()
    for k, (sx, sy) in enumerate(seeds):
        dx, dy = sx - SEER_CORE[0], sy - SEER_CORE[1]
        d = math.hypot(dx, dy) or 1
        sp = rng.uniform(8, 16)
        vx, vy = dx / d * sp + rng.uniform(-3, 3), dy / d * sp * 0.5 - rng.uniform(6, 14)
        gone = rng.uniform(0.45, 1.0)
        if not cells[k] or t >= gone:
            continue
        ox = round(vx * t * 1.5)
        oy = round(vy * t * 1.5 + 90 * t * t)
        bottom = max(y for _, y in cells[k])
        oy = min(oy, h - 1 - bottom)                     # landed: it lies on the floor
        f = 1 - 0.3 * t
        for (x, y) in cells[k]:
            nx, ny = x + ox, y + oy
            if 0 <= nx < w and 0 <= ny < h:
                c = px[x, y]
                po[nx, ny] = (round(c[0] * f), round(c[1] * f), round(min(255, c[2] * f + 24 * t)), 255)
    return out


def seer_frame(p):
    """p: breath (the upper body up a pixel), bob (the whole hover), spark (rise step), ripple (train phase in turns,
    None = still); for the moves: arm (how high the casting hand rises, px), arm_dx (the arm slides forward), book
    (the book lifted, px), book_glow, eye_glow (the Eye on his chest and the mitre: 0..1), flash (all toward white:
    Blink), fx (a list of effects: ("glare", x, y, r), ("shard", x, y, colour index), ("sigil", x, y, open),
    ("ring", r, t), ("ray", x, y, len))."""
    global SEER_LAYERS
    if SEER_LAYERS is None:
        SEER_LAYERS = _seer_layers()
    base, L = SEER_LAYERS
    w, h = base.size
    arm, book = p.get("arm", 0), p.get("book", 0)
    far = _lean(L["far"], 23, 8, arm, -p.get("arm_dx", 0)) if arm or p.get("arm_dx") else L["far"]
    if p.get("no_sparks") and p.get("dark_eye"):   # dead: the dark sparks round the hand go out too
        far = far.copy()
        fp = far.load()
        for y in range(h):
            for x in range(17):
                r, g, b, a = fp[x, y]
                if a and g > r + 40:
                    fp[x, y] = (0, 0, 0, 0)
    bk = _lean(L["book"], 24, 0, book) if book else L["book"]
    if p.get("book_glow"):   # the pages light up: the cream page pixels toward white, the cover untouched
        g = p["book_glow"]
        bk = bk.copy()
        px = bk.load()
        for y in range(h):
            for x in range(26):
                r, gg, b, a = px[x, y]
                if a and r > 200 and gg > 180:
                    px[x, y] = (round(r + (255 - r) * g), round(gg + (255 - gg) * g), round(b + (246 - b) * g), a)
    body = L["body"]
    if p.get("eye_glow"):
        g = p["eye_glow"]
        body = body.copy()
        px = body.load()
        for (ex, ey) in (SEER_EYE, SEER_MITRE_EYE):
            for y in range(ey - 4, ey + 5):
                for x in range(ex - 4, ex + 5):
                    r, gg, b, a = px[x, y]
                    if a and gg > r + 40:   # the turquoise of the Eyes
                        px[x, y] = (round(r + (236 - r) * g), round(gg + (255 - gg) * g), round(b + (246 - b) * g), a)
    src = Image.new("RGBA", (w, h))
    for part in (far, body, bk):
        src.alpha_composite(part)
    if p.get("breath"):   # rows above the waist move up a pixel; the waist row is kept, so it shows twice
        up = src.crop((0, 1, w, SEER_WAIST + 1))
        src.paste((0, 0, 0, 0), (0, 0, w, SEER_WAIST))
        src.alpha_composite(up, (0, 0))
    if p.get("ripple") is not None:   # only the train behind him ripples (whole hem bands shifted made the front
        # edge and the gold hem line jagged): bands of 4 rows right of SEER_TRAIN_X move by a travelling wave of 1 px
        rip = src.copy()
        rip.paste((0, 0, 0, 0), (SEER_TRAIN_X, SEER_HEM, w, h))
        for y0 in range(SEER_HEM, h, 4):
            k = (y0 - SEER_HEM) // 4
            dx = 1 if math.sin(math.tau * p["ripple"] + k * 1.1) > 0.3 else 0
            band = src.crop((SEER_TRAIN_X, y0, w, min(h, y0 + 4)))
            rip.alpha_composite(band, (SEER_TRAIN_X + dx, y0))
        src = rip
    sp = Image.new("RGBA", (w, h))   # the sparks rise 1 px a frame; the field wraps over the box height, so a cycle
    x0, y0, x1, y1 = SEER_SPARK_BOX  # of SEER_SPARK_LOOP frames joins without a jump; dim near the top and bottom
    hb = y1 - y0
    if not p.get("no_sparks"):
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = L["sparks"].getpixel((x, y))
                if c[3]:
                    ny = y0 + (y - y0 - p.get("spark", 0)) % hb
                    if ny < y0 + 3 or ny > y1 - 3:
                        c = (30, 108, 106, 255)
                    _dot(sp, x - p.get("arm_dx", 0), ny - (1 if p.get("breath") else 0) - arm, c)
    if p.get("cracks"):   # death: cracks of light through him (only over his own pixels)
        for path in _seer_cracks(p["cracks"]):
            for i, (x, y) in enumerate(path):
                if 0 <= x < w and 0 <= y < h and src.getpixel((x, y))[3]:
                    src.putpixel((x, y), LIGHT + (255,) if i % 5 else (255, 255, 255, 255))
    if p.get("shatter"):
        src = _seer_shatter(src, p["shatter"])
    if p.get("dark_eye"):   # the Eyes go out
        px = src.load()
        for (ex, ey) in (SEER_EYE, SEER_MITRE_EYE):
            for y in range(ey - 4, ey + 5):
                for x in range(ex - 4, ex + 5):
                    r, g, b, a = px[x, y]
                    if a and g > r + 40:
                        px[x, y] = (40, 60, 66, a)
    if p.get("flash"):   # Blink: he and his sparks whiten together
        src = _tint(src, (255, 255, 244), p["flash"])
        sp = _tint(sp, (255, 255, 244), p["flash"])
    P = SEER_PAD
    out = Image.new("RGBA", (w + 2 * P, h + SEER_FLOAT + 1), (0, 0, 0, 0))
    if p.get("alpha_none"):   # the empty last frame of the death
        return out
    y = 1 + p.get("bob", 0)
    out.alpha_composite(src, (P, y))
    out.alpha_composite(sp, (P, y))
    fx = Image.new("RGBA", out.size)
    for e in p.get("fx", ()):   # effects in base coordinates
        kind, a = e[0], e[1:]
        if kind == "glare":
            _glare(fx, a[0] + P, a[1] + y, a[2])
        elif kind == "shard":
            _shard(fx, a[0] + P, a[1] + y, GLASS[a[2] % len(GLASS)])
        elif kind == "sigil":
            _sigil(fx, a[0] + P, a[1] + y, a[2])
        elif kind == "ray":   # a level beam of light ahead of him (Prophecy's gaze)
            for k in range(a[2]):
                _dot(fx, a[0] + P - k, a[1] + y, LIGHT if k % 3 else GLASS[0])
        elif kind == "ring":   # Radiant Halo: a ring of light round his chest, dotted as it thins out
            r, t = a[0], a[1]
            cx, cy = SEER_CORE[0] + P, SEER_CORE[1] + y
            n = max(12, int(r * 6))
            for i in range(n):
                if t > 0.5 and i % 2:
                    continue
                ang = math.tau * i / n
                _dot(fx, cx + round(r * math.cos(ang)), cy + round(r * 0.8 * math.sin(ang)),
                     LIGHT if i % 4 else (246, 206, 96))
    out.alpha_composite(fx)
    return out


# Moves: frame lists of (pose, ms). Holds (BossAnimator.Holds) are named in each docstring; the frames after the
# hold play when the telegraph ends (the hit).

def _hand(arm, dx=0):
    """Where the casting fingers are after the arm is raised by `arm` (base coordinates)."""
    return 11 - dx, 40 - arm


def seer_storm():
    """Stained Glass Storm: the casting hand rises over the book, light gathers in the fingers (hold 2-3), he throws
    the hand up and a burst of stained-glass shards flies out and up, then the hand settles."""
    f = []
    f.append((dict(arm=4, fx=[("glare", *_hand(4), 1)]), 150))
    f.append((dict(arm=8, book_glow=0.3, fx=[("glare", *_hand(8), 2)]), 150))
    for k in range(2):   # hold: the light pulses in the fingers, shards gather round them
        x, y = _hand(10)
        sh = [("shard", x - 5 + 2 * k, y - 3, 0), ("shard", x + 4, y - 5 + k, 1), ("shard", x - 3, y + 4 - k, 2)]
        f.append((dict(arm=10, book_glow=0.5, fx=[("glare", x, y, 2 + k)] + sh), 200))
    x, y = _hand(12, 1)
    f.append((dict(arm=12, arm_dx=1, book_glow=0.8, fx=[("glare", x, y, 4)] + [
        ("shard", x + dx, y + dy, i) for i, (dx, dy) in enumerate(((-6, -4), (-1, -8), (5, -6), (-8, 1)))]), 70))
    f.append((dict(arm=12, arm_dx=1, book_glow=0.4, fx=[("glare", x, y, 2)] + [
        ("shard", x + dx, y + dy, i) for i, (dx, dy) in enumerate(((-10, -9), (-2, -15), (7, -12), (-13, -2), (3, -19)))]), 120))
    f.append((dict(arm=10, fx=[("shard", x + dx, y + dy, i) for i, (dx, dy) in enumerate(((-12, -14), (-3, -22), (8, -18)))]), 140))
    f.append((dict(arm=5), 160))
    f.append((dict(arm=2), 160))
    return f


def seer_prophecy():
    """Prophecy: he lifts the open book, its pages light up and the Eyes on his chest and mitre open (hold 2-3); a
    watcher's eye opens over the book and casts its gaze forward, then the light fades."""
    f = [(dict(book=2, arm=3), 160), (dict(book=4, arm=5, book_glow=0.4, eye_glow=0.4), 160)]
    for k in range(2):
        f.append((dict(book=4, arm=5, book_glow=0.6 + 0.2 * k, eye_glow=0.7 + 0.3 * k,
                       fx=[("sigil", 10, 35, 0.4 + 0.6 * k)]), 220))
    f.append((dict(book=4, arm=5, book_glow=1, eye_glow=1, fx=[("sigil", 10, 35, 1), ("ray", 5, 35, 6)]), 90))
    f.append((dict(book=4, arm=5, book_glow=0.7, eye_glow=0.7, fx=[("sigil", 10, 35, 1), ("ray", 5, 35, 4)]), 180))
    f.append((dict(book=3, arm=4, book_glow=0.3, eye_glow=0.3, fx=[("sigil", 10, 35, 0.4)]), 160))
    f.append((dict(book=1, arm=2), 160))
    return f


def seer_halo():
    """Radiant Halo: both hands rise, the Eye on his chest flares (hold 2-3), a ring of light bursts out from it and
    thins out as it grows."""
    f = [(dict(arm=3, book=1, eye_glow=0.3), 150), (dict(arm=6, book=2, eye_glow=0.6), 150)]
    for k in range(2):
        f.append((dict(arm=7, book=2, eye_glow=1, fx=[("glare", SEER_EYE[0] - 1, SEER_EYE[1], 3 + k)]), 200))
    for r, t, ms in ((8, 0.0, 70), (15, 0.3, 90), (22, 0.7, 110)):
        f.append((dict(arm=7, book=2, eye_glow=1 - t / 2, fx=[("ring", r, t)]), ms))
    f.append((dict(arm=4, book=1, eye_glow=0.3), 150))
    f.append((dict(arm=1), 150))
    return f


def seer_blink():
    """Blink: he whitens and flares (hold 2-3), then the game hides him and he appears at the far wall. The last
    frame is a bright flash for the moment he vanishes."""
    return [(dict(flash=0.3, eye_glow=0.5), 110), (dict(flash=0.6, eye_glow=1), 110),
            (dict(flash=0.85, fx=[("glare", SEER_EYE[0], SEER_EYE[1], 4)]), 120),
            (dict(flash=0.95, fx=[("glare", SEER_EYE[0], SEER_EYE[1], 6)]), 120),
            (dict(flash=1.0, fx=[("glare", SEER_EYE[0], SEER_EYE[1], 9)]), 80)]


def seer_visions():
    """Visions: the casting hand reaches forward, the Eyes open (hold 2-4), watcher's eyes open one by one round the
    hand and drift up, then he lowers the hand."""
    spots = ((4, 28), (14, 20), (3, 15))
    f = [(dict(arm=3, arm_dx=1, eye_glow=0.3), 150), (dict(arm=6, arm_dx=2, eye_glow=0.6), 150)]
    for k in range(3):
        f.append((dict(arm=6, arm_dx=2, eye_glow=1, fx=[("sigil", x, y, 1.0 if i < k else 0.4)
                                                         for i, (x, y) in enumerate(spots[:k + 1])]), 200))
    f.append((dict(arm=6, arm_dx=2, eye_glow=0.8, fx=[("sigil", x, y - 3, 1) for x, y in spots]), 150))
    f.append((dict(arm=3, arm_dx=1, eye_glow=0.4, fx=[("sigil", x, y - 6, 0.4) for x, y in spots]), 150))
    f.append((dict(arm=1), 150))
    return f


def seer_death():
    """Death, about 5 s: the blow throws his arms down and the Eyes flare, the hover gives out and he sinks to the
    floor as they go dark, cracks of light spread through him from inside (the long pose), a flash, then he breaks
    like stained glass: shards fly out, fall to the floor and fade. Last frame empty."""
    S = dict(no_sparks=True, dark_eye=True)
    f = [(dict(arm=-2, book=-1, eye_glow=1, flash=0.25), 200),
         (dict(S, arm=-3, book=-2, bob=2, cracks=2), 300),
         (dict(S, arm=-3, book=-2, bob=3, cracks=5), 400),
         (dict(S, arm=-3, book=-2, bob=3, cracks=9), 900),
         (dict(S, arm=-3, book=-2, bob=3, cracks=13), 400),
         (dict(S, arm=-3, book=-2, bob=3, cracks=16, flash=0.5), 180)]
    for t, ms in ((0.12, 220), (0.3, 300), (0.5, 320), (0.7, 340), (0.85, 350), (0.96, 350)):
        f.append((dict(S, arm=-3, book=-2, bob=3, cracks=16, flash=0.3 * (1 - t), shatter=t), ms))
    f.append((dict(S, alpha_none=True), 300))
    return f


def seer_idle():
    """Slow breath (the upper body up a pixel for half the cycle) while the sparks drift up off his fingers, 1 px a
    frame; 18 x 180 ms, one loop of the sparks."""
    return [(dict(breath=(4 <= k < 13), spark=k), 180) for k in range(SEER_SPARK_LOOP)]


def seer_walk():
    """He glides: no steps; the hover bobs and the train ripples back; the sparks keep rising
    1 px a frame. 18 x 100 ms."""
    bob = (0, -1, -1, 0, 0, 0)
    return [(dict(bob=bob[k % 6], ripple=(k % 6) / 6, spark=k), 100) for k in range(SEER_SPARK_LOOP)]


def seer_still():
    """The still sprite (Mobs/high_seer.png): idle frame 0, trimmed."""
    return trim(seer_frame(dict()))


SEER = ("HighSeer", "high_seer", seer_frame, {"idle": seer_idle, "walk": seer_walk, "storm": seer_storm,
        "prophecy": seer_prophecy, "halo": seer_halo, "blink": seer_blink, "visions": seer_visions,
        "death": seer_death})


# ---------------------------------------------------------------------------------------------------------------
# King Aurelian, "the crown grew in" (2026-12-10), the final boss: art in king_art.py (body + a posable arm and sceptre),
# approved bases boss_src/king_aurelian_base.png (phase 1, mantle) and king_aurelian_p2.png (phase 2, armour).
# idle/walk move the base's own pixels; the moves pose the arm by joint angles (king_art.fk). KingBoss.cs plays them;

KING_BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "boss_src", "king_aurelian_base.png")
KING_CW, KING_CH = 200, 150  # one canvas for every frame: room for the sceptre ahead and above
KING_OX, KING_OY = 70, 30    # where the 84 x 120 body canvas sits on it (feet on the bottom row)
KING_WAIST = 48              # head, collar and shoulders breathe and bob (the staff, columns < KING_STAFF, stays)
KING_STAFF = 20
KING_HEM = 96                # train rows from here down ripple
KING_TRAIN_X = 66            # columns from here back are the train
KING_EYE_FROM = [hexc(c) for c in ("#a8182e", "#e8344c")]
KING_EYE_TO = [hexc(c) for c in ("#e8344c", "#ffb0b8")]
KING_IMG = {}
KING_BASE2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "boss_src", "king_aurelian_p2.png")
KING_SHOE = [hexc(c) for c in ("#3a3446", "#7e7690")]


def _king_foot(im, src, x0, step):
    """One wide block (the shoe) in the slit under the hem, 14 x 2, top row lit. step 0..1 slides it out from under
    the mantle on the right (0: almost hidden, 1: out ahead); it is clipped at the mantle's edge row by row, so it
    comes out from under it. src is the frame before the shift by x0 (the canvas margin)."""
    px, sp = im.load(), src.load()
    h = im.height
    left = round(42 - 10 * step)
    for y, c in ((h - 2, KING_SHOE[1]), (h - 1, KING_SHOE[0])):
        sy = y - (h - src.height)
        edge = next((x for x in range(30, src.width) if sp[x, sy][3] and sp[x, sy][0] > sp[x, sy][1] + 60), src.width)
        for x in range(left, min(left + 14, edge)):
            px[x0 + x, y] = c


def king_frame(p):
    """p: breath (head and shoulders up a pixel), step (0..1: the shoe block out from under the mantle), ripple
    (train phase in turns), glow (the crown's Eye and the orb brighten). With "pose" the frame is an attack frame
    (king_attack_frame)."""
    if "fn" in p:
        return p["fn"](**p.get("kw", {}))
    if "pose" in p:
        return king_attack_frame(p)
    arm = p.get("armour", False)
    if arm not in KING_IMG:
        KING_IMG[arm] = Image.open(KING_BASE2 if arm else KING_BASE).convert("RGBA")
    base = KING_IMG[arm]
    w, h = base.size
    src = base.copy()
    if p.get("glow"):
        px = src.load()
        for y in range(0, 40):
            for x in range(0, w):
                c = px[x, y]
                for a, b in zip(KING_EYE_FROM, KING_EYE_TO):
                    if c[:3] == tuple(a[:3]) and p["glow"] >= 0.5:
                        px[x, y] = tuple(b[:3]) + (255,)
    if p.get("breath"):
        up = src.crop((KING_STAFF, 1, w, KING_WAIST + 1))
        src.paste((0, 0, 0, 0), (KING_STAFF, 0, w, KING_WAIST))
        src.alpha_composite(up, (KING_STAFF, 0))
    if p.get("ripple") is not None:
        rip = src.copy()   # bands slide right over the original, so the edge grows a pixel and no gap opens
        for y0 in range(KING_HEM, h, 4):
            k = (y0 - KING_HEM) // 4
            dx = 1 if math.sin(math.tau * p["ripple"] + k * 1.1) > 0.3 else 0
            rip.alpha_composite(src.crop((KING_TRAIN_X, y0, w, min(h, y0 + 4))), (KING_TRAIN_X + dx, y0))
        src = rip
    out = Image.new("RGBA", (KING_CW, KING_CH), (0, 0, 0, 0))
    out.alpha_composite(src, (KING_OX, KING_OY))
    if not arm:
        _king_foot(out, src, KING_OX, p.get("step", 0.3))
    return out


import king_art as KA
KING_BODY = {}
KING_GOLD_FX = [hexc(c) for c in ("#c48e2a", "#eec04a", "#fff0a0", "#fff8dc")]
KING_RED_FX = [hexc(c) for c in ("#8c2a3c", "#e8344c", "#ff8a8a", "#ffd0d0")]


def _king_up(u, f, w):
    """A pose with the sceptre upright (u + f + w = 180). The hand continues the forearm (w = 0: the user wants no
    break between hand and forearm), so upright means the forearm points straight ahead."""
    assert u + f + w == 180
    return KA.fk(u, f, w)


def _king_orb(pose):
    p = dict(KA.POSE0, **(pose or {}))
    a = math.radians(p["a"]); d = (-math.sin(a), math.cos(a)); up = p.get("up", 27)
    return (p["g"][0] - (up + 7) * d[0] + KING_OX, p["g"][1] - (up + 7) * d[1] + KING_OY)


def _king_butt(pose):
    p = dict(KA.POSE0, **(pose or {}))
    a = math.radians(p["a"]); d = (-math.sin(a), math.cos(a)); up = p.get("up", 27)
    dn = p.get("down", 85 - up)
    return (p["g"][0] + dn * d[0] + KING_OX, p["g"][1] + dn * d[1] + KING_OY)


def _fx_rays(px, c, r0, r1, col, n=8, phase=0.0):
    for k in range(n):
        a = math.tau * k / n + phase
        for r in range(r0, r1):
            if r % 3 == 2:
                continue
            x, y = round(c[0] + r * math.cos(a)), round(c[1] + r * math.sin(a))
            if 0 <= x < KING_CW and 0 <= y < KING_CH:
                px[x, y] = col


def _fx_ring(px, c, r, col, flat=1.0):
    for k in range(int(8 * r) + 8):
        a = math.tau * k / (8 * r + 8)
        x, y = round(c[0] + r * math.cos(a)), round(c[1] + r * flat * math.sin(a))
        if 0 <= x < KING_CW and 0 <= y < KING_CH:
            px[x, y] = col


def _fx_shock(px, x0, t, fade=0.0):
    """Sceptre Smash's wave: a crimson crest running ahead along the floor from x0 (its front 8 + 62 t px ahead),
    tallest at the front, a low burning trail behind it; a dark outline on top, a pale core at the floor."""
    floor = KING_CH - 1
    front = x0 - 8 - 62 * t
    tops = {}
    for x in range(round(front) - 2, round(x0) - 3):
        crest = 13 * math.exp(-((x - front - 4) / 5.0) ** 2)
        trail = 3 + 1.5 * math.sin(x * 1.7)
        hgt = round(max(crest, trail if x > front + 4 else 0) * (1 - fade))
        if hgt <= 0:
            continue
        tops[x] = hgt
        for y in range(hgt):
            c = KING_RED_FX[3] if y < 2 else KING_RED_FX[2] if y < hgt * 0.5 else KING_RED_FX[1] if y < hgt - 1 else KING_RED_FX[0]
            if 0 <= x < KING_CW:
                px[x, floor - y] = c
    out = hexc("#1e0f22")
    for x, hgt in tops.items():
        for xx, yy in ((x, floor - hgt), (x - 1, floor - hgt + 1) if tops.get(x - 1, 0) < hgt - 1 else (x, floor - hgt)):
            if 0 <= xx < KING_CW and 0 <= yy < KING_CH and not (xx in tops and floor - yy < tops[xx]):
                px[xx, yy] = out
    if front - 3 >= 0 and tops.get(round(front) - 2) is None:
        pass


def king_attack_frame(p):
    """An attack frame: the body as drawn (king_art.body), the arm and sceptre posed (pose: None for the approved
    pose, or a dict from king_art.fk), then light. Keys: pose, orb (0..1 the sceptre's orb lights), eye (the crown's
    Eye lights), rays (light rays round the orb), smear (the staff's earlier head height: pale streaks up to it),
    shock (0..1 the floor wave), shock_fade, ring (r of a ring on the floor round the staff's butt), flash (0..1
    tint toward white), armour."""
    arm = p.get("armour", False)
    key = (arm, str(p.get("legs")))
    if key not in KING_BODY:
        KING_BODY[key] = KA.body(arm, p.get("legs"))
    body = KING_BODY[key].copy()
    if p.get("eye"):
        bp = body.load()
        for y in range(0, 20):
            for x in range(30, 56):
                c = bp[x, y]
                for a, b in zip(KING_EYE_FROM, KING_EYE_TO):
                    if c[:3] == tuple(a[:3]):
                        bp[x, y] = tuple(b[:3]) + (255,)
    out = Image.new("RGBA", (KING_CW, KING_CH))
    out.alpha_composite(body, (KING_OX, KING_OY))
    pose = p.get("pose")
    out.alpha_composite(KA.rig(arm, pose, KING_OX, KING_OY, KING_CW, KING_CH, glow=p.get("orb", 0)))
    px = out.load()
    if p.get("smear") is not None:          # the staff came down fast: pale streaks from its head up to where it was
        o = _king_orb(pose)
        for y in range(round(p["smear"]), round(o[1]) - 12):
            for dx, col in ((-2, KING_GOLD_FX[2]), (0, KING_GOLD_FX[3]), (2, KING_GOLD_FX[2])):
                if (y + dx) % 4 != 3 and not px[round(o[0]) + dx, y][3]:
                    px[round(o[0]) + dx, y] = col
    if p.get("orb"):
        o = _king_orb(pose)
        _fx_ring(px, o, 7 if p["orb"] < 1 else 8, KING_RED_FX[2])
    if p.get("rays"):
        _fx_rays(px, _king_orb(pose), 10, 10 + p["rays"], KING_GOLD_FX[3], phase=p.get("rays_phase", 0.0))
        _fx_rays(px, (KING_OX + 43, KING_OY + 12), 8, 8 + p["rays"] // 2, KING_RED_FX[2], n=6, phase=0.3)
    if p.get("ring"):
        _fx_ring(px, _king_butt(pose), p["ring"], KING_GOLD_FX[2], flat=0.25)
    if p.get("shock") is not None:
        _fx_shock(px, _king_butt(pose)[0], p["shock"], p.get("shock_fade", 0.0))
    if p.get("arc"):
        _fx_arc(px, *p["arc"])
    if p.get("lines"):
        _fx_lines(px, p["lines"])
    if p.get("lean") or p.get("bob"):
        out = _king_lean(out, p.get("lean", 0), p.get("bob", 0))
    if p.get("flash"):
        out = _tint(out, (255, 244, 220), p["flash"])
    return out


KING_HIP = KING_OY + 74


def _king_lean(img, lean, bob=0):
    """The upper body leans forward (lean px at the crown, 0 at the hips: whole rows slide, nothing resampled) and
    rises bob px; the legs stay."""
    out = Image.new("RGBA", img.size)
    out.alpha_composite(img.crop((0, KING_HIP, img.width, img.height)), (0, KING_HIP))
    for y in range(0, KING_HIP):
        dx = -round(lean * (KING_HIP - y) / (KING_HIP - KING_OY))
        out.alpha_composite(img.crop((0, y, img.width, y + 1)), (dx, y - bob))
    if bob:
        out.alpha_composite(img.crop((0, KING_HIP - bob, img.width, KING_HIP)), (0, KING_HIP - bob))
    return out


def _fx_arc(px, c, r, a0, a1, col=None):
    """A swing's smear: a pale arc of radius r round c from a0 to a1 (degrees), 3 px thick, broken at its tail."""
    n = max(8, int(abs(a1 - a0) / 180 * math.pi * r))
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        tail = i / n
        for dr, cc in ((-1, KING_GOLD_FX[1]), (0, KING_GOLD_FX[3]), (1, KING_GOLD_FX[2])):
            if tail < 0.35 and (i + dr) % 3 == 0:
                continue
            x, y = round(c[0] + (r + dr) * math.cos(a)), round(c[1] + (r + dr) * math.sin(a))
            if 0 <= x < KING_CW and 0 <= y < KING_CH and not px[x, y][3]:
                px[x, y] = col or cc


def _fx_lines(px, n):
    """Speed lines behind the dashing king: n pale streaks trailing back from his body."""
    rnd = random.Random(11)
    for k in range(n):
        y = KING_OY + 20 + rnd.randint(0, 80)
        x0 = KING_OX + 60 + rnd.randint(0, 10)
        for x in range(x0, min(KING_CW, x0 + 14 + rnd.randint(0, 16))):
            if not px[x, y][3]:
                px[x, y] = KING_GOLD_FX[2] if x < x0 + 6 else KING_GOLD_FX[1]


LIFT = _king_up(180, 0, 0)          # the sceptre lifted ahead at arm's length, upright
HIGH = KA.fk(195, 0, 0)             # the hand above the shoulder: the staff's top tilts back 15°
MID = _king_up(160, 20, 0)          # half way up


def king_smash():
    """Sceptre Smash: lift the sceptre upright at arm's length (the telegraph, held), drive it down into the floor
    (the hit is on frame 2, KingBoss.Smash), recover. 5 frames. No projectile here: the user draws and swaps those
    as separate sprites (_fx_shock is kept for a look, unused)."""
    return [(dict(pose=LIFT, orb=1), 300),
            (dict(pose=None, smear=_king_orb(LIFT)[1] - 10, ring=4), 70),
            (dict(pose=None, ring=8), 160),
            (dict(pose=None, ring=11), 160),
            (dict(pose=None), 200)]


def king_edict():
    """Edict of the Eye: raise the sceptre before the face, the orb and the crown's Eye light, held while the eye
    opens under the hero (frames 2-3), a flash as the pillar falls (4-5), lower it. 8 frames."""
    return [(dict(pose=MID), 160),
            (dict(pose=HIGH, orb=0.6), 160),
            (dict(pose=HIGH, orb=1, eye=1, rays=4), 180),
            (dict(pose=HIGH, orb=1, eye=1, rays=7, rays_phase=0.4), 420),
            (dict(pose=HIGH, orb=1, eye=1, rays=9, flash=0.45), 70),
            (dict(pose=HIGH, orb=1, eye=1, rays=5, rays_phase=0.4), 220),
            (dict(pose=MID, orb=0.6), 140),
            (dict(pose=None), 120)]


def king_guard():
    """Call the Guard: a short lift and a stamp of the sceptre (frame 1), then the orb burns while the guards come
    (lights on frame 2, they appear on 4). 7 frames."""
    return [(dict(pose=MID), 220),
            (dict(pose=None, smear=_king_orb(MID)[1] - 6, ring=5), 90),
            (dict(pose=None, ring=9, orb=1, eye=1), 140),
            (dict(pose=None, orb=1, eye=1, rays=4), 160),
            (dict(pose=None, orb=1, eye=1, rays=6, rays_phase=0.4), 160),
            (dict(pose=None, orb=1, rays=4), 300),
            (dict(pose=None), 600)]


def king_reflect():
    """Mirror Dome, phase 1 (2026-12-11): the king lifts the sceptre upright at arm's length, the orb and the crown's
    Eye light up and a flash raises the dome (frame 2, KingBoss.Reflect opens fx/dome there). 3 frames; then
    reflect_hold loops while the dome stands (5 s), reflect_end lowers the sceptre. The dome itself is fx (king_fx.py)."""
    return [(dict(pose=MID, orb=0.5), 200),
            (dict(pose=LIFT, orb=1, eye=1, rays=4), 180),
            (dict(pose=LIFT, orb=1, eye=1, rays=8, flash=0.3), 100)]


def king_reflect_hold():
    """Mirror Dome held: the sceptre upright ahead, the orb pulsing, rays turning. Loops."""
    return [(dict(pose=LIFT, orb=1, eye=1, rays=r, rays_phase=ph), 140)
            for r, ph in ((5, 0.0), (6, 0.2), (5, 0.4), (4, 0.6))]


def king_reflect_end():
    """Mirror Dome gone: the sceptre comes down to rest. 2 frames."""
    return [(dict(pose=MID, orb=0.5), 160),
            (dict(pose=None), 140)]


# ---- phase 2 and the change between the phases ----
ARM_LIFT = _king_up(180, 0, 0)
LANCE = KA.fk(75, 15, 0, up=50)     # the sceptre couched at the hip like a lance, levelled ahead (a = -90)


def king_idle_p2():
    """Phase 2 idle: the armoured king breathes quicker, the crown's Eye flares. 8 x 160 ms."""
    return [(dict(armour=True, breath=(2 <= k < 6), glow=1 if 3 <= k < 5 else 0, ripple=k / 8), 160) for k in range(8)]


def _king_step(ph, fwd=6, back=6):
    """One leg's foot offset at phase ph (0..1) of the step: on the floor for the first half, sliding back from fwd
    px ahead to back px behind as the body passes over it; in the air for the second half, lifted and carried
    forward again. Forward is -x."""
    ph %= 1.0
    if ph < 0.5:
        return (round(-fwd + (fwd + back) * ph / 0.5), 0)
    s = (ph - 0.5) / 0.5
    return (round(back - (fwd + back) * s), -round(4 * math.sin(math.pi * s)))


def king_walk_p2():
    """Phase 2 walk: the legs take turns, one planted and sliding back while the other lifts and swings forward
    (half a cycle apart); the sceptre is carried just off the floor, the body rises as the legs pass. 8 x 110 ms."""
    f = []
    for k in range(8):
        n, fa = _king_step(k / 8, fwd=3), _king_step(k / 8 + 0.5)   # the near leg reaches less far ahead (user)
        f.append((dict(armour=True, legs={"n": n, "f": fa}, pose=dict(g=(14, 58), a=0, el=(41, 60)),
                       bob=1 if k % 4 in (1, 2) else 0), 110))
    return f


def king_smash_p2():
    """Phase 2 Sceptre Smash: as in phase 1, harder (a lean into it). 5 frames, hit on 2."""
    return [(dict(armour=True, pose=ARM_LIFT, orb=1, lean=-1), 300),
            (dict(armour=True, pose=None, smear=_king_orb(ARM_LIFT)[1] - 10, ring=4, lean=2), 70),
            (dict(armour=True, pose=None, ring=8, lean=2), 160),
            (dict(armour=True, pose=None, ring=11, lean=1), 160),
            (dict(armour=True, pose=None), 200)]


def king_charge():
    """Royal Charge: crouch back with the sceptre levelled like a lance (the telegraph), dash (frames 1-3: the game
    moves him; speed lines behind), stop, recover. 6 frames."""
    return [(dict(armour=True, pose=LANCE, lean=-2, orb=1), 260),
            (dict(armour=True, pose=LANCE, lean=4, lines=8, orb=1), 60),
            (dict(armour=True, pose=LANCE, lean=4, lines=6, orb=1), 160),
            (dict(armour=True, pose=LANCE, lean=2, lines=2), 180),
            (dict(armour=True, pose=LANCE, lean=1), 300),
            (dict(armour=True, pose=None), 80)]


def king_sweep():
    """Crimson Sweep: the sceptre raised upright, swung down ahead to the level (smear arc; the hit on frame 1, the
    wave is the game's own sprite), held, back up. 7 frames."""
    hand = (LANCE["g"][0] + KING_OX, LANCE["g"][1] + KING_OY)
    return [(dict(armour=True, pose=ARM_LIFT, orb=1, lean=-1), 260),
            (dict(armour=True, pose=LANCE, arc=(hand, 64, -95, -175), lean=3), 70),
            (dict(armour=True, pose=LANCE, arc=(hand, 64, -140, -178), lean=3), 90),
            (dict(armour=True, pose=LANCE, lean=2), 90),
            (dict(armour=True, pose=LANCE, lean=1), 90),
            (dict(armour=True, pose=MID), 90),
            (dict(armour=True, pose=None), 90)]


def _voronoi(mask, n, seed):
    """Cells of the opaque mask: a list of (cell mask image, centre)."""
    rnd = random.Random(seed)
    bb = mask.getbbox()
    mp = mask.load()
    pts = []
    while len(pts) < n:
        x, y = rnd.randint(bb[0], bb[2] - 1), rnd.randint(bb[1], bb[3] - 1)
        if mp[x, y]:
            pts.append((x, y))
    cells = [Image.new("L", mask.size) for _ in pts]
    cps = [c.load() for c in cells]
    for y in range(bb[1], bb[3]):
        for x in range(bb[0], bb[2]):
            if mp[x, y]:
                i = min(range(len(pts)), key=lambda k: (x - pts[k][0]) ** 2 + (y - pts[k][1]) ** 2)
                cps[i][x, y] = 255
    return [(c, pts[i]) for i, c in enumerate(cells) if c.getbbox()]


KING_SHARDS = None


def _king_mantle_frame(k):
    """Off with the Mantle, frame k of 12: the crown flares and the king shakes (0-3), a flash (4), the mantle bursts
    off in shards that fly back and burn out over the armoured king (5-9), the light settles (10-11)."""
    global KING_SHARDS
    if k < 5:
        im = king_attack_frame(dict(pose=None, eye=1, orb=1, rays=2 + 2 * k, flash=0.8 if k == 4 else 0))
        if k < 4:
            sh = Image.new("RGBA", im.size)
            sh.alpha_composite(im, (1 if k % 2 else -1, 0))
            im = sh
        return im
    p2 = king_attack_frame(dict(armour=True, pose=None, eye=1 if k < 11 else 0, rays=max(0, 8 - 2 * (k - 5))))
    if k >= 10:
        return p2
    if KING_SHARDS is None:
        p1 = king_attack_frame(dict(pose=None))
        b = king_attack_frame(dict(armour=True, pose=None))
        a1, a2 = p1.load(), b.load()
        m = Image.new("L", p1.size); mp = m.load()
        for y in range(p1.height):
            for x in range(p1.width):
                if a1[x, y][3] and a1[x, y] != a2[x, y] and y > KING_OY + 34:
                    mp[x, y] = 255
        KING_SHARDS = (p1, _voronoi(m, 36, 23))
    p1, cells = KING_SHARDS
    t = k - 4                       # 1..5
    rnd = random.Random(7)
    out = p2.copy()
    for cell, (cx, cy) in cells:
        life = rnd.uniform(2.2, 5.0)
        vx = 2.5 + rnd.uniform(0, 3) + (cx - KING_OX - 46) * 0.06
        vy = -rnd.uniform(1.5, 4)
        if t > life:
            continue
        dx, dy = round(vx * t * 2), round(vy * t * 2 + 1.2 * t * t)
        piece = Image.new("RGBA", p1.size)
        piece.paste(p1, (0, 0), cell)
        piece = _tint(piece.crop(cell.getbbox()), (60, 14, 24), min(0.85, t / life))
        bb = cell.getbbox()
        out.alpha_composite(piece, (bb[0] + dx, bb[1] + dy))
    return out


def king_mantle():
    """Off with the Mantle (invulnerable): shake 0-3, burst on 4 (KingBoss shakes), phase 2 from 5. 12 frames."""
    ms = [60, 60, 60, 60, 80, 90, 90, 90, 90, 90, 250, 600]
    return [(dict(fn=_king_mantle_frame, kw=dict(k=k)), ms[k]) for k in range(12)]


KING_HEAP = None
KING_SKIN = {tuple(c[:3]) for c in KA.SKIN + KA.SK4 + KA.BEARD}


def _king_pillar(w, bright):
    im = Image.new("RGBA", (KING_CW, KING_CH)); px = im.load()
    cx = KING_OX + 44
    for x in range(cx - w, cx + w + 1):
        e = abs(x - cx) / max(1, w)
        c = KING_GOLD_FX[3] if e < 0.3 else KING_GOLD_FX[2] if e < 0.7 else KING_GOLD_FX[1]
        for y in range(0, KING_CH):
            if e > 0.7 and (x + y) % 2:
                continue
            px[x, y] = c if bright or e < 0.7 else KING_GOLD_FX[0] if False else c
    return im


def _king_death_frame(k):
    """The crown burns him out, frame k of 14: recoil (0), the veins blaze (1), light pours out and burns him white
    in a pillar of gold (2-5), the empty armour falls to the floor in pieces, the sceptre tips over, the crown drops
    on top (6-9), it lies there (10), the Eye goes out (11), fades (12), gone (13)."""
    global KING_HEAP
    floor = KING_CH - 1
    if k <= 5:
        base = king_attack_frame(dict(armour=True, pose=None, eye=1, orb=1, lean=-1 if k == 0 else 0,
                                      rays=0 if k == 0 else 3 + k, flash=[0.3, 0.1, 0.25, 0.5, 0.75, 1.0][k]))
        if k >= 2:
            out = _king_pillar([3, 6, 9, 12][k - 2], k >= 4)
            out.alpha_composite(base)
            if k == 1 or k >= 2:
                px = out.load()
                for c in ((KING_OX + 43, KING_OY + 50), (KING_OX + 53, KING_OY + 52), (KING_OX + 36, KING_OY + 104)):
                    _fx_rays(px, c, 3, 3 + k, KING_GOLD_FX[3], n=6, phase=0.2 * k)
            return out
        if k == 1:
            px = base.load()
            for c in ((KING_OX + 43, KING_OY + 50), (KING_OX + 53, KING_OY + 52), (KING_OX + 36, KING_OY + 104)):
                _fx_rays(px, c, 3, 6, KING_GOLD_FX[3], n=6)
        return base
    if KING_HEAP is None:
        full = king_attack_frame(dict(armour=True, pose=None))
        staff = Image.new("RGBA", full.size)
        staff.alpha_composite(KA.rig(True, None, KING_OX, KING_OY, KING_CW, KING_CH, no_arm=True))
        fp, sp = full.load(), staff.load()
        crown_box = (KING_OX + 33, 0, KING_OX + 56, KING_OY + 18)
        arm = Image.new("L", full.size); am = arm.load()
        for y in range(full.height):
            for x in range(full.width):
                c = fp[x, y]
                if not c[3] or sp[x, y][3] or tuple(c[:3]) in KING_SKIN:
                    continue
                if crown_box[0] <= x < crown_box[2] and y < crown_box[3]:
                    continue
                if y < KING_OY + 35:                  # the head's outline and hair burn with it
                    continue
                if y < KING_OY + 40 and x > KING_OX + 44 and x < KING_OX + 56:   # the hair behind the head
                    continue
                am[x, y] = 255
        crown = full.crop(crown_box)
        burnt = _tint(full, (40, 26, 34), 0.35)
        KING_HEAP = (burnt, _voronoi(arm, 28, 31), crown, crown_box)
    burnt, cells, crown, cbox = KING_HEAP
    out = Image.new("RGBA", (KING_CW, KING_CH))
    T = (min(k, 15) - 5) * 90                  # ms since the collapse began (frames 6-15 are 90 ms each)
    t = T / 215                                # the armour's fall in its own units (settled by ~4)
    rnd = random.Random(3)
    for cell, (cx, cy) in cells:
        bb = cell.getbbox()
        delay = (floor - bb[3]) / 120 * 0.8 + rnd.uniform(0, 0.4)
        tt = max(0.0, t - delay)
        fall = min(floor + 1 - bb[3], round(6 * tt * tt + 4 * tt))
        drift = round((cx - KING_OX - 44) * 0.08 * min(tt, 2) + rnd.choice((-1, 0, 1)) * min(tt, 1))
        piece = Image.new("RGBA", burnt.size)
        piece.paste(burnt, (0, 0), cell)
        out.alpha_composite(piece.crop(bb), (bb[0] + drift, bb[1] + fall))
    # the sceptre burns away where it stands: whole pieces, top first, flaring pale before they go
    if KING_STAFF_CELLS[0] is None:
        st = KA.rig(True, None, KING_OX, KING_OY, KING_CW, KING_CH, no_arm=True)
        m = Image.new("L", st.size); mp, sp = m.load(), st.load()
        for y in range(st.height):
            for x in range(st.width):
                if sp[x, y][3]:
                    mp[x, y] = 255
        cs = sorted(_voronoi(m, 14, 9), key=lambda c: c[1][1])
        KING_STAFF_CELLS[0] = (st, cs)
    st, cs = KING_STAFF_CELLS[0]
    for i, (cell, _) in enumerate(cs):
        gone = 60 + 520 * i / len(cs)
        if T >= gone:
            continue
        piece = Image.new("RGBA", st.size)
        piece.paste(st, (0, 0), cell)
        bb = cell.getbbox()
        piece = piece.crop(bb)
        if T > gone - 180:
            piece = _tint(piece, (255, 244, 200), 0.75)
        out.alpha_composite(piece, bb[:2])
    # the crown falls off the burnt-out head and bounces along the floor before it lies still
    cx, cy = _king_crown_at(T, cbox, crown)
    cr = crown
    if k >= 17:
        cr = _tint(crown, (30, 20, 30), 0.5 if k == 17 else 0.6)
    out.alpha_composite(cr, (round(cx), round(cy)))
    if k == 18:
        out = Image.blend(Image.new("RGBA", out.size), out, 0.5)
    if k >= 19:
        out = Image.new("RGBA", out.size)
    return out


KING_STAFF_CELLS = [None]


def _king_crown_at(T, cbox, crown):
    """Where the crown's top-left is T ms after the collapse: it drops from the head, hits the floor, bounces
    (restitution 0.45, two bounces you can see), sliding forward a little each time, and lies still."""
    bot = crown.getbbox()[3]
    x, y = float(cbox[0] - 4), float(cbox[1])
    vx, vy = -0.02, 0.0
    g = 0.0011
    ground = KING_CH - bot
    t = 0
    while t < T:
        dt = 5
        vy += g * dt
        x += vx * dt
        y += vy * dt
        if y >= ground:
            y = ground
            vy = -vy * 0.45 if abs(vy) > 0.04 else 0.0
            vx *= 0.6
        t += dt
    return x, y


def king_death():
    """The crown burns him out: about 4.9 s. Recoil, the veins blaze, a pillar of light burns him white (0-5); the
    empty armour falls in pieces, the sceptre burns away, the crown drops and bounces (6-15, 90 ms each); it lies
    there (16), the Eye goes out (17), fades (18), gone (19)."""
    ms = [200, 300, 400, 300, 300, 250] + [90] * 10 + [700, 350, 350, 300]
    return [(dict(fn=_king_death_frame, kw=dict(k=k)), ms[k]) for k in range(20)]


def king_idle():
    """Breathing slow and deep; the crown's Eye flares at the top of the breath. 12 x 200 ms."""
    return [(dict(breath=(3 <= k < 9), glow=1 if 4 <= k < 8 else 0), 200) for k in range(12)]


def king_walk():
    """A slow royal glide, no feet shown: the body rises a pixel twice a cycle, the train ripples behind. 8 x 130 ms."""
    f = []
    for k in range(8):
        f.append((dict(step=0.5 + 0.5 * math.sin(math.tau * k / 8), breath=(k % 4 == 2), ripple=k / 8), 130))
    return f


def king_still():
    return trim(king_frame(dict()))


KING = ("KingAurelian", "king_aurelian", king_frame, {"idle": king_idle, "walk": king_walk, "smash": king_smash,
                                                      "edict": king_edict, "guard": king_guard, "mantle": king_mantle,
                                                      "idle_p2": king_idle_p2, "walk_p2": king_walk_p2,
                                                      "smash_p2": king_smash_p2, "charge": king_charge,
                                                      "sweep": king_sweep, "death": king_death,
                                                      "reflect": king_reflect, "reflect_hold": king_reflect_hold,
                                                      "reflect_end": king_reflect_end})


GAME = os.path.join(ROOT, "Assets", "Resources", "Art", "Bosses")
CENTRE = {"IronMarshal": (104, 192), "MotherOfMurmurs": (80, 160), "GraveGnawer": (90, 180), "EchoWyrm": (105, 256), "TheJailer": (72, 144), "EyelessSovereign": (64, 128), "AshenStag": (86, 172), "SerHalvard": (137, 220), "HighSeer": (50, 100), "KingAurelian": (116, 232)}   # the wyrm: under its raised part   # body column, game canvas width

def game_frame(folder, img):
    cx, w = CENTRE[folder]
    out = Image.new("RGBA", (w, img.height), (0, 0, 0, 0))
    out.alpha_composite(img.crop((max(0, cx - w // 2), 0, img.width, img.height)), (max(0, w // 2 - cx), 0))
    return out

PREVIEW_CHAINS = {"IronMarshal": {"charge": [("charge_start", 1), ("charge_loop", 3), ("charge_stop", 1)]},
                  "GraveGnawer": {"burrow_full": [("burrow", 1), ("emerge", 1)]}}

def write(boss):
    folder, look, draw, anims = boss
    os.makedirs(PREV, exist_ok=True)
    knight = trim(hero("idle0"))
    lines = []
    for name, make in anims.items():
        frames = [(draw(p), ms) for p, ms in make()]
        out = os.path.join(ART, folder, name)
        os.makedirs(out, exist_ok=True)
        game = os.path.join(GAME, folder, name)
        os.makedirs(game, exist_ok=True)
        for i, (img, _) in enumerate(frames):
            img.save(os.path.join(out, f"{name}_{i}.png"))
            game_frame(folder, img).save(os.path.join(game, f"{name}_{i}.png"))
        lines.append(f"{name}: " + " ".join(str(ms) for _, ms in frames))
        gif = []
        for img, ms in frames:
            w, h = img.width + knight.width + 12, img.height + 4
            g = Image.new("RGBA", (w, h), BG)
            g.alpha_composite(img, (0, h - 2 - img.height))
            g.alpha_composite(knight, (img.width + 6, h - 2 - knight.height))
            ImageDraw.Draw(g).line([(0, h - 2), (w, h - 2)], fill=(30, 27, 40, 255))
            gif.append((g.convert("RGB").resize((w * 4, h * 4), Image.NEAREST), ms))
        gif[0][0].save(os.path.join(PREV, f"{look}_{name}.gif"), save_all=True, append_images=[g for g, _ in gif[1:]],
                       duration=[ms for _, ms in gif], loop=0)
        strip = Image.new("RGBA", (sum(f.width for f, _ in frames), frames[0][0].height), BG)
        x = 0
        for f, _ in frames:
            strip.alpha_composite(f, (x, 0))
            x += f.width
        strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST).save(os.path.join(PREV, f"{look}_{name}_strip.png"))
    for name, seq in PREVIEW_CHAINS.get(folder, {}).items():   # moves split into parts for the game, joined for a look
        chain = [(Image.open(os.path.join(PREV, f"{look}_{part}.gif")), n) for part, n in seq]
        frames, times = [], []
        for gif, n in chain:
            part = []
            for k in range(gif.n_frames):
                gif.seek(k)
                part.append((gif.convert("RGB").copy(), gif.info["duration"]))
            for _ in range(n):
                frames += [f for f, _ in part]
                times += [ms for _, ms in part]
        frames[0].save(os.path.join(PREV, f"{look}_{name}.gif"), save_all=True, append_images=frames[1:], duration=times, loop=0)
    for where in (os.path.join(ART, folder), os.path.join(GAME, folder)):   # the game reads its copy (BossAnimator)
        with open(os.path.join(where, "timings.txt"), "w") as fh:
            fh.write("Frame times in ms, in the order of <anim>_0, _1, ...\n" + "\n".join(lines) + "\n")
    if folder == "KingAurelian":   # the other bosses' still pictures come from boss_sprites.py
        king_still().save(os.path.join(ROOT, "Assets", "Resources", "Art", "Mobs", look + ".png"))
    print("wrote", os.path.join(ART, folder), ",", os.path.join(GAME, folder), "and", PREV)


if __name__ == "__main__":
    import sys
    for boss in (MARSHAL, MOTHER, GNAWER, WYRM, JAILER, SOVEREIGN, STAG, HALVARD, SEER, KING):
        if len(sys.argv) < 2 or boss[0] in sys.argv[1:]:
            write(boss)
            if boss is GNAWER:   # the thrown bone of Bone Spit, a sprite of its own
                for where in (os.path.join(ART, "GraveGnawer", "fx"), os.path.join(GAME, "GraveGnawer", "fx")):
                    os.makedirs(where, exist_ok=True)
                    gnawer_bone().save(os.path.join(where, "bone.png"))
