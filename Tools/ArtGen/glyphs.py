"""
Small signs the windows use in place of words, 14 x 14 art pixels, into Assets/Resources/Art/UI/Hollows:
  i_reroll  two arrows going round: rolled again        i_check   done
  i_next    an arrow to the right                       i_up      raised, higher
  i_sort    three bars, long to short                   i_drop    thrown on the floor
  i_magnet  picked up by itself                         i_dust    gem dust
  i_drag    pull the field about
and the red things of dodge_icons.py as fx_<name> for the play on the death screen.

Run:  python Tools/ArtGen/glyphs.py
"""
import os

from PIL import Image, ImageDraw

import dodge_icons

OUT = os.path.join(dodge_icons.ART, "UI", "Hollows")
TEAL, LIT, DEEP = (79, 196, 200, 255), (168, 244, 240, 255), (36, 98, 108, 255)
INK = (18, 26, 32, 255)
KEY = {"t": TEAL, "l": LIT, "d": DEEP, "r": (206, 62, 66, 255), "R": (136, 34, 50, 255), "w": (226, 232, 236, 255),
       "g": (150, 160, 170, 255), "v": (176, 120, 250, 255), "V": (110, 66, 180, 255), "p": (226, 196, 255, 255)}

SIGNS = {
    "i_next": [
        "..............", "..............", "......l.......", "......ll......", "......tll.....", ".llllllttl....",
        ".ttttttttl....", ".tttttttt.....", ".dddddtt......", "......tt......", "......d.......", "..............",
        "..............", ".............."],
    "i_up": [
        "..............", "......ll......", ".....lttl.....", "....lttttl....", "...lttttttl...", "..lttttttttl..",
        "..dd.tttt.dd..", ".....tttt.....", ".....tttt.....", ".....tttt.....", ".....tttt.....", ".....dddd.....",
        "..............", ".............."],
    "i_check": [
        "..............", "..............", "...........ll.", "..........ltt.", ".........ltt..", "........ltt...",
        ".ll....ltt....", ".ttl..ltt.....", "..ttlltt......", "...tttt.......", "....tt........", "....d.........",
        "..............", ".............."],
    "i_sort": [
        "..............", "..............", ".llllllllllll.", ".tttttttttttt.", "..............", "..............",
        ".llllllll.....", ".tttttttt.....", "..............", "..............", ".llll.........", ".tttt.........",
        "..............", ".............."],
    "i_drop": [
        "..............", "......ll......", "......tt......", "......tt......", "......tt......", "...l..tt..l...",
        "...tt.tt.tt...", "....tttttt....", ".....tttt.....", "......tt......", "..............", ".gggggggggggg.",
        "..d.d.dd.d.d..", ".............."],
    "i_magnet": [
        "..............", "..www....www..", "..www....www..", "..ggg....ggg..", "..rrr....rrr..", "..rrr....rrr..",
        "..rrr....rrr..", "..rrrr..rrrr..", "..Rrrrrrrrr R.".replace(" ", ""), "...Rrrrrrrr...", "....RRRRRR....", "..............",
        "..............", ".............."],
    "i_dust": [
        "..............", "......p.......", ".....pvp......", "......p....p..", "..p...........", "........p.....",
        ".....pv.......", "....pvvv..p...", "...pvvvvv.....", "..pvvpvvvv....", ".pvvvvvvpvv...", ".VvvvvvvvvvV..",
        "..VVVVVVVVV...", ".............."],
    "i_drag": [
        "......l.......", ".....lll......", "......t.......", "......t.......", "..............", ".l.........l..",
        "lltt..l..ttll.", ".l.........l..", "..............", "......t.......", "......t.......", ".....lll......",
        "......l.......", ".............."],
}


def sign(rows):
    im = Image.new("RGBA", (14, 14))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row[:14]):
            if ch in KEY:
                im.putpixel((x, y), KEY[ch])
    return inked(im)


def inked(im):
    """A dark edge around the sign, where there is room."""
    out = im.copy()
    for y in range(14):
        for x in range(14):
            if im.getpixel((x, y))[3] == 0 and any(
                    0 <= x + a < 14 and 0 <= y + b < 14 and im.getpixel((x + a, y + b))[3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), INK)
    return out


def reroll():
    im = Image.new("RGBA", (14, 14))
    d = ImageDraw.Draw(im)
    d.arc([2, 2, 11, 11], 195, 335, fill=TEAL, width=2)
    d.arc([2, 2, 11, 11], 15, 155, fill=TEAL, width=2)
    d.polygon([(8, 5), (12, 5), (12, 1)], fill=LIT)
    d.polygon([(5, 8), (1, 8), (1, 12)], fill=LIT)
    return inked(im)


if __name__ == "__main__":
    made = {n: sign(r) for n, r in SIGNS.items()}
    made["i_reroll"] = reroll()
    for n in dodge_icons.FX:
        made["fx_" + n] = dodge_icons.fx(n)
    for n, im in made.items():
        im.save(os.path.join(OUT, n + ".png"))
    sheet = Image.new("RGBA", (1240, 310), (24, 36, 40, 255))
    for i, n in enumerate(SIGNS | {"i_reroll": 0}):
        sheet.alpha_composite(made[n].resize((84, 84), Image.NEAREST), (10 + i * 100, 10))
    for i, n in enumerate(dodge_icons.FX):
        f = made["fx_" + n]
        sheet.alpha_composite(f.resize((f.width * 4, f.height * 4), Image.NEAREST), (10 + i * 205, 110))
    sheet.save(os.path.join(dodge_icons.ROOT, "Art", "Previews", "glyphs.png"))
