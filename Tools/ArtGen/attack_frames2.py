"""
Attack frames for the mobs and bosses of acts I-III that came after attack_frames.py (all face left: forward is -x).
Same 5 frames: idle, windup, strike (smear), impact, recover. Built from a few archetypes:

  weapon   cut the weapon off the sprite, swing it around the hand, smear arc, a hit effect at its tip
  shove    a shield (or a torn-off gate) slammed forward
  lunge    the whole body crouches, springs forward, bites or rams
  dive     flyers rise, then dive at the hero
  lean     big bodies rear back and throw themselves forward with an effect (scream, flung eyes...)

Coordinates are given as the mob's drawing code uses them; OFF maps them onto the exported sprite
(pad(trim(...)) shifts them).
"""
import math
from attack_frames import Sheet, DUST, DUST_D
from attack_pix import blank, paste, place_rot, split, shear, squash, rotate, reoutline, arc, spark, puff, put, line

# drawing coords -> exported sprite coords
OFF = {
    "royal_halberdier": (1, 1), "eye_zealot": (1, 1), "gilded_hound": (1, 1), "watcher_sigil": (1, 1),
    "bastion_knight": (1, 1), "ser_halvard": (1, 1), "high_seer": (1, 1),
    "cinder_wolf": (1, 1), "ash_wraith": (1, 1), "scorched_deserter": (1, 1), "ember_treant": (1, 1),
    "ashen_stag": (1, 1), "hollow_legionnaire": (1, 1), "carrion_crow": (1, 1), "trench_rat": (1, 1),
    "rampart_brute": (1, 1), "iron_marshal": (-1, 0),
    "grave_gnawer": (-2, -8), "mother_of_murmurs": (-2, 0), "echo_wyrm": (1, -4), "echo_bat": (1, 1),
    "shrieker": (0, 0), "turnkey": (1, 1), "eye_courtier": (1, 1), "lidless_eye": (1, 1),
}

WHITE = (255, 255, 255)
STEEL = (200, 202, 214)
EMBER = (255, 138, 58)
EMBER_HI = (255, 224, 138)
GOLD = (238, 216, 120)
GOLD_HI = (255, 243, 176)
AZURE = (134, 182, 238)
GHOST = (159, 224, 232)
GHOST_HI = (232, 255, 255)
TEAL = (79, 166, 184)
VIOLET = (180, 107, 255)
VIOLET_HI = (240, 220, 255)
RED = (222, 80, 80)
RED_HI = (255, 176, 176)
ASH = (185, 176, 168)


def P(name, x, y):
    ox, oy = OFF[name]
    return x + ox, y + oy


def pred_in(name, fn):
    ox, oy = OFF[name]
    return lambda x, y: fn(x - ox, y - oy)


def turn(v, deg):
    """Vector v turned `deg` degrees counter-clockwise on screen (y down)."""
    t = math.radians(deg)
    return v[0] * math.cos(t) + v[1] * math.sin(t), -v[0] * math.sin(t) + v[1] * math.cos(t)


def angle(v):
    return math.degrees(math.atan2(-v[1], v[0])) % 360


# ---------------------------------------------------------------- hit effects

def fx_spark(col, core=WHITE):
    def f(img, x, y, s):
        spark(img, x, y, 3, col, core)
        puff(img, x - 2, s.feet - 2, 2, DUST, DUST_D)
    return f


def fx_fire(img, x, y, s):
    spark(img, x, y, 2, EMBER, EMBER_HI)
    for dx, dy in ((-3, -2), (2, -4), (-1, 3), (3, 1)):
        put(img, x + dx, y + dy, EMBER)
    puff(img, x - 1, s.feet - 2, 2, (110, 96, 92), (70, 60, 62))


def fx_ghost(img, x, y, s):
    spark(img, x, y, 3, GHOST, GHOST_HI)
    for r in (3, 5):
        for a in range(0, 360, 60):
            put(img, x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), (*GHOST, 150))


def fx_gold(img, x, y, s):
    spark(img, x, y, 3, GOLD, GOLD_HI)
    for yy in range(0, s.feet):                     # a sunbeam falls where the staff points
        put(img, x - 1, yy, (*GOLD_HI, 110))
        put(img, x, yy, (*GOLD, 140))
        put(img, x + 1, yy, (*GOLD_HI, 110))


def fx_rings(col, hi, n=3):
    def f(img, x, y, s):
        for k in range(n):
            r = 4 + k * 4
            arc(img, x + r, y, r - 1, r, 130, 230, hi if k == 0 else col, col)
    return f


def fx_dust(img, x, y, s):
    for xx, r in ((x - 3, 2), (x + 2, 3), (x + 7, 2)):
        puff(img, xx, s.feet - r - 1, r, DUST, DUST_D)
    line(img, x - 6, s.feet - 1, x + 4, s.feet - 1, (40, 30, 36))


# ---------------------------------------------------------------- archetypes

def weapon(name, pred, hand, tip, rots, smear=(WHITE, STEEL), hit=fx_spark(STEEL), front=False,
           lean=(0.06, -0.08, -0.08, -0.02), moves=((3, -3), (-3, 2), (-3, 2), (-1, 1)), R=4):
    """Swing a cut-off weapon around the hand. rots: windup, strike, impact, recover (degrees, CCW)."""
    hand, tip = P(name, *hand), P(name, *tip)
    v = (tip[0] - hand[0], tip[1] - hand[1])
    reach = int(math.hypot(*v)) + 4
    probe = Sheet(name, 0, 0, 0)
    L = max(6, reach - hand[0] + 6)
    T = max(4, reach - hand[1] + 4)
    B = max(0, hand[1] + reach - probe.h + 2)
    s = Sheet(name, L, R, T, B)
    s.name = name
    w, body = split(s.src, pred_in(name, pred))
    body = reoutline(body, s.out)
    base = s.feet - 1

    def pose(k, rot, mv):
        f = s.new()
        at = (s.L + hand[0] + mv[0], s.T + hand[1] + mv[1])
        if not front:
            place_rot(f, w, rot, hand, at)
        paste(f, shear(s.at(body), k, base), 0, 0)
        if front:
            place_rot(f, w, rot, hand, at)
        return f, at

    s.frames.append(s.at(s.src))
    s.frames.append(pose(lean[0], rots[0], moves[0])[0])
    f, at = pose(lean[1], rots[1], moves[1])
    a0, a1 = angle(turn(v, rots[0])), angle(turn(v, rots[1]))
    if abs(a1 - a0) > 180:
        a1 += 360 if a1 < a0 else -360
    arc(f, at[0], at[1], reach - 6, reach - 2, a0, a1, (*smear[0], 170), (*smear[1], 90))
    s.frames.append(f)
    f, at = pose(lean[2], rots[2], moves[2])
    tv = turn(v, rots[2])
    hit(f, at[0] + tv[0], at[1] + tv[1], s)
    s.frames.append(f)
    s.frames.append(pose(lean[3], rots[3], moves[3])[0])
    return s


def shove(name, pred, push, col=STEEL, hit=None, L=None):
    """Slam a shield (or a gate) forward."""
    L = L if L is not None else push + 10
    s = Sheet(name, L, 4, 4)
    s.name = name
    sh, body = split(s.src, pred_in(name, pred))
    body = reoutline(body, s.out)
    base = s.feet - 1
    xs = [x for x in range(s.w) if sh[:, x, 3].any()]
    front = min(xs) if xs else 0

    def pose(k, dx):
        f = s.new()
        paste(f, shear(s.at(body), k, base), 0, 0)
        paste(f, sh, s.L + dx, s.T)
        return f

    s.frames.append(s.at(s.src))
    s.frames.append(pose(0.07, 3))
    f = pose(-0.08, -push)
    for i, y in enumerate(range(s.T + 6, s.feet - 4, 7)):
        line(f, s.L + front - push + 6 + i % 2 * 2, y, s.L + front + 8, y, (*col, 130))
    s.frames.append(f)
    f = pose(-0.08, -push)
    (hit or fx_spark(col))(f, s.L + front - push - 1, s.T + (s.feet - s.T) // 2, s)
    s.frames.append(f)
    s.frames.append(pose(-0.02, -2))
    return s


def lunge(name, dist=10, col=DUST, hit=None, trail=None):
    """Crouch, spring forward, bite or ram, land."""
    s = Sheet(name, dist + 8, 6, 6)
    s.name = name
    a = s.src
    h, w = a.shape[:2]
    s.frames.append(s.at(a))
    s.frames.append(s.at(squash(a, 0.88, 1.06, w, h), 3))
    f = s.new()
    for i, al in ((2, 0.2), (1, 0.38)):
        paste(f, s.at(squash(a, 1.15, 0.92, w, h), -dist + 4 * i), 0, 0, alpha=al, tint=trail or col)
    paste(f, s.at(squash(a, 1.15, 0.92, w, h), -dist), 0, 0)
    puff(f, s.L + w - 2, s.feet - 2, 2, DUST, DUST_D)
    s.frames.append(f)
    f = s.at(squash(a, 0.94, 1.04, 0, h), -dist - 2)
    (hit or fx_spark(col))(f, s.L - dist - 3, s.T + h // 2, s)
    s.frames.append(f)
    s.frames.append(s.at(a, -dist // 2))
    return s


def dive(name, col, hi):
    """Flyers: rise, dive at the hero, burst, drift back."""
    s = Sheet(name, 14, 4, 8, 8)
    s.name = name
    a = s.src
    h, w = a.shape[:2]
    cx, cy = w // 2, h // 2
    s.frames.append(s.at(a))
    s.frames.append(s.at(squash(a, 0.9, 1.1, cx, h), 1, -4))
    f = s.new()
    r = rotate(a, 26, cx, cy)
    for i, al in ((2, 0.18), (1, 0.35)):
        paste(f, r[0], s.L + cx + 3 * i - 8 + r[1], s.T + cy - 2 * i + 4 + r[2], al, tint=col)
    paste(f, r[0], s.L + cx - 8 + r[1], s.T + cy + 4 + r[2])
    s.frames.append(f)
    f = s.at(squash(a, 1.15, 0.88, cx, h), -10, 5)
    spark(f, s.L - 8, s.T + h // 2 + 6, 2, col, hi)
    for ang in range(0, 360, 60):
        put(f, s.L - 8 + 6 * math.cos(math.radians(ang)), s.T + h // 2 + 6 + 4 * math.sin(math.radians(ang)), col)
    s.frames.append(f)
    s.frames.append(s.at(a, -4, 2))
    return s


def lean(name, hit, L=18, T=6, push=4):
    """Big bodies: rear back, throw themselves forward, effect in front of them."""
    s = Sheet(name, L, 4, T)
    s.name = name
    a = s.src
    h, w = a.shape[:2]
    base = s.feet - 1
    s.frames.append(s.at(a))
    s.frames.append(shear(s.at(squash(a, 0.95, 1.05, w / 2, h), 2), 0.1, base))
    f = shear(s.at(a, -push), -0.14, base)
    hit(f, s.L - push - 2, s.T + h // 3, s, 0)
    s.frames.append(f)
    f = shear(s.at(a, -push), -0.12, base)
    hit(f, s.L - push - 2, s.T + h // 3, s, 1)
    s.frames.append(f)
    s.frames.append(shear(s.at(a, -1), -0.03, base))
    return s


def scream(col, hi):
    def f(img, x, y, s, k):
        for i in range(3 + k * 2):
            r = 4 + i * 4
            arc(img, x + r, y, r - 1, r, 140, 220, hi if i == 0 else col, col)
        if k:
            spark(img, x - 2, y, 1, col, hi)
    return f


def fling_eyes(img, x, y, s, k):
    for i, (dx, dy) in enumerate(((0, 0), (-6, 3), (-11, -2))[:2 + k]):
        ex, ey = x + dx - k * 4, y + dy + 4
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                put(img, ex + ox, ey + oy, (255, 246, 224))
        put(img, ex, ey, RED)
        line(img, ex + 2, ey, ex + 5, ey + 1, (*RED, 120))


def coil_strike(img, x, y, s, k):
    fx_rings(TEAL, GHOST_HI, 3 + k)(img, x - 2, y + 4, s)
    if k:
        spark(img, x - 4, y + 8, 3, GHOST, WHITE)


# ---------------------------------------------------------------- the roster

def build():
    out = []
    add = lambda title, s: out.append((title, s))
    # Act I
    add("Grave Gnawer", lunge("grave_gnawer", 14, VIOLET, fx_spark(VIOLET, VIOLET_HI)))
    add("Mother of Murmurs", lunge("mother_of_murmurs", 12, TEAL, fx_spark(TEAL, GHOST_HI)))
    add("Echo Wyrm", lean("echo_wyrm", coil_strike, L=22, T=6, push=8))
    add("Echo Bat", dive("echo_bat", TEAL, GHOST_HI))
    add("Shrieker", lean("shrieker", scream(TEAL, GHOST_HI), L=20))
    add("Turnkey", weapon("turnkey", lambda x, y: x <= 7 and y <= 26, (5, 23), (1, 8), (-60, 60, 75, 15),
                          hit=fx_spark(STEEL), front=True))
    add("Eye Courtier", lean("eye_courtier", fling_eyes, L=20))
    add("Lidless Eye", dive("lidless_eye", RED, RED_HI))
    # Act II
    add("Cinder Wolf", lunge("cinder_wolf", 12, EMBER, fx_fire, trail=EMBER))
    add("Ash Wraith", dive("ash_wraith", ASH, EMBER_HI))
    add("Scorched Deserter", weapon("scorched_deserter", lambda x, y: x <= 6 and 8 <= y <= 26, (4, 22), (3, 12),
                                    (-50, 70, 85, 20), smear=(EMBER_HI, EMBER), hit=fx_fire, front=True))
    add("Ember Treant", weapon("ember_treant", lambda x, y: x <= 11 and y >= 19, (11, 20), (1, 36), (-118, 20, 20, 0),
                               smear=(EMBER_HI, EMBER), hit=fx_fire, front=True,
                               lean=(0.06, -0.06, -0.06, -0.02), moves=((1, -2), (-1, 1), (-1, 1), (0, 0))))
    add("Ashen Stag", lunge("ashen_stag", 16, EMBER, fx_fire, trail=EMBER))
    add("Hollow Legionnaire", shove("hollow_legionnaire", lambda x, y: x <= 11 and 12 <= y <= 30, 7, GHOST, fx_ghost))
    add("Carrion Crow", dive("carrion_crow", (90, 80, 112), RED_HI))
    add("Trench Rat", lunge("trench_rat", 10, DUST))
    add("Rampart Brute", shove("rampart_brute", lambda x, y: x <= 15, 9, STEEL, fx_dust))
    add("Iron Marshal", weapon("iron_marshal", lambda x, y: x <= 8 or (x <= 19 and y <= 31), (6, 47), (6, 4),
                               (-20, 65, 75, 15), smear=(GHOST_HI, GHOST), hit=fx_ghost))
    # Act III
    add("Royal Halberdier", weapon("royal_halberdier", lambda x, y: x <= 6, (5, 20), (2, 8), (-20, 70, 80, 20)))
    add("Eye Zealot", weapon("eye_zealot", lambda x, y: y >= 24 and x <= 8, (5, 24), (4, 32), (70, -100, -110, -20),
                             smear=(EMBER_HI, EMBER), hit=fx_fire, front=True))
    add("Gilded Hound", lunge("gilded_hound", 12, GOLD, fx_spark(GOLD, GOLD_HI)))
    add("Watcher Sigil", dive("watcher_sigil", GOLD, GOLD_HI))
    add("Bastion Knight", shove("bastion_knight", lambda x, y: x <= 13, 8, AZURE, fx_spark(AZURE)))
    add("Ser Halvard", weapon("ser_halvard", lambda x, y: x <= 10, (7, 15), (7, 46), (135, -70, -60, -20),
                              front=True, moves=((4, -6), (-3, 2), (-3, 2), (-1, 1))))
    add("High Seer", weapon("high_seer", lambda x, y: (x <= 8 and y < 58) or (y <= 13 and x <= 13), (7, 32), (6, 6),
                            (-25, 40, 40, 10), smear=(GOLD_HI, GOLD), hit=fx_gold, front=True))
    return out
