"""
Status and potion icons (16x16), in the UI skin's palette:

  Assets/Resources/Art/UI/s_<kind>.png      status effects shown by the portrait (HUD): burn, poison, slow,
                                            warcry, and the potion buffs: rage, stoneskin, swift, regen
  Assets/Resources/Art/UI/p_<kind>.png      potion flasks for the belt: heal, mana, rage, stoneskin, swift, regen
  Assets/Resources/Art/UI/round_slot.png    round cell for an effect: light rim (tinted green / red in game), dark well
  Assets/Resources/Art/UI/round_fill.png    solid disc for the cooldown sweep over it
  Art/Previews/status_icons.png

Run:  python Tools/ArtGen/status_icons.py
"""
import os
from PIL import Image, ImageDraw
from pixel import hexc
from ui_skin import OUT_DIR, ROOT, OUTL, GOLD, GOLD_MID, img

FLASK = {   # liquid, highlight
    "heal": ("#c8303c", "#ff7a7a"), "mana": ("#2f6ad8", "#82d7f0"), "rage": ("#e0602a", "#ffc070"),
    "stoneskin": ("#7a7e8c", "#c8ccd8"), "swift": ("#3aa850", "#a0f0a0"), "regen": ("#c84aa0", "#ffa0e0"),
}


def flask(kind):
    liquid, hi = (hexc(c) for c in FLASK[kind])
    im = img(16, 16)
    d = ImageDraw.Draw(im)
    d.rectangle([6, 1, 9, 2], fill=hexc("#8a5a32"), outline=OUTL)          # cork
    d.rectangle([6, 3, 9, 5], fill=hexc("#cfd6e0"), outline=OUTL)          # neck
    d.ellipse([2, 5, 13, 15], fill=hexc("#cfd6e0"), outline=OUTL)          # glass
    d.chord([3, 6, 12, 14], 10, 170, fill=liquid)                          # liquid
    d.point((5, 9), fill=hi); d.point((5, 10), fill=hi); d.point((4, 8), fill=(255, 255, 255, 255))
    return im


def status(kind):
    im = img(16, 16)
    d = ImageDraw.Draw(im)
    if kind == "burn":
        for i, c in enumerate(["#a8281a", "#ff6a2a", "#ffc040", "#fff3b0"]):
            s = 6 - i * 1.5
            d.polygon([(8 - s, 14), (8, 1 + i * 3), (8 + s, 14)], fill=hexc(c))
        d.line([(2, 14), (13, 14)], fill=OUTL)
    elif kind == "poison":
        d.polygon([(8, 1), (13, 9), (12, 12), (9, 14), (6, 14), (3, 12), (2, 9)], fill=hexc("#4ab838"), outline=OUTL)
        d.ellipse([5, 7, 7, 9], fill=hexc("#1a3a10")); d.ellipse([9, 7, 11, 9], fill=hexc("#1a3a10"))
        d.point((5, 5), fill=hexc("#b8f0a0"))
    elif kind == "slow":
        c = hexc("#9ad8ff")
        for a, b in (((8, 1), (8, 14)), ((2, 4), (13, 11)), ((2, 11), (13, 4))):
            d.line([a, b], fill=c, width=1)
        d.ellipse([6, 6, 9, 9], fill=hexc("#e8f8ff"), outline=hexc("#4a8ac8"))
    elif kind == "warcry":
        d.polygon([(2, 6), (8, 3), (8, 12), (2, 9)], fill=GOLD_MID, outline=OUTL)
        d.rectangle([8, 2, 10, 13], fill=GOLD, outline=OUTL)
        for y in (3, 7, 11):
            d.line([(12, y + (1 if y == 7 else 0)), (14, y - 1 if y < 7 else y + 1 if y > 7 else y + 1)], fill=hexc("#ff6a6a"))
    else:   # potion buffs show their flask
        return flask(kind)
    return im


def round_slot():
    im = img(28, 28)
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 27, 27], fill=OUTL)
    d.ellipse([1, 1, 26, 26], fill=hexc("#e8e8f0"))          # rim: white, the game tints it
    d.ellipse([3, 3, 24, 24], fill=hexc("#5a5a66"))
    d.ellipse([4, 4, 23, 23], fill=hexc("#16121c"))          # the well
    d.arc([4, 4, 23, 23], 200, 330, fill=hexc("#0b0910"))
    return im


def round_fill():
    im = img(28, 28)
    ImageDraw.Draw(im).ellipse([3, 3, 24, 24], fill=(255, 255, 255, 255))
    return im


def main():
    parts = {"round_slot": round_slot(), "round_fill": round_fill()}
    for k in FLASK:
        parts["p_" + k] = flask(k)
    for k in ("burn", "poison", "slow", "warcry", "rage", "stoneskin", "swift", "regen"):
        parts["s_" + k] = status(k)
    for n, im in parts.items():
        im.save(os.path.join(OUT_DIR, n + ".png"))
    sheet = Image.new("RGBA", (len(parts) * 31 + 4, 34), hexc("#3a3a44"))
    for i, im in enumerate(parts.values()):
        sheet.alpha_composite(im, (2 + i * 31, 3))
    p = os.path.join(ROOT, "Art", "Previews", "status_icons.png")
    sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(p)
    print("status icons:", len(parts), "->", p)


if __name__ == "__main__":
    main()
