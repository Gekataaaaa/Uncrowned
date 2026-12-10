"""King Aurelian phase 1, pose C, drawn by the guidelines' stages. stage 3: flat colour masses."""
import sys, random
sys.path.insert(0, 'C:/Users/20260183/Uncrowned/Tools/ArtGen')
from PIL import Image, ImageDraw
from world import hero, trim
W, H = 96, 124
FL = H - 1
def hx(s): s = s.lstrip('#'); return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
MANTLE = [hx(c) for c in ("#1f2442", "#2f3766", "#46508a", "#6470a8")]
ERMINE = [hx(c) for c in ("#8f8a96", "#c9c4cc", "#ebe7ea")]
SPOT = hx("#1c1820")
ROBE = [hx(c) for c in ("#3a1420", "#5c1e2c", "#80303c")]
GOLD = [hx(c) for c in ("#5a4320", "#8a6a2a", "#b8913a", "#d8b85a")]
SKIN = [hx(c) for c in ("#8a5c55", "#b88272", "#dba792")]
BEARD = [hx(c) for c in ("#8a8698", "#c2bece", "#eeecf2")]
GEM = [hx(c) for c in ("#5a0c18", "#a01828", "#e0384a", "#ff9aa0")]
OUTL = hx("#18121e")

def torn(d, x0, x1, y, seed, depth, col=(0, 0, 0, 0)):
    r = random.Random(seed); x = x0
    while x < x1:
        w = r.randint(3, 6)
        if r.random() < 0.65:
            d.polygon([(x, y + 1), (x + w // 2, y - r.randint(1, depth)), (x + w, y + 1)], fill=col)
        x += w

def masses():
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
    # mantle: from the collar over the hump, the back edge trailing long, front edge down to the floor
    d.polygon([(40, 42), (58, 42), (66, 52), (71, 84), (84, 112), (95, FL), (27, FL), (30, 96), (33, 66), (36, 50)], fill=MANTLE[1])
    torn(d, 27, 96, FL, 9, 6)
    # robe: the front panel where the mantle hangs open under the beard
    d.polygon([(33, 66), (40, 66), (41, FL), (29, FL), (30, 96)], fill=ROBE[0])
    torn(d, 29, 42, FL, 4, 4)
    # ermine collar over the shoulders and the hump
    d.polygon([(38, 40), (50, 37), (60, 40), (66, 48), (64, 54), (56, 47), (46, 46), (40, 50)], fill=ERMINE[1])
    # hair behind the head down the nape
    d.polygon([(34, 26), (40, 28), (42, 40), (37, 44), (34, 38)], fill=BEARD[1])
    # head: face profile to the left
    d.polygon([(26, 26), (36, 25), (38, 30), (37, 37), (32, 40), (27, 40), (25, 37), (23, 36), (21, 35), (23, 32), (24, 29)], fill=SKIN[1])
    # beard from the jaw, long, falling forward over the chest
    d.polygon([(25, 36), (28, 39), (36, 38), (38, 44), (37, 60), (33, 70), (29, 74), (27, 64), (24, 50), (23, 40)], fill=BEARD[1])
    # crown slipped onto the brow, tilted forward; one spike broken
    d.polygon([(23, 27), (40, 25), (40, 21), (37, 22), (36, 14), (33, 20), (30, 13), (28, 21), (25, 20), (24, 23), (23, 23)], fill=GOLD[2])
    # near arm: a crimson sleeve from under the mantle, hanging, the hand over the mantle front
    d.polygon([(40, 56), (46, 58), (44, 74), (38, 74), (38, 66)], fill=ROBE[2])
    d.polygon([(37, 73), (45, 73), (44, 77), (37, 77)], fill=ERMINE[1])                      # the ermine cuff
    # sceptre: the shaft through the fist, the head dragging forward near the floor
    d.line([(47, 64), (14, 111)], fill=GOLD[2], width=2)
    d.polygon([(8, 106), (15, 104), (18, 110), (15, 118), (9, 119), (6, 113)], fill=GOLD[1])   # the head's cage
    d.polygon([(10, 108), (14, 107), (16, 112), (13, 117), (9, 116)], fill=GEM[2])            # the gem
    d.polygon([(36, 77), (42, 76), (43, 81), (39, 84), (35, 82)], fill=SKIN[1])              # the fist
    return im

def outline(im):
    out = im.copy(); px = im.load(); po = out.load()
    for y in range(H):
        for x in range(W):
            if px[x, y][3]:
                continue
            if any(0 <= x + dx < W and 0 <= y + dy < H and px[x + dx, y + dy][3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                po[x, y] = OUTL
    return out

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
    m = outline(masses())
    m.save("king_masses.png"); sheet(m, "king_masses_sheet.png")
