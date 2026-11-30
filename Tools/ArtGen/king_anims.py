"""
King Aurelian (look B) - attack and ability animations, as concept gifs.

Phase 1 (old king in the ermine mantle):
  smash     Sceptre Smash   - basic attack: sceptre over the head and down onto the floor in front of him
  edict     Edict of the Eye - ranged: the gem flares, a crimson eye opens on the floor under the hero,
                               then a pillar of red light bursts from it (telegraphed, dodge it)
  guard     Call the Guard  - summon: sceptre butt on the floor, golden rings, two halberdiers step out of the light
Transition (50% HP):
  mantle    Off with the Mantle - he shakes, flares white, throws the mantle off: old armour underneath
Phase 2 (old soldier, same sceptre):
  charge    Royal Charge    - crouch, then a dash across the arena with the sceptre levelled like a lance
  sweep     Crimson Sweep   - a wide swing; the gem's light flies on as a crimson crescent along the floor

Writes:
  Art/Bosses/KingAurelian/<anim>/        game frames <anim>_N.png, <anim>.gif, <anim>_strip.png, <anim>_scene.gif
  Art/Bosses/KingAurelian/               _all.gif (all six in the arena), idle_p1/2, fx/, timings.txt
  Assets/Resources/Art/Bosses/KingAurelian/<anim>/<anim>_N.png, idle_p1/2, fx/   (what the game loads)
  Assets/Resources/Art/Mobs/king_aurelian.png                                       (phase-1 idle, sets the collider)
Game frames are 164x116 with the king's feet at the bottom centre.
Run:  python Tools/ArtGen/king_anims.py
"""
import math
import os
import numpy as np
from PIL import Image
from attack_pix import blank, paste, place_rot, shear, arc, spark, puff, put, line
from king_concepts import king_b, SCEPTRE_HAND, DIR as KING_DIR, TOP
from world import hero, text, text_w, hexc, OUT, OUT_DIR

W, H, FLOOR = 200, 110, 100
KING = (118, FLOOR - (82 + TOP))          # top-left of the king's canvas in the scene
HAND = (KING[0] + SCEPTRE_HAND[0], KING[1] + SCEPTRE_HAND[1])
HERO_X = 46
GEM = (-1, -32)                            # gem centre relative to the hand, sceptre upright

CRIMSON = (222, 50, 70)
CRIMSON_HI = (255, 120, 130)
CRIMSON_DK = (120, 20, 40)
WHITE = (255, 255, 255)
GOLD = (238, 216, 120)
GOLD_DK = (179, 143, 46)
DUST = (150, 140, 160)
DUST_DK = (95, 88, 110)


def arr(img):
    return np.array(img.convert("RGBA"))


BODY1, ROD1 = arr(king_b(phase="p1", layer="body")), arr(king_b(phase="p1", layer="sceptre"))
BODY2, ROD2 = arr(king_b(phase="soldier", layer="body")), arr(king_b(phase="soldier", layer="sceptre"))
HALBERDIER = arr(Image.open(os.path.join(OUT_DIR, "Mobs", "royal_halberdier.png")))


def background(with_hero=True):
    img = Image.new("RGBA", (W, H), hexc("#14101e"))
    px = img.load()
    for y in range(FLOOR):
        for x in range(W):
            if (x // 26) % 3 == 1 and y > 8:
                px[x, y] = hexc("#1c1830")             # pillars in the dark
    for y in range(FLOOR, H):
        for x in range(W):
            px[x, y] = hexc("#cfc8b8") if y < FLOOR + 2 else hexc("#8f8878") if (x // 9 + y // 4) % 2 else hexc("#7a7466")
    for x in range(W):
        px[x, FLOOR] = hexc("#eed878")
    if with_hero:
        hz = hero("idle0")
        img.alpha_composite(hz, (HERO_X - 54, FLOOR - 56))
    return arr(img)


BG = background()
CUT = False   # cut mode: only the king and what happens at his body, on a transparent frame, for the game


def use_cut():
    """
    Switches to game frames: 164x116, transparent, the king's feet centred on the bottom row so the
    sprite's bottom-centre pivot is his feet. No hero, no movement across the floor (the game moves him),
    no far effects (eye, pillar, wave, guards are separate sprites in the game).
    """
    global CUT, W, H, FLOOR, KING, HAND, BG
    CUT = True
    W, H = CUT_W, CUT_H
    FLOOR = H - 1
    KING = (W // 2 - FEET_X, FLOOR - (81 + TOP))
    HAND = (KING[0] + SCEPTRE_HAND[0], KING[1] + SCEPTRE_HAND[1])
    BG = blank(W, H)


CUT_W, CUT_H = 164, 116
FEET_X = 32   # the king stands on this column of his own canvas


def gem_at(rot, hand):
    """Scene position of the gem when the sceptre is turned `rot` degrees (counter-clockwise) at `hand`."""
    t = math.radians(rot)
    dx, dy = GEM
    return hand[0] + dx * math.cos(t) + dy * math.sin(t), hand[1] - dx * math.sin(t) + dy * math.cos(t)


def frame(body, rod, rot=0, hand=(0, 0), move=(0, 0), lean=0.0, fx=None, under=None, alpha=1.0, ghosts=()):
    """
    One frame: the king's body (moved by `move`, leaning by `lean`), the sceptre turned `rot` degrees around
    the hand (hand shifted by `hand` from its rest spot), `under`/`fx` effects drawn below/above him.
    `ghosts`: (dx, alpha) after-images of the body for dashes.
    """
    if CUT:
        ghosts, move, under = (), (0, move[1]), None
    s = BG.copy()
    if under:
        under(s)
    b = shear(body, lean, body.shape[0]) if lean else body
    for gx, ga in ghosts:
        paste(s, b, KING[0] + gx, KING[1] + move[1], alpha=ga, tint=CRIMSON)
    paste(s, b, KING[0] + move[0], KING[1] + move[1], alpha=alpha)
    if rod is not None:
        place_rot(s, rod, rot, SCEPTRE_HAND, (HAND[0] + move[0] + hand[0], HAND[1] + move[1] + hand[1]))
    if fx:
        fx(s)
    return s


def hand_at(hand=(0, 0), move=(0, 0)):
    if CUT:
        move = (0, move[1])
    return HAND[0] + move[0] + hand[0], HAND[1] + move[1] + hand[1]


# ---------------------------------------------------------------- effects

def glow_dot(s, x, y, r, col, strength=0.5):
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = math.hypot(dx, dy)
            if d <= r:
                band = math.ceil((1 - d / (r + 0.5)) * 3) / 3
                put(s, x + dx, y + dy, (*col, int(255 * strength * band)))


def ring(s, x, y, rx, ry, col, thick=1):
    steps = int(2 * math.pi * max(rx, 1)) + 8
    for i in range(steps):
        a = 2 * math.pi * i / steps
        for k in range(thick):
            put(s, x + (rx - k) * math.cos(a), y + (ry - k * ry / max(rx, 1)) * math.sin(a), col)


def floor_eye(s, x, size, open_=1.0):
    """A crimson eye drawn flat on the floor (an ellipse squashed by perspective)."""
    rx, ry = size, max(1, size // 4)
    ring(s, x, FLOOR + 1, rx, ry, CRIMSON)
    if open_ > 0.3:
        ring(s, x, FLOOR + 1, rx * 0.5, max(1, ry * 0.6 * open_), CRIMSON_HI)
        put(s, x, FLOOR + 1, (20, 10, 20))
        put(s, x - 1, FLOOR + 1, (20, 10, 20))


def pillar(s, x, w, top=0, core=True, alpha=1.0):
    for y in range(top, FLOOR + 2):
        for dx in range(-w, w + 1):
            edge = abs(dx) / max(w, 1)
            col = WHITE if core and edge < 0.3 else CRIMSON_HI if edge < 0.7 else CRIMSON
            a = 1.0 if edge < 0.7 else 0.7
            put(s, x + dx, y, (*col, int(255 * a * alpha)))


def crescent(s, x, y, r, col_out, col_in):
    """Crimson half-moon wave flying left along the floor."""
    arc(s, x + r, y, r - 4, r, 120, 240, col_out, col_in)


# ---------------------------------------------------------------- animations

def anim_smash():
    hold = frame(BODY1, ROD1)
    wind = dict(rot=-40, hand=(5, -12), lean=0.07)
    hit = dict(rot=145, hand=(-6, 8), lean=-0.1, move=(-2, 1))

    def smear(s):
        h = hand_at((0, -4))
        arc(s, h[0], h[1], 26, 32, 40, 215, CRIMSON_HI, CRIMSON)

    def impact(s):
        gx, gy = gem_at(hit["rot"], hand_at(hit["hand"], hit["move"]))
        spark(s, gx, FLOOR - 2, 3, CRIMSON_HI)
        puff(s, gx - 6, FLOOR - 2, 3, DUST, DUST_DK)
        puff(s, gx + 5, FLOOR - 1, 2, DUST, DUST_DK)
        ring(s, gx, FLOOR + 1, 14, 3, CRIMSON)

    def after(s):
        gx, gy = gem_at(hit["rot"], hand_at(hit["hand"], hit["move"]))
        ring(s, gx, FLOOR + 1, 22, 4, CRIMSON_DK)
        puff(s, gx - 10, FLOOR - 3, 2, DUST, DUST_DK)

    return [(hold, 400),
            (frame(BODY1, ROD1, **wind), 300),
            (frame(BODY1, ROD1, rot=60, hand=(-2, -8), lean=-0.05, fx=smear), 70),
            (frame(BODY1, ROD1, fx=impact, **hit), 160),
            (frame(BODY1, ROD1, fx=after, **hit), 160),
            (frame(BODY1, ROD1, rot=40, hand=(-2, 2), lean=-0.03), 200),
            (hold, 500)]


def anim_edict():
    hold = frame(BODY1, ROD1)
    up = dict(rot=0, hand=(1, -14))

    def flare(k):
        def f(s):
            gx, gy = gem_at(0, hand_at(up["hand"]))
            glow_dot(s, gx, gy, 6 + 3 * k, CRIMSON, 0.6)
            glow_dot(s, gx, gy, 3 + k, CRIMSON_HI, 0.8)
            spark(s, gx, gy, 3 + 2 * k, CRIMSON_HI)
            for a in range(8):
                ang = a * math.pi / 4 + 0.4
                line(s, gx + math.cos(ang) * (5 + k), gy + math.sin(ang) * (5 + k),
                     gx + math.cos(ang) * (9 + 3 * k), gy + math.sin(ang) * (9 + 3 * k), CRIMSON)
        return f

    def eye(size, open_, flare_k=1):
        def f(s):
            if not CUT:
                floor_eye(s, HERO_X, size, open_)
            flare(flare_k)(s)
        return f

    def column(w, alpha=1.0, core=True):
        def f(s):
            if CUT:
                return
            floor_eye(s, HERO_X, 16, 1)
            pillar(s, HERO_X, w, 0, core, alpha)
            spark(s, HERO_X - w - 3, FLOOR - 8, 1, CRIMSON_HI)
            spark(s, HERO_X + w + 4, FLOOR - 20, 1, CRIMSON_HI)
        return f

    return [(hold, 400),
            (frame(BODY1, ROD1, lean=0.04, **up), 160),
            (frame(BODY1, ROD1, fx=flare(1), **up), 160),
            (frame(BODY1, ROD1, fx=eye(8, 0.2, 2), **up), 180),
            (frame(BODY1, ROD1, fx=eye(16, 1, 2), **up), 420),   # telegraph: time to step out
            (frame(BODY1, ROD1, fx=column(3), rot=10, hand=(0, -12)), 70),
            (frame(BODY1, ROD1, fx=column(9), rot=10, hand=(0, -12)), 220),
            (frame(BODY1, ROD1, fx=column(5, 0.7, False), rot=5, hand=(0, -8)), 140),
            (frame(BODY1, ROD1, fx=column(2, 0.4, False)), 120),
            (hold, 500)]


def anim_guard():
    hold = frame(BODY1, ROD1)
    spots = (76, 98)

    def rings(r, guards=0.0, cols=True):
        def under(s):
            for x in spots:
                if cols:
                    for y in range(10, FLOOR):
                        for dx in range(-5, 6):
                            put(s, x + dx, y, (*GOLD, int(70 * (1 - abs(dx) / 6) * (1 - guards * 0.6))))
                if guards:
                    paste(s, HALBERDIER, x - HALBERDIER.shape[1] // 2, FLOOR - HALBERDIER.shape[0] + 1,
                          alpha=guards, tint=GOLD if guards < 1 else None)
        def fx(s):
            ring(s, HAND[0] - 1, FLOOR + 1, r, max(1, r // 5), GOLD)
            if r > 10:
                ring(s, HAND[0] - 1, FLOOR + 1, r - 8, max(1, (r - 8) // 5), GOLD_DK)
        return under, fx

    def f(r, g, cols=True, **pose):
        u, x = rings(r, g, cols)
        return frame(BODY1, ROD1, under=u, fx=x, **pose)

    down = dict(rot=0, hand=(0, 6), move=(0, 1))
    return [(hold, 400),
            (frame(BODY1, ROD1, rot=0, hand=(0, -10), lean=0.05), 220),
            (f(6, 0, False, **down), 90),
            (f(16, 0, **down), 140),
            (f(28, 0.35, **down), 160),
            (f(40, 0.7), 160),
            (f(52, 1.0, False), 300),
            (f(0, 1.0, False), 600)]


def mantle_piece():
    """What the mantle was: every pixel of the phase-1 body that the soldier body doesn't cover."""
    m = BODY1.copy()
    m[BODY2[..., 3] > 0] = 0
    return m


def anim_mantle():
    hold = frame(BODY1, ROD1)
    piece = mantle_piece()

    def flying(dx, dy, a):
        def fx(s):
            paste(s, piece, KING[0] + dx, KING[1] + dy, alpha=a)
        return fx

    def white(s):
        for y in range(H):
            for x in range(W):
                if s[y, x, 3]:
                    s[y, x, :3] = (s[y, x, :3] * 0.4 + 255 * 0.6).astype(np.uint8)

    shake = [frame(BODY1, ROD1, move=(dx, 0)) for dx in (1, -1, 1, -1)]
    return [(hold, 400)] + [(f, 60) for f in shake] + [
        (frame(BODY1, ROD1, fx=white), 80),
        (frame(BODY2, ROD2, fx=flying(4, -6, 1.0), lean=0.05), 90),
        (frame(BODY2, ROD2, fx=flying(14, -16, 0.8), lean=0.03), 90),
        (frame(BODY2, ROD2, fx=flying(26, -20, 0.55)), 90),
        (frame(BODY2, ROD2, fx=flying(38, -18, 0.3)), 90),
        (frame(BODY2, ROD2, fx=flying(48, -10, 0.12)), 90),
        (frame(BODY2, ROD2, rot=-15, hand=(3, -4)), 250),
        (frame(BODY2, ROD2), 600)]


def anim_charge():
    hold = frame(BODY2, ROD2)
    lance = dict(rot=95, hand=(-4, -10))

    def tip_spark(dx):
        dx = 0 if CUT else dx

        def fx(s):
            gx, gy = gem_at(lance["rot"], hand_at(lance["hand"], (dx, 0)))
            spark(s, gx - 2, gy, 3, CRIMSON_HI)
            puff(s, KING[0] + dx + 40, FLOOR - 2, 2, DUST, DUST_DK)
        return fx

    def dust(dx):
        dx = 0 if CUT else dx

        def fx(s):
            puff(s, KING[0] + dx + 46, FLOOR - 2, 3, DUST, DUST_DK)
            puff(s, KING[0] + dx + 56, FLOOR - 1, 2, DUST, DUST_DK)
        return fx

    return [(hold, 400),
            (frame(BODY2, ROD2, rot=70, hand=(4, -6), lean=0.12, move=(3, 2)), 260),
            (frame(BODY2, ROD2, lean=-0.12, move=(-24, 0), ghosts=((-6, 0.35), (2, 0.2)), fx=dust(-24), **lance), 60),
            (frame(BODY2, ROD2, lean=-0.12, move=(-48, 0), ghosts=((-30, 0.35), (-14, 0.2)), fx=tip_spark(-48), **lance), 160),
            (frame(BODY2, ROD2, lean=-0.05, move=(-52, 0), fx=dust(-52), rot=60, hand=(-2, -4)), 180),
            (frame(BODY2, ROD2, move=(-52, 0)), 300),
            (frame(BODY2, ROD2, move=(-30, 0), ghosts=((-42, 0.2),)), 80),
            (hold, 500)]


def anim_sweep():
    hold = frame(BODY2, ROD2)

    def smear(s):
        h = hand_at((0, -4))
        arc(s, h[0], h[1], 24, 33, 10, 200, CRIMSON_HI, CRIMSON)

    def wave(x, r=12, a=1.0):
        def fx(s):
            if CUT:
                return
            crescent(s, x, FLOOR - r, r, CRIMSON_HI, CRIMSON)
            puff(s, x + r + 3, FLOOR - 1, 1, DUST, DUST_DK)
        return fx

    end = dict(rot=125, hand=(-6, 4), lean=-0.08)
    return [(hold, 400),
            (frame(BODY2, ROD2, rot=-70, hand=(8, -6), lean=0.1), 260),
            (frame(BODY2, ROD2, fx=smear, rot=95, hand=(-4, -4), lean=-0.06), 70),
            (frame(BODY2, ROD2, fx=wave(84, 14), **end), 90),
            (frame(BODY2, ROD2, fx=wave(64, 13), **end), 90),
            (frame(BODY2, ROD2, fx=wave(44, 12), rot=110, hand=(-4, 2)), 90),
            (frame(BODY2, ROD2, fx=wave(24, 10), rot=80), 90),
            (frame(BODY2, ROD2, fx=wave(4, 8), rot=40), 90),
            (hold, 500)]


ANIMS = [("smash", "SCEPTRE SMASH", "PHASE 1 - BASIC ATTACK", anim_smash),
         ("edict", "EDICT OF THE EYE", "PHASE 1 - RANGED", anim_edict),
         ("guard", "CALL THE GUARD", "PHASE 1 - SUMMON", anim_guard),
         ("mantle", "OFF WITH THE MANTLE", "50 PERCENT - PHASE CHANGE", anim_mantle),
         ("charge", "ROYAL CHARGE", "PHASE 2 - DASH", anim_charge),
         ("sweep", "CRIMSON SWEEP", "PHASE 2 - WAVE", anim_sweep)]


def to_img(a):
    return Image.fromarray(a)


def save_gif(frames, path, scale=3, bg=None):
    """Gif of (frame, ms); transparent frames are laid on `bg` (gif has no real alpha)."""
    out = []
    for f, _ in frames:
        im = to_img(f)
        if bg is not None:
            base = Image.new("RGBA", im.size, bg)
            base.alpha_composite(im)
            im = base
        out.append(im.convert("RGB").resize((im.width * scale, im.height * scale), Image.NEAREST))
    out[0].save(path, save_all=True, append_images=out[1:], duration=[d for _, d in frames], loop=0, optimize=False)


def strip(frames, path, bg):
    w, h = frames[0].shape[1], frames[0].shape[0]
    img = Image.new("RGBA", (w * len(frames) + 4 * (len(frames) - 1), h), bg)
    for i, f in enumerate(frames):
        img.alpha_composite(to_img(f), (i * (w + 4), 0))
    img.resize((img.width * 2, h * 2), Image.NEAREST).save(path)


def game_frames(frames):
    """Frames the game plays: without the idle holds at the start and the end (the game shows its idle sprite)."""
    out = list(frames)
    if len(out) > 2 and np.array_equal(out[0][0], out[-1][0]):
        out = out[1:-1]
    elif len(out) > 1:
        out = out[1:]
    return out


def flat(name, w, h, floor, draw):
    """A free-standing effect sprite, drawn with the scene helpers on its own w x h canvas."""
    global W, H, FLOOR
    saved = (W, H, FLOOR)
    W, H, FLOOR = w, h, floor
    s = blank(w, h)
    draw(s)
    W, H, FLOOR = saved
    return s


def fx_sprites():
    """Effects that live apart from the king in the game: the floor eye, the pillar, the crimson wave, the guard light."""
    fx = {
        "floor_eye_0": flat("eye", 37, 9, 3, lambda s: floor_eye(s, 18, 8, 0.2)),
        "floor_eye_1": flat("eye", 37, 9, 3, lambda s: floor_eye(s, 18, 16, 1)),
    }
    for k, (w, core, a) in enumerate(((3, True, 1.0), (9, True, 1.0), (5, False, 0.7), (2, False, 0.4))):
        fx[f"pillar_{k}"] = flat("pillar", 21, 180, 177, lambda s, w=w, core=core, a=a: pillar(s, 10, w, 0, core, a))
    r = 14
    fx["wave"] = flat("wave", 2 * r + 6, 2 * r + 3, 2 * r + 1, lambda s: crescent(s, 3, r + 1, r, CRIMSON_HI, CRIMSON))

    def column(s):
        for y in range(s.shape[0]):
            for dx in range(-5, 6):
                put(s, 5 + dx, y, (*GOLD, int(110 * (1 - abs(dx) / 6) * min(1, y / 30))))
    fx["guard_light"] = flat("light", 11, 96, 95, column)
    return fx


def main():
    import shutil
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    art = os.path.join(root, "Art", "Bosses", "KingAurelian")
    game = os.path.join(OUT_DIR, "Bosses", "KingAurelian")
    old = os.path.join(KING_DIR, "Animations")
    if os.path.isdir(old):
        shutil.rmtree(old)   # moved to Art/Bosses/KingAurelian
    os.makedirs(art, exist_ok=True)

    # 1) scene previews: the king in a little arena with the hero, every ability with its far effects
    scenes = []
    for key, title, sub, fn in ANIMS:
        frames = fn()
        os.makedirs(os.path.join(art, key), exist_ok=True)
        save_gif(frames, os.path.join(art, key, f"{key}_scene.gif"))
        scenes.append((title, sub, frames))
    all_gif(scenes, os.path.join(art, "_all.gif"))

    # 2) game frames: the king alone, transparent, feet at the bottom centre
    use_cut()
    timings = []
    for key, title, sub, fn in ANIMS:
        frames = game_frames(fn())
        folder_art, folder_game = os.path.join(art, key), os.path.join(game, key)
        os.makedirs(folder_game, exist_ok=True)
        for f in os.listdir(folder_game):
            if f.endswith(".png"):
                os.remove(os.path.join(folder_game, f))
        for i, (f, _) in enumerate(frames):
            to_img(f).save(os.path.join(folder_game, f"{key}_{i}.png"))
            to_img(f).save(os.path.join(folder_art, f"{key}_{i}.png"))
        save_gif(frames, os.path.join(folder_art, f"{key}.gif"), bg=hexc("#2a2638"))
        strip([f for f, _ in frames], os.path.join(folder_art, f"{key}_strip.png"), hexc("#2a2638"))
        timings.append(f"{key}: " + ", ".join(str(d) for _, d in frames))
        print(key, len(frames), "frames")

    idle1, idle2 = frame(BODY1, ROD1), frame(BODY2, ROD2)
    for name, f in (("idle_p1", idle1), ("idle_p2", idle2)):
        to_img(f).save(os.path.join(game, f"{name}.png"))
        to_img(f).save(os.path.join(art, f"{name}.png"))
    # the mob sprite (sets the collider): phase-1 idle, cut tight but still centred on the feet
    c = W // 2
    to_img(idle1).crop((c - 34, H - 90, c + 34, H)).save(os.path.join(OUT_DIR, "Mobs", "king_aurelian.png"))

    os.makedirs(os.path.join(game, "fx"), exist_ok=True)
    os.makedirs(os.path.join(art, "fx"), exist_ok=True)
    for name, img in fx_sprites().items():
        to_img(img).save(os.path.join(game, "fx", f"{name}.png"))
        to_img(img).save(os.path.join(art, "fx", f"{name}.png"))

    with open(os.path.join(art, "timings.txt"), "w", encoding="utf8") as f:
        f.write("Frame times in ms, in the order of <anim>_0, _1, ... (KingBoss.cs plays them like this)\n")
        f.write("\n".join(timings) + "\n")
    print("wrote", art, "and", game)


def all_gif(built, path):
    """All animations side by side, on one shared clock; shorter ones hold their last frame."""
    LBL, GAP, COLS = 16, 4, 3
    w, h = built[0][2][0][0].shape[1], built[0][2][0][0].shape[0]
    rows = (len(built) + COLS - 1) // COLS
    GW, GH = COLS * w + (COLS - 1) * GAP, rows * (h + LBL) + (rows - 1) * GAP
    total = max(sum(d for _, d in fr) for _, _, fr in built)
    tick = 30
    out = []
    for t in range(0, total, tick):
        g = Image.new("RGBA", (GW, GH), hexc("#0e0b14"))
        for i, (title, sub, fr) in enumerate(built):
            x0, y0 = (i % COLS) * (w + GAP), (i // COLS) * (h + LBL + GAP)
            acc, cur = 0, fr[-1][0]
            for f, d in fr:
                if t < acc + d:
                    cur = f
                    break
                acc += d
            g.alpha_composite(to_img(cur), (x0, y0 + LBL))
            text(g, x0 + 3, y0 + 2, title, hexc("#eed878"), shadow=OUT)
            text(g, x0 + 3, y0 + 9, sub, hexc("#8e8fa4"))
        out.append(g.convert("RGB").resize((GW * 2, GH * 2), Image.NEAREST))
    out[0].save(path, save_all=True, append_images=out[1:], duration=tick, loop=0)


if __name__ == "__main__":
    main()
