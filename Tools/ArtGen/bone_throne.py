"""
The bone throne at the end of the Abyss boss arenas (1-1, 1-2, 1-5): a beast's ribcage for a back, its horned skull
for a crown, tusks for arms, on three stone steps.

  Art/Previews/bone_throne_new.png        old and new, x4
  Art/Previews/bone_throne_arena.png      in the arena, x4
  --install: Assets/Resources/Art/Backgrounds/Props/bone_throne.png

Run:  python Tools/ArtGen/bone_throne.py [--install]
"""
import math
import os
import random
import sys
from PIL import Image
from shade import Sculpt, ramp, hexc
import world as w

BONE = ramp("#352e3e", "#5c5266", "#847888", "#aca0a4")
DEEP = ramp("#1c1726", "#2c2538", "#433a50", "#5c5266")     # bones further back
STONE = ramp("#17131f", "#262033", "#393150", "#544a70")
CLOTH = ramp("#2a0a16", "#4c1222", "#721d33", "#9a3048")
IRON = ramp("#1a1a22", "#30303c", "#4c4c5a", "#74748a")
VIOLET = hexc("#b46bff")
PALE = hexc("#f0dcff")
HOLE = hexc("#120c1a")
W, H, CX = 104, 140, 52


def throne():
    s = Sculpt(W, H)
    rnd = random.Random(4)

    def bone(pts, r0, r1, r=BONE, shift=0, knob=False):
        """A bent bone through `pts`, on both sides of the middle."""
        n = len(pts) - 1
        for m in (1, -1):
            for i in range(n):
                a, b = pts[i], pts[i + 1]
                s.capsule(CX + m * a[0], a[1], CX + m * b[0], b[1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n, r, shift)
            if knob:
                s.ellipse(CX + m * pts[0][0], pts[0][1], r0 + 1.2, r0 + 1, r, shift)

    def curve(x0, y0, x1, y1, bx, by, k=8):
        return [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * bx + t * t * x1, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * by + t * t * y1)
                for t in (i / k for i in range(k + 1))]

    # Tusks fanned out behind the back.
    for tx, ty, bx, by in ((40, 34, 43, 66), (33, 16, 38, 52), (23, 6, 29, 42)):
        bone(curve(16, 84, tx, ty, bx, by), 3.6, 0.8, DEEP, 1)
    # The back: a dark slab, and the hide stretched on it.
    s.poly([(CX - 20, 118), (CX - 22, 60), (CX - 15, 40), (CX, 34), (CX + 15, 40), (CX + 22, 60), (CX + 20, 118)], STONE)
    s.poly([(CX - 13, 104), (CX - 14, 62), (CX - 9, 50), (CX, 46), (CX + 9, 50), (CX + 14, 62), (CX + 13, 104)], CLOTH)
    for x in (-9, -4, 3, 8):                                    # folds and holes
        s.line(CX + x, 58 + abs(x), CX + x + (1 if x > 0 else -1), 101, CLOTH[0])
    # The spine and the ribs that hold it.
    for i in range(6):
        y, wd = 54 + i * 8, 17 - abs(i - 1.5) * 1.2
        bone(curve(3, y, wd, y + 7, wd + 5, y - 5), 2.0, 1.0, BONE, 0)
    for y in range(48, 102, 6):
        s.ellipse(CX, y, 3.2, 2.6, BONE)
        s.dot(CX - 1, y + 2, BONE[0]); s.dot(CX, y + 2, BONE[0])
    # Side posts: long bones bound with iron.
    for a, b in (((21, 112), (23, 78)), ((23, 78), (20, 46))):
        bone([a, b], 3.4, 2.8, BONE, 0, True)
    for y in (64, 94):
        for m in (1, -1):
            for yy in range(3):
                s.line(CX + m * 22 - 4, y + yy, CX + m * 22 + 4, y + yy, IRON[2 - yy])
    # Seat, its front, the runner down the steps.
    s.poly([(CX - 25, 103), (CX + 25, 103), (CX + 28, 110), (CX - 28, 110)], STONE, 1)
    s.poly([(CX - 17, 100), (CX + 17, 100), (CX + 20, 107), (CX - 20, 107)], CLOTH, 1)
    s.poly([(CX - 27, 110), (CX + 27, 110), (CX + 25, 123), (CX - 25, 123)], STONE)
    for x in (-21, -14, -7, 7, 14, 21):                         # teeth under the seat
        s.capsule(CX + x, 111, CX + x, 117, 1.9, 0.6, BONE)
    # Arms: tusks curling forward, a small skull on the end of each.
    bone(curve(21, 90, 33, 96, 30, 83), 3.2, 3.0)
    bone([(31, 98), (30, 121)], 2.8, 2.4, BONE, -1, True)

    def skull(x, y, k=1.0):
        s.ellipse(x, y, 5.4 * k, 4.8 * k, BONE)
        s.ellipse(x, y + 4 * k, 3.4 * k, 3 * k, BONE)
        for m in (-1, 1):
            ex = x + m * 2.2 * k
            for dx in (-1, 0, 1) if k >= 1 else (0, 1):
                for dy in (0, 1):
                    s.dot(ex + dx * 0.9, y + dy + 0.5, HOLE)
        s.dot(x, y + 3 * k, HOLE)
        for dx in (-2, 0, 2):
            s.dot(x + dx, y + 6 * k, BONE[0])

    for m in (1, -1):
        skull(CX + m * 34, 95)
    # Steps.
    for y, half in ((122, 34), (128, 41), (134, 48)):
        for yy in range(6):
            s.line(CX - half, y + yy, CX + half, y + yy, STONE[3] if yy == 0 else STONE[2] if yy < 3 else STONE[1])
        for _ in range(5):
            x = CX + rnd.randint(-half + 3, half - 3)
            s.line(x, y + 1, x + rnd.randint(-1, 1), y + 5, STONE[0])
    s.poly([(CX - 9, 108), (CX + 9, 108), (CX + 11, 122), (CX - 11, 122)], CLOTH)
    for y, h_ in ((122, 11), (128, 12), (134, 13)):
        for yy in range(6):
            s.line(CX - h_, y + yy, CX + h_, y + yy, CLOTH[3] if yy == 0 else CLOTH[2] if yy < 3 else CLOTH[1])
    for m in (1, -1):                                          # skulls heaped at the foot
        for dx, dy, k in ((37, 130, 0.9), (44, 131, 0.8), (40, 124, 0.8)):
            skull(CX + m * dx, dy, k)
    # The great skull on top: horns, brow, sockets with abyss light, muzzle, fangs.
    bone(curve(8, 26, 25, 4, 25, 26), 3.6, 0.7)
    s.ellipse(CX, 28, 12, 10, BONE)
    s.capsule(CX, 32, CX, 45, 7.5, 5, BONE)
    bone([(9, 30), (5, 39)], 2.4, 1.6)
    bone([(2, 25), (10, 24)], 2.2, 1.6, BONE, 1)               # brow
    for m in (1, -1):
        for yy, (a, b) in enumerate(((3, 8), (3, 9), (3, 9), (4, 8))):
            for x in range(a, b + 1):
                s.dot(CX + m * x - (m < 0), 28 + yy, HOLE)
        for x, yy, c in ((5, 29, PALE), (6, 29, VIOLET), (5, 30, VIOLET), (6, 30, VIOLET), (7, 30, hexc("#7a35c8"))):
            s.dot(CX + m * x - (m < 0), yy, c)
        for yy in range(3):
            s.dot(CX + m * 2 - (m < 0), 41 + yy, HOLE)
        s.capsule(CX + m * 5, 47, CX + m * 4.6, 55, 1.8, 0.6, BONE, 1)
    for x in (-2, 0, 2):
        s.capsule(CX + x, 48, CX + x, 51, 1.0, 0.5, BONE)
    s.line(CX - 1, 20, CX + 1, 24, BONE[0]); s.line(CX + 1, 24, CX, 27, BONE[0])   # a crack
    s.selout()
    img = s.image()
    b = img.getbbox()
    return img.crop((b[0], b[1], b[2], b[3]))


def main():
    new = throne()
    old = Image.open(os.path.join(w.OUT_DIR, "Backgrounds/Props/bone_throne.png")).convert("RGBA")
    S = Image.new("RGBA", (200, 150), hexc("#241d30"))
    S.alpha_composite(old, (10, 146 - old.height)); S.alpha_composite(new, (90, 146 - new.height))
    w.save(S, "Previews/bone_throne_new.png", 4)
    A = os.path.join(w.OUT_DIR, "Backgrounds/1-5_BossArena/")
    lay = lambda n: Image.open(A + n + ".png").convert("RGBA")
    arena = lay("0_sky")
    arena.alpha_composite(lay("1_back"))
    for x in range(0, 320, 36):
        arena.alpha_composite(lay("ground_tile"), (x, 150)) if x + 36 <= 320 else arena.paste(lay("ground_tile"), (x, 150))
        arena.paste(lay("road_top"), (x, 138))
    arena.alpha_composite(new, (190 - new.width // 2 + 12, 139 - new.height))
    w.save(arena, "Previews/bone_throne_arena.png", 4)
    if "--install" in sys.argv:
        w.save(new, "Backgrounds/Props/bone_throne.png")
    print(new.size)


if __name__ == "__main__":
    main()
