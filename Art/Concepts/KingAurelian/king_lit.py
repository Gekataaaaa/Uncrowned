"""King Aurelian phase 1, pose C: stages 4-5 (light from the top left, then details and the Eye's curse) on the
masses of king_draw.py. Each part is its own layer: shaded inside its own mask, then stacked."""
import random
from PIL import Image, ImageDraw
from king_draw import *

CURSE = hx("#2a1030"); CURSE_HI = hx("#c0203a")
LINING = [hx(c) for c in ("#2c0e18", "#4a1826")]

def poly_mask(pts):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).polygon(pts, fill=255); return m

def line_mask(pts, w):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).line(pts, fill=255, width=w); return m

def cut_torn(m, x0, x1, seed, depth):
    torn(ImageDraw.Draw(m), x0, x1, FL, seed, depth, col=0)

def shade(m, ramp, lit=1, dark=2, base=1, back=None):
    """Bands inside a mask: a light rim `lit` px deep on the top/left edges, a shadow `dark` px deep on the
    bottom/right edges; `back`: columns from here right are in shadow (the side turned from the light)."""
    lay = Image.new("RGBA", (W, H)); mp = m.load(); lp = lay.load()
    inside = lambda x, y: 0 <= x < W and 0 <= y < H and mp[x, y]
    for y in range(H):
        for x in range(W):
            if not mp[x, y]:
                continue
            c = ramp[base]
            if back is not None and x >= back:
                c = ramp[max(0, base - 1)]
            if any(not inside(x + k, y + k // 2) for k in range(1, dark + 1)) or any(not inside(x + k, y) for k in range(1, dark + 1)):
                c = ramp[max(0, base - 1)]
            if lit and (not inside(x - 1, y) or not inside(x, y - 1)) and inside(x + 1, y):
                c = ramp[min(len(ramp) - 1, base + 1)]
            lp[x, y] = c
    return lay

def put(lay, pts, c):
    for x, y in pts:
        if 0 <= x < W and 0 <= y < H:
            lay.putpixel((x, y), c)

def quad(p0, p1, w0, w1):
    import math
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    return [(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2), (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2),
            (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2), (p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)]

def sceptre(out, top, butt, gem_at_top):
    sh = line_mask([top, butt], 2)
    out.alpha_composite(shade(sh, GOLD, base=2, dark=1))
    gx, gy = top if gem_at_top else butt
    hm2 = poly_mask([(gx - 4, gy - 2), (gx + 3, gy - 4), (gx + 6, gy + 2), (gx + 3, gy + 8), (gx - 3, gy + 9), (gx - 6, gy + 3)])
    out.alpha_composite(shade(hm2, GOLD, base=1, dark=1))
    gm = poly_mask([(gx - 2, gy), (gx + 2, gy - 1), (gx + 4, gy + 4), (gx + 1, gy + 7), (gx - 3, gy + 6)])
    gem = shade(gm, GEM, base=2, dark=2)
    put(gem, [(gx, gy + 2), (gx, gy + 3), (gx, gy + 4), (gx, gy + 5)], GEM[0])
    put(gem, [(gx - 1, gy + 3), (gx + 1, gy + 3), (gx - 1, gy + 4), (gx + 1, gy + 4)], CURSE_HI)
    put(gem, [(gx - 1, gy)], GEM[3])
    out.alpha_composite(gem)

def arm(out, sh, el, hand):
    up = poly_mask(quad(sh, el, 8, 7))
    out.alpha_composite(shade(up, ROBE, base=2, dark=2))
    fo = poly_mask(quad(el, hand, 7, 9))          # the bell sleeve widens to the wrist
    out.alpha_composite(shade(fo, ROBE, base=2, dark=2))
    import math
    dx, dy = hand[0] - el[0], hand[1] - el[1]; L = math.hypot(dx, dy)
    cuff_c = (hand[0] - dx / L * 2, hand[1] - dy / L * 2)
    cf = poly_mask(quad((cuff_c[0] - dx / L * 2, cuff_c[1] - dy / L * 2), (cuff_c[0] + dx / L * 1, cuff_c[1] + dy / L * 1), 9, 9))
    cuff = shade(cf, ERMINE, dark=1); put(cuff, [(round(cuff_c[0]), round(cuff_c[1]))], SPOT)
    out.alpha_composite(cuff)

def fist(out, c):
    x, y = c
    km = poly_mask([(x - 3, y - 2), (x + 2, y - 3), (x + 3, y + 1), (x + 1, y + 3), (x - 3, y + 2)])
    f = shade(km, SKIN, dark=1)
    put(f, [(x - 2, y), (x - 1, y + 1), (x, y + 1)], SKIN[0])     # the knuckles' line
    put(f, [(x + 1, y - 2), (x + 2, y - 1)], CURSE)
    out.alpha_composite(f)

def draw_grip(out, g):
    kind = g["kind"]
    if kind == "staff":     # leaning on it: butt planted ahead, gem up by his face, the arm reaching forward
        sceptre(out, (19, 46), (19, FL - 1), True)
        arm(out, (45, 50), (38, 64), (22, 64)); fist(out, (20, 64))
    elif kind == "drag":    # the arm hangs at his side, the sceptre trails behind, its head dragging on the floor
        arm(out, (45, 49), (47, 65), (43, 79))
        put(out, [(44, 57), (45, 58), (45, 59), (47, 70), (46, 71), (46, 72), (44, 74), (45, 75)], ROBE[0])   # sleeve folds
        put(out, [(43, 57), (46, 69), (43, 73)], ROBE[2])
        sceptre(out, (43, 82), (74, 112), False)
        for t in (0.25, 0.5, 0.75):   # gold bands on the shaft
            bx, by = round(43 + 31 * t), round(82 + 30 * t)
            put(out, [(bx, by), (bx + 1, by - 1)], GOLD[3]); put(out, [(bx + 1, by + 1)], GOLD[0])
        fist(out, (43, 82))
        put(out, [(41, 83), (42, 84)], GOLD[3]); put(out, [(41, 84)], GEM[2])           # a signet ring
    else:                   # cradled: upright against his chest in the crook of the arm
        sceptre(out, (31, 42), (31, 104), True)
        arm(out, (45, 50), (42, 66), (32, 70)); fist(out, (31, 70))

GRIP = {"kind": "staff"}

def draw():
    out = Image.new("RGBA", (W, H))
    # --- mantle
    mm = poly_mask([(40, 42), (58, 42), (66, 52), (71, 84), (84, 112), (95, FL), (27, FL), (30, 96), (33, 66), (36, 50)])
    cut_torn(mm, 27, 96, 9, 6)
    mant = shade(mm, MANTLE, back=58)
    mp = mm.load()
    # folds: each a plane in shadow to the right of a groove, widening toward the hem, with a lit ridge on its left
    for fx, top, lean, wmax in ((45, 72, 0.08, 3), (54, 62, 0.14, 4), (63, 84, 0.28, 4), (75, 98, 0.42, 3)):
        for y in range(top, FL + 1):
            x = round(fx + (y - top) * lean)
            wd = min(wmax, 1 + (y - top) // 9)
            if 0 <= x - 1 < W and mp[x - 1, y]:
                mant.putpixel((x - 1, y), MANTLE[2])
            for k in range(wd):
                if 0 <= x + k < W and mp[x + k, y]:
                    mant.putpixel((x + k, y), MANTLE[0])
    # torn slits near the hem showing the dark lining
    for sx, sy, n in ((50, 108, 7), (68, 104, 6), (85, 113, 5)):
        for k in range(n):
            x, y = sx + k // 3, sy + k
            if mp[x, y]:
                mant.putpixel((x, y), LINING[0])
            if mp[x + 1, y]:
                mant.putpixel((x + 1, y), LINING[1])
    # under the collar the mantle is in its shadow
    for x in range(36, 68):
        for y in range(44, 58):
            if mp[x, y] and y - 44 < 3 + (x - 36) // 6:
                mant.putpixel((x, y), MANTLE[0])
    # gold trim: down the mantle's front edge and along the hem above the tears; faded embroidered eyes
    rmask = poly_mask([(33, 66), (40, 66), (41, FL), (29, FL), (30, 96)]).load()
    for y in range(60, FL - 6):   # gold trim down the mantle's front edge, where it meets the robe
        xr = max([x for x in range(W) if rmask[x, y]], default=34)
        for k, c in ((1, GOLD[2]), (2, GOLD[1])):
            if mp[xr + k, y]:
                mant.putpixel((xr + k, y), c)
    for x in range(30, W):
        for y in range(FL - 9, FL - 6):
            if mp[x, y] and mp[x, y + 4]:
                mant.putpixel((x, y), GOLD[1] if y == FL - 8 else MANTLE[0])
    out.alpha_composite(mant)
    # --- robe panel in the opening
    rm = poly_mask([(33, 66), (40, 66), (41, FL), (29, FL), (30, 96)]); cut_torn(rm, 29, 42, 4, 4)
    robe = shade(rm, ROBE, lit=1, dark=1, base=1)
    for y in range(68, FL, 1):   # one fold down the middle
        x = 35 + (y - 68) // 14
        if rm.load()[x, y]:
            robe.putpixel((x, y), ROBE[0])
    rp = rm.load()
    for x in range(28, 43):   # a gold belt with a square buckle, and the robe's gold hem
        for y in (70, 71):
            if rp[x, y]:
                robe.putpixel((x, y), GOLD[2] if y == 70 else GOLD[1])
        if rp[x, FL - 5]:
            robe.putpixel((x, FL - 5), GOLD[1])
    put(robe, [(34, 69), (35, 69), (34, 72), (35, 72), (33, 70), (36, 71)], GOLD[3])
    put(robe, [(34, 70), (35, 71)], GEM[1])
    out.alpha_composite(robe)
    # --- ermine collar: lit cream, grey underside, black tails in a loose pattern
    em = poly_mask([(38, 40), (50, 37), (60, 40), (66, 48), (64, 54), (56, 47), (46, 46), (40, 50)])
    erm = shade(em, ERMINE, dark=2)
    put(erm, [(44, 41), (44, 42), (52, 40), (52, 41), (59, 44), (59, 45), (48, 44), (63, 50)], SPOT)
    put(erm, [(41, 47), (55, 45), (62, 52), (48, 38), (57, 41)], SPOT)
    put(erm, [(39, 49), (43, 48), (51, 47), (58, 49), (63, 54)], ERMINE[0])   # tufts along the lower edge
    out.alpha_composite(erm)
    # the head is drawn 1.3x larger than the first pass (the user: the face must read at 1x), pinned at the nape
    S = lambda pts, dy=0: [(38 + (x - 38) * 1.3, 40 + (y - 40) * 1.3 + dy) for x, y in pts]
    # --- hair on the nape
    hm = poly_mask(S([(34, 26), (40, 28), (42, 40), (37, 44), (34, 38)]))
    hair = shade(hm, BEARD)
    put(hair, [(36, 27), (37, 30), (38, 33), (38, 36), (39, 39)], BEARD[0])   # one strand down the nape
    out.alpha_composite(hair)
    # --- head (face x 15-38, y 21-40)
    fm = poly_mask(S([(26, 26), (36, 25), (38, 30), (37, 37), (32, 40), (27, 40), (25, 37), (23, 36), (21, 36), (20.8, 34), (22.4, 32), (24, 29)]))
    face = shade(fm, SKIN, dark=2)
    put(face, [(20, 24), (21, 24), (22, 24), (23, 24), (24, 25)], SKIN[0])          # forehead wrinkles
    put(face, [(21, 26), (22, 26), (23, 26)], SKIN[0])
    put(face, [(19, 27), (20, 27), (21, 27), (22, 27), (23, 27), (24, 28)], BEARD[2])   # the heavy white brow
    put(face, [(20, 28), (21, 28), (22, 28), (23, 28)], BEARD[1])
    put(face, [(20, 29), (21, 29), (22, 29), (23, 29)], SKIN[0])                   # the lid in the brow's shadow
    put(face, [(20, 30), (21, 30)], (236, 226, 214, 255)); put(face, [(22, 30), (23, 30)], OUTL)   # the eye, looking down
    put(face, [(21, 31), (22, 31), (23, 31), (24, 32)], SKIN[0])                   # the bag under it
    put(face, [(18, 28), (17, 29), (16, 30), (15, 31)], SKIN[2])                   # the nose's lit ridge
    put(face, [(17, 33), (18, 34)], SKIN[0])                                       # the nostril
    put(face, [(26, 31), (27, 32), (27, 33), (27, 34)], SKIN[0])                   # the cheek's hollow
    put(face, [(31, 28), (31, 29), (32, 30), (32, 31), (31, 32)], SKIN[0])         # the ear
    put(face, [(32, 28), (33, 29), (33, 30)], SKIN[2])
    out.alpha_composite(face)
    # --- beard: strands as stepped bands
    bm = poly_mask([(17, 35), (24, 39), (35, 38), (38, 44), (37, 60), (33, 70), (29, 74), (27, 64), (24, 50), (20, 42)])
    beard = shade(bm, BEARD, dark=2)
    bp = bm.load()
    for sx, top, lean in ((29, 42, -0.03), (33, 41, -0.07)):   # two long strands, unbroken
        for y in range(top, 70):
            x = round(sx + (y - top) * lean)
            if bp[x, y]:
                beard.putpixel((x, y), BEARD[0])
    for y in range(38, 72):   # the beard's far side, turned from the light
        xs = [x for x in range(W) if bp[x, y]]
        for x in xs[-3:] if len(xs) > 5 else []:
            beard.putpixel((x, y), BEARD[0])
    for sx, top, lean in ((24, 44, 0.03), (31, 50, -0.05), (35, 46, -0.1)):   # finer strands, lit ones too
        for y in range(top, 66):
            x = round(sx + (y - top) * lean)
            if bp[x, y] and bp[x - 1, y]:
                beard.putpixel((x, y), BEARD[2] if sx != 35 else BEARD[0])
    put(beard, [(16, 35), (17, 35), (18, 35), (19, 35), (20, 36), (21, 36), (22, 36), (23, 37)], BEARD[2])  # the moustache
    put(beard, [(17, 36), (18, 36), (19, 36)], BEARD[0])
    put(beard, [(18, 37), (19, 37), (20, 37), (21, 38)], OUTL)                    # the bitter mouth, turned down
    put(beard, [(19, 38), (20, 38)], BEARD[0])
    out.alpha_composite(beard)
    # --- crown: tarnished, cracked, one spike snapped; raised 2 px off the brow so the face shows
    cpts = S([(23, 27), (40, 25), (40, 21), (37, 22), (36, 14), (33, 20), (30, 13), (28, 21), (25, 20), (24, 23), (23, 23)], -2)
    cm = poly_mask(cpts)
    crown = shade(cm, GOLD, base=2, dark=1)
    cmp_ = cm.load()
    for x in range(W):   # the band: a darker lower edge and three jewels
        ys = [y for y in range(H) if cmp_[x, y]]
        if ys:
            crown.putpixel((x, ys[-1]), GOLD[1])
    T = lambda x, y: (round(38 + (x - 38) * 1.3), round(40 + (y - 40) * 1.3 - 2))
    for jx, jy in ((25, 24), (31, 23), (37, 22)):
        x, y = T(jx, jy)
        put(crown, [(x, y), (x + 1, y)], GEM[2]); put(crown, [(x, y - 1)], GEM[3]); put(crown, [(x + 1, y - 1)], GEM[1])
    for bx, by in ((30, 13), (36, 14)):
        put(crown, [T(bx, by)], GOLD[3])
    cx, cy = T(31, 17)
    put(crown, [(cx, cy), (cx, cy + 1), (cx + 1, cy + 2), (cx + 1, cy + 3)], GOLD[0])     # a crack down a spike
    put(crown, [T(26, 22), T(28, 22), T(37, 21)], GOLD[0])                                 # tarnish
    out.alpha_composite(crown)
    # curse veins from under the crown down the temple
    put(out, [(27, 22), (27, 23), (28, 24), (28, 25), (29, 26), (30, 22), (30, 23), (31, 24)], CURSE)
    draw_grip(out, GRIP)
    return outline(out)

if __name__ == "__main__":
    k = draw(); k.save("king_lit.png"); sheet(k, "king_lit_sheet.png")
    b = Image.new("RGBA", k.size, (46, 42, 58, 255)); b.alpha_composite(k); b.resize((W * 7, H * 7), Image.NEAREST).save("king_lit_x7.png")
