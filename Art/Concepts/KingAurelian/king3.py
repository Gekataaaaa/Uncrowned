"""King Aurelian, own concept "the crown grew in", pose C: stage 3 flat colour masses (STAGE=3) and stages 4-5
light and details (STAGE=5). Profile left, light from the top left. Canvas 90x132, feet on the bottom row."""
import sys, math
sys.path.insert(0, 'C:/Users/20260183/Uncrowned/Tools/ArtGen')
from PIL import Image, ImageDraw
from world import hero, trim
W, H = 90, 132
FL = H - 1
STAGE = int(sys.argv[1]) if len(sys.argv) > 1 else 3
def hx(s): s = s.lstrip('#'); return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
MANTLE = [hx(c) for c in ("#17122a", "#262046", "#3a3066", "#524488")]   # deep royal violet
LINING = [hx(c) for c in ("#8e8270", "#c4b89c", "#e8dcc0")]              # ivory silk inside the collar
GOLD = [hx(c) for c in ("#5e4418", "#9a7428", "#cfa23c", "#f2d470")]
SKIN = [hx(c) for c in ("#5e4a52", "#8c747c", "#b49ca2")]                 # ashen, gaunt
HAIR = [hx(c) for c in ("#7e7a8c", "#b4b0c0", "#e2dfea")]
EYE = [hx(c) for c in ("#4a0812", "#9a1428", "#e0304a", "#ff9aa6")]
ROBE = [hx(c) for c in ("#6e6250", "#a89a7e", "#d2c6a6")]                # pale gilded robe in the opening
IRON = [hx(c) for c in ("#2a2430", "#4a4252", "#6e6478")]
OUTL = hx("#120c18")

def pm(pts):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).polygon(pts, fill=255); return m
def lm(pts, w):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).line(pts, fill=255, width=w); return m

def shade(m, ramp, base=1, lit=1, dark=2, back=None):
    """Flat at stage 3; at 5 a lit rim on the top/left edges, shadow `dark` px deep on the bottom/right edges, and
    the side from column `back` turned from the light."""
    lay = Image.new("RGBA", (W, H)); mp = m.load(); lp = lay.load()
    ins = lambda x, y: 0 <= x < W and 0 <= y < H and mp[x, y]
    for y in range(H):
        for x in range(W):
            if not mp[x, y]:
                continue
            c = ramp[base]
            if STAGE >= 5:
                if back is not None and x >= back:
                    c = ramp[max(0, base - 1)]
                if any(not ins(x + k, y) for k in range(1, dark + 1)) or any(not ins(x, y + k) for k in range(1, dark)):
                    c = ramp[max(0, base - 1)]
                if lit and (not ins(x - 1, y) or not ins(x, y - 1)) and ins(x + 1, y):
                    c = ramp[min(len(ramp) - 1, base + 1)]
            lp[x, y] = c
    return lay

def put(lay, pts, c):
    if STAGE < 5:
        return
    for x, y in pts:
        if 0 <= x < W and 0 <= y < H:
            lay.putpixel((round(x), round(y)), c)

def outline(im):
    out = im.copy(); px = im.load(); po = out.load()
    for y in range(H):
        for x in range(W):
            if not px[x, y][3] and any(0 <= x + dx < W and 0 <= y + dy < H and px[x + dx, y + dy][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                po[x, y] = OUTL
    return out

CX, NECK = 48, 36

def draw():
    out = Image.new("RGBA", (W, H))
    def L(m, r, **k):
        lay = shade(m, r, **k); out.alpha_composite(lay); return lay
    # --- the fan collar standing behind the head: violet outside with gold-edged points; its ivory lining shows
    # to the right of the head
    col = [(CX - 4, NECK + 2), (CX - 2, NECK - 14), (CX + 2, NECK - 8), (CX + 5, NECK - 20), (CX + 8, NECK - 10),
           (CX + 12, NECK - 18), (CX + 13, NECK - 6), (CX + 17, NECK - 12), (CX + 16, NECK + 4)]
    c = L(pm(col), MANTLE, back=CX + 12)
    lin = pm([(CX + 6, NECK + 2), (CX + 7, NECK - 8), (CX + 9, NECK - 4), (CX + 12, NECK - 14), (CX + 12, NECK - 3), (CX + 15, NECK - 8), (CX + 15, NECK + 2)])
    L(lin, LINING, dark=1)
    lay = Image.new("RGBA", (W, H))
    put(lay, [(CX + 5, NECK - 19), (CX + 5, NECK - 18), (CX + 12, NECK - 17), (CX + 12, NECK - 16), (CX + 17, NECK - 11), (CX - 2, NECK - 13)], GOLD[3])
    put(lay, [(CX + 6, NECK - 16), (CX + 7, NECK - 13), (CX + 13, NECK - 13), (CX + 14, NECK - 10), (CX + 16, NECK - 9)], GOLD[2])
    out.alpha_composite(lay)
    # --- the bell mantle with a train behind
    bpts = [(CX - 12, NECK + 4), (CX + 16, NECK + 4), (CX + 17, NECK + 12), (CX + 14, NECK + 30), (CX + 35, FL),
            (CX - 25, FL), (CX - 11, NECK + 30), (CX - 14, NECK + 10)]
    bm = pm(bpts)
    mant = shade(bm, MANTLE, back=CX + 8, dark=2)
    mp = bm.load()
    if STAGE >= 5:
        # three zones across the bell from the light: the front lit, the middle base, the back in shadow
        for y in range(NECK + 4, FL + 1):
            xs = [x for x in range(W) if mp[x, y]]
            if not xs:
                continue
            x0, x1 = xs[0], xs[-1]
            for x in xs:
                t = (x - x0) / max(1, x1 - x0)
                if mant.getpixel((x, y)) == MANTLE[1] and t < 0.3:
                    mant.putpixel((x, y), MANTLE[2])
                elif mant.getpixel((x, y)) == MANTLE[1] and t > 0.62:
                    mant.putpixel((x, y), MANTLE[0])
        # folds: shadow planes right of each groove, widening to the hem; a lit ridge left of each
        for fx, top, lean, wmax in ((CX - 2, NECK + 26, -0.12, 3), (CX + 6, NECK + 20, 0.05, 4), (CX + 15, NECK + 34, 0.3, 4), (CX + 24, NECK + 60, 0.45, 3)):
            for y in range(top, FL + 1):
                x = round(fx + (y - top) * lean)
                for k in range(min(wmax, 1 + (y - top) // 10)):
                    if 0 <= x + k < W and mp[x + k, y]:
                        mant.putpixel((x + k, y), MANTLE[0])
                if 0 <= x - 1 < W and mp[x - 1, y]:
                    mant.putpixel((x - 1, y), MANTLE[3] if y % 11 else MANTLE[2])
        # shoulders lit across the top
        for x in range(CX - 13, CX + 16):
            for y in range(NECK + 4, NECK + 7):
                if mp[x, y] and not mp[x, y - 1]:
                    mant.putpixel((x, y), MANTLE[3]); mant.putpixel((x, y + 1), MANTLE[2])
        # a gold band along the hem, stitched
        for x in range(W):
            for y in (FL - 4, FL - 3):
                if mp[x, y] and mp[x, FL]:
                    mant.putpixel((x, y), GOLD[2] if y == FL - 4 else (GOLD[1] if x % 3 else GOLD[0]))
        # the Eye in the sun, embroidered large on the back of the mantle (one motif, not a scatter)
        ex, ey = CX + 14, NECK + 52
        for r in range(8):
            for ang in range(0, 360, 45):
                if r in (6, 7):
                    x, y = round(ex + r * math.cos(math.radians(ang))), round(ey + r * math.sin(math.radians(ang)))
                    if mp[x, y]:
                        mant.putpixel((x, y), GOLD[1])
        put(mant, [(ex - 3, ey), (ex - 2, ey - 1), (ex - 1, ey - 2), (ex, ey - 2), (ex + 1, ey - 2), (ex + 2, ey - 1), (ex + 3, ey),
                   (ex - 2, ey + 1), (ex - 1, ey + 2), (ex, ey + 2), (ex + 1, ey + 2), (ex + 2, ey + 1)], GOLD[1])
        put(mant, [(ex, ey), (ex, ey - 1), (ex, ey + 1)], EYE[1])
    out.alpha_composite(mant)
    # --- the opening down the front: the pale gilded robe, two gold stripes, a gold band at the opening's edges
    rpts = [(CX - 11, NECK + 8), (CX - 5, NECK + 8), (CX - 12, FL), (CX - 21, FL)]
    rm = pm(rpts)
    robe = shade(rm, ROBE, dark=1)
    rp = rm.load()
    if STAGE >= 5:
        for y in range(NECK + 8, FL + 1):
            xs = [x for x in range(W) if rp[x, y]]
            if not xs:
                continue
            robe.putpixel((xs[-1], y), GOLD[2])                        # the mantle's gold front edge over the robe
            if len(xs) > 4:
                robe.putpixel((xs[0] + len(xs) // 2, y), ROBE[0])         # the robe's centre fold
            if len(xs) > 2:
                robe.putpixel((xs[0], y), GOLD[1])
    out.alpha_composite(robe)
    # a gold chain across the chest from the collar's clasp
    put(out, [(CX - 9, NECK + 7), (CX - 7, NECK + 9), (CX - 5, NECK + 10), (CX - 3, NECK + 11), (CX - 1, NECK + 11), (CX + 1, NECK + 10), (CX + 3, NECK + 9)], GOLD[3])
    put(out, [(CX - 8, NECK + 8), (CX - 6, NECK + 10), (CX - 4, NECK + 11), (CX - 2, NECK + 12), (CX, NECK + 11), (CX + 2, NECK + 10)], GOLD[1])
    put(out, [(CX - 11, NECK + 6), (CX - 10, NECK + 6), (CX - 11, NECK + 7), (CX - 10, NECK + 7)], EYE[2])   # a crimson clasp
    # --- the sceptre: a long iron staff planted ahead, gold bands, a gold cage round a crimson orb
    sh = L(lm([(16, 40), (16, FL)], 3), IRON, dark=1)
    put(out, [(15, y) for y in range(40, FL, 1) if y % 9 == 0] + [(17, y) for y in range(40, FL) if y % 9 == 0], GOLD[2])
    L(pm([(12, 30), (16, 24), (20, 30), (19, 38), (13, 38)]), GOLD, base=2, dark=1)
    L(pm([(14, 30), (16, 28), (18, 30), (18, 35), (14, 35)]), EYE, base=2, dark=1)
    put(out, [(16, 24), (16, 23)], GOLD[3]); put(out, [(15, 30)], EYE[3])
    put(out, [(16, 29), (16, 31), (16, 33), (16, 35)], GOLD[1])                           # the cage's front bar over the orb
    # --- long white hair from under the crown down the back of the neck
    hm = pm([(CX + 2, 14), (CX + 8, 16), (CX + 9, 36), (CX + 4, 40), (CX + 1, 26)])
    hair = shade(hm, HAIR, back=CX + 7)
    put(hair, [(CX + 4, 22), (CX + 5, 26), (CX + 5, 30), (CX + 6, 34)], HAIR[0])
    out.alpha_composite(hair)
    # --- the gaunt face, nose to the left
    fm = pm([(CX - 7, 19), (CX + 6, 19), (CX + 5, 30), (CX - 3, 33), (CX - 8, 27), (CX - 10, 25), (CX - 8, 22)])
    face = shade(fm, SKIN, dark=2)
    put(face, [(CX - 7, 22), (CX - 6, 22), (CX - 5, 22), (CX - 4, 22), (CX - 3, 22)], OUTL)  # the deep socket under the crown
    put(face, [(CX - 6, 23), (CX - 5, 23)], (226, 232, 236, 255))                          # the eye: clouded, no pupil
    put(face, [(CX - 4, 23), (CX - 7, 23)], SKIN[0])
    put(face, [(CX - 6, 24), (CX - 5, 24)], SKIN[0])
    put(face, [(CX - 3, 25), (CX - 2, 26), (CX - 2, 27), (CX - 1, 28)], SKIN[0])           # the hollow cheek
    put(face, [(CX - 4, 24), (CX - 3, 24)], SKIN[2])                                       # the cheekbone, lit
    put(face, [(CX - 9, 24), (CX - 8, 23)], SKIN[2])                                       # the long nose's ridge
    put(face, [(CX - 8, 26)], SKIN[0])
    put(face, [(CX + 2, 22), (CX + 2, 23), (CX + 3, 24), (CX + 2, 25)], SKIN[0])           # the ear
    out.alpha_composite(face)
    # a thin short beard on the chin
    bdm = pm([(CX - 7, 28), (CX - 3, 33), (CX + 2, 31), (CX - 1, 38), (CX - 5, 39), (CX - 8, 33)])
    beard = shade(bdm, HAIR, dark=1)
    put(beard, [(CX - 7, 28), (CX - 6, 28), (CX - 5, 29)], OUTL)                             # thin lips, set hard
    put(beard, [(CX - 4, 33), (CX - 4, 35), (CX - 3, 37)], HAIR[0])
    out.alpha_composite(beard)
    # --- the crown grown into the skull: tall gold, a crimson Eye open in its front, roots of gold running down
    cm = pm([(CX - 7, 21), (CX - 8, 12), (CX - 5, 4), (CX - 2, 9), (CX, 1), (CX + 2, 9), (CX + 5, 4), (CX + 7, 12), (CX + 6, 21)])
    crown = shade(cm, GOLD, base=2, dark=1, back=CX + 4)
    put(crown, [(CX - 5, 5), (CX, 2), (CX + 5, 5)], GOLD[3])
    put(crown, [(CX - 7, 19), (CX - 5, 20), (CX - 3, 19), (CX - 1, 20), (CX + 1, 19), (CX + 3, 20)], GOLD[1])   # the band's lower rim
    out.alpha_composite(crown)
    em = pm([(CX - 5, 13), (CX - 2, 11), (CX + 1, 13), (CX - 2, 16)])
    eye = shade(em, EYE, base=2, dark=1)
    put(eye, [(CX - 2, 12), (CX - 2, 13), (CX - 2, 14), (CX - 2, 15)], EYE[0])          # the slit pupil
    put(eye, [(CX - 4, 13)], EYE[3])
    out.alpha_composite(eye)
    put(out, [(CX - 6, 12), (CX - 5, 11), (CX - 3, 10), (CX - 1, 10), (CX + 1, 11), (CX + 2, 12),
              (CX - 5, 15), (CX - 4, 16), (CX - 2, 17), (CX, 16), (CX + 1, 15)], GOLD[3])  # gold lids round the Eye
    # gold veins: from the crown's band down the temple past the ear into the neck, and one down the brow; the
    # eye and the nose stay clear so the face reads
    put(out, [(CX + 1, 21), (CX + 1, 22), (CX, 23), (CX + 1, 24), (CX + 1, 25), (CX + 2, 26), (CX + 2, 27),
              (CX + 3, 28), (CX + 3, 29), (CX + 3, 30), (CX + 4, 31), (CX + 4, 32), (CX + 5, 33)], GOLD[3])
    put(out, [(CX - 2, 21), (CX - 2, 22)], GOLD[3])
    put(out, [(CX + 2, 25), (CX + 4, 30)], GOLD[2])
    # --- the near arm: a violet sleeve to a gold cuff; long gaunt fingers wrapped round the staff
    sl = pm([(CX - 10, NECK + 8), (CX - 4, NECK + 10), (CX - 18, NECK + 24), (CX - 23, NECK + 25), (CX - 24, NECK + 19)])
    sleeve = shade(sl, MANTLE, base=2, dark=2)
    put(sleeve, [(CX - 9, NECK + 13), (CX - 11, NECK + 15), (CX - 13, NECK + 17), (CX - 15, NECK + 19)], MANTLE[1])   # a fold down it
    out.alpha_composite(sleeve)
    L(pm([(CX - 26, NECK + 18), (CX - 23, NECK + 18), (CX - 23, NECK + 26), (CX - 26, NECK + 26)]), GOLD, base=2, dark=1)
    hd = pm([(18, NECK + 19), (22, NECK + 19), (22, NECK + 25), (18, NECK + 25)])       # the back of the hand
    hand = shade(hd, SKIN, dark=1)
    out.alpha_composite(hand)
    if STAGE >= 5:   # four fingers over the staff, each a lit line with a dark gap under it, and the thumb
        for i, y in enumerate((NECK + 19, NECK + 21, NECK + 23, NECK + 25)):
            put(out, [(14, y), (15, y), (16, y), (17, y)], SKIN[2] if i == 0 else SKIN[1])
            put(out, [(14, y + 1), (15, y + 1)], SKIN[0])
            put(out, [(13, y)], SKIN[0])
        put(out, [(19, NECK + 18), (18, NECK + 17), (17, NECK + 17)], SKIN[1])
        put(out, [(19, NECK + 21), (20, NECK + 22), (21, NECK + 23)], GOLD[3])             # a gold vein on the hand
    else:
        L(pm([(12, NECK + 18), (20, NECK + 17), (22, NECK + 22), (20, NECK + 27), (12, NECK + 26)]), SKIN)
    return outline(out)

def sheet(img, name):
    kn = trim(hero("idle0")); bg = (46, 42, 58, 255); z = 4
    sil = Image.new("RGBA", img.size); sil.paste((20, 14, 28, 255), mask=img.split()[3])
    S = Image.new("RGBA", (W * z * 2 + 20 + (W + kn.width + 10) * 2, H * z), bg)
    S.alpha_composite(img.resize((W * z, H * z), Image.NEAREST), (0, 0))
    s2 = Image.new("RGBA", (W * z, H * z), (150, 150, 160, 255)); s2.alpha_composite(sil.resize((W * z, H * z), Image.NEAREST)); S.alpha_composite(s2, (W * z + 10, 0))
    one = Image.new("RGBA", (W + kn.width + 10, H), bg); one.alpha_composite(img, (0, 0)); one.alpha_composite(kn, (W + 6, H - kn.height))
    S.alpha_composite(one.resize((one.width * 2, H * 2), Image.NEAREST), (W * z * 2 + 20, H * z - H * 2))
    S.save(name)

if __name__ == "__main__":
    k = draw(); k.save(f"king3_s{STAGE}.png"); sheet(k, f"king3_s{STAGE}_sheet.png")
