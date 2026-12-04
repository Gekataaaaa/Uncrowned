"""
The Cathedral of the Eye (3-2), what lies in its ten locations. Day through stained glass: the church of the law.
Here newborns are carried to the Font of Seeing and their eyes inspected; here the law of cursed eyes is read; the
zealots swing their censers, and the High Seer keeps it all with a blindfold that has an eye painted on it: "the law
sees, I need not". The narthex, the nave, the chapel of the saints, the confessionals, the zealots' vestry, the choir,
the baptistery, the hall of the law, the crypt stair, the high altar. Every big object stands in ONE location and
nowhere else (no prayer candles or black candles: Etheraion has them; no lectern: 1-4).
Palette: dark violet stone, white marble #d8d1c2, gold #eed878, dark oak; azure, crimson and gold in the glass.

Writes Assets/Resources/Art/Backgrounds/Scenes/Cathedral/<name>.png and Art/Previews/cathedral_scenes.png.
Run:  python Tools/ArtGen/cathedral_scenes.py
"""
import glob
import math
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STONE = ramp("#6a6488", "#4a4466", "#2c2840")
MARBLE = ramp("#f0ebe0", "#d8d1c2", "#a49c8c")
GOLD = ramp("#fff0a8", "#eed878", "#b38f2e")
OAK = ramp("#8a5e3a", "#6a4428", "#432818")
AZURE = ramp("#6a94d8", "#4472bc", "#2e4e88")
CRIMSON = ramp("#c0505a", "#963440", "#5e2028")
PAPER = ramp("#fff8e8", "#e8dcc0", "#b0a488")
WAX = ramp("#fff6e0", "#e8dcc0", "#b0a488")
IRON = ramp("#8a8a9a", "#5e5e70", "#3a3a4a")
WATER = ramp("#a8d0f0", "#6a9cd0", "#4472bc")
FLAME, HOT = hexc("#ffb03a"), hexc("#fff0a0")

ITEMS = {}
SCALE = 0.58
SIZES = dict(choir_stalls=0.62, organ_console=0.62, great_altar=0.62, confessional=0.62, font_of_seeing=0.62)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def eye_mark(s, x, y, r=4):
    s.e(x - r, y - r // 2 - 1, x + r, y + r // 2 + 1, GOLD)
    s.d.ellipse([(x - 1, y - 1), (x + 1, y + 1)], fill=hexc("#2e4e88"))


def candle(s, x, y, h=8):
    s.r(x, y - h, x + 2, y, WAX)
    s.d.point([(x + 1, y - h - 2)], fill=FLAME)
    s.d.point([(x + 1, y - h - 1)], fill=HOT)


def lines_of_text(s, x0, x1, y0, y1, step=3):
    for y in range(y0, y1, step):
        s.d.line([(x0, y), (x1 - (y * 7) % 5, y)], fill=hexc("#948c80"))


# ------------------------------------------------------------------ 1: the narthex
@item(36, 50)
def holy_water_font(s):
    """A marble stoup by the door, eye-shaped, the water in it still; everyone who comes in touches the Eye."""
    s.r(14, 20, 22, 46, MARBLE).r(8, 44, 28, 49, MARBLE)
    s.e(0, 6, 36, 24, MARBLE).e(4, 9, 32, 17, WATER)
    s.d.ellipse([(15, 10), (21, 16)], fill=hexc("#2e4e88"))


@item(24, 46)
def alms_box(s):
    """An iron-bound alms box on a post, a gold Eye over the slot, the lock heavier than the box."""
    s.r(10, 20, 14, 45, OAK).r(4, 42, 20, 45, OAK)
    s.r(2, 4, 22, 22, OAK).r(2, 8, 22, 10, IRON).r(2, 16, 22, 18, IRON)
    s.r(8, 4, 16, 6, IRON)
    eye_mark(s, 12, 13, 3)


@item(34, 60)
def eye_icon(s):
    """An icon of the Eye on an easel by the door, gold on azure, rubbed thin where the faithful kiss it."""
    s.l([(6, 59), (12, 20)], OAK, 2).l([(28, 59), (22, 20)], OAK, 2)
    s.r(2, 2, 32, 36, GOLD).r(5, 5, 29, 33, AZURE)
    eye_mark(s, 17, 19, 8)
    for k in range(8):
        s.d.point([(17 + (k - 4) * 3, 8 if k % 2 else 30)], fill=hexc("#eed878"))


# ------------------------------------------------------------------ 2: the nave
@item(80, 30)
def toppled_pews(s):
    """Two pews knocked over in the nave when the zealots ran to meet the prince."""
    s.p([(0, 29), (4, 16), (40, 14), (40, 29)], OAK).r(2, 24, 40, 29, OAK)
    s.p([(42, 29), (46, 8), (50, 8), (48, 29)], OAK)
    s.r(46, 20, 80, 24, OAK).r(50, 24, 54, 29, OAK).r(74, 24, 78, 29, OAK)


@item(60, 16)
def kneeler_row(s):
    """A row of crimson kneelers, worn through at the knees."""
    for x in range(0, 60, 12):
        s.r(x, 6, x + 10, 15, CRIMSON)
        s.d.point([(x + 3, 9), (x + 7, 9)], fill=hexc("#5e2028"))


@item(30, 26)
def hymn_books(s):
    """A stack of hymnals, the Eye stamped in gold on every spine, one fallen open."""
    for y, c in ((18, AZURE), (12, CRIMSON), (6, AZURE)):
        s.r(2, y, 22, y + 6, c).r(4, y + 2, 6, y + 4, GOLD)
    s.p([(16, 25), (22, 20), (30, 22), (28, 25)], PAPER)


# ------------------------------------------------------------------ 3: the chapel of the saints
@item(34, 96)
def blindfold_saint(s):
    """A marble saint on a plinth, hands folded, a blindfold over the eyes with an eye painted on it in gold."""
    s.r(2, 86, 32, 95, MARBLE).r(6, 80, 28, 86, MARBLE)
    s.p([(10, 80), (8, 40), (12, 28), (22, 28), (26, 40), (24, 80)], MARBLE)
    s.e(13, 34, 21, 44, MARBLE)
    s.e(11, 10, 23, 28, MARBLE)
    s.r(10, 16, 24, 20, AZURE)
    eye_mark(s, 17, 18, 3)


@item(30, 40)
def reliquary(s):
    """A gold reliquary on its stand: under the glass, a saint's eye, kept for the faithful to be watched by."""
    s.r(12, 22, 18, 39, GOLD).r(6, 36, 24, 39, GOLD)
    s.p([(2, 22), (4, 8), (15, 0), (26, 8), (28, 22)], GOLD)
    s.e(8, 8, 22, 20, WATER)
    s.e(11, 11, 19, 17, MARBLE)
    s.d.ellipse([(14, 13), (16, 15)], fill=hexc("#2e4e88"))


@item(40, 18)
def chapel_kneeler(s):
    """A long kneeler before the saint, a velvet cushion, a prayer card left on it."""
    s.r(0, 8, 40, 17, OAK).r(2, 4, 38, 9, CRIMSON)
    s.r(24, 2, 30, 6, PAPER)


# ------------------------------------------------------------------ 4: the confessionals
@item(60, 90)
def confessional(s):
    """A confessional of dark oak, its grille an Eye: you tell it what you have seen, and it sees you."""
    s.r(0, 10, 60, 89, OAK).p([(0, 10), (30, 0), (60, 10)], OAK)
    s.r(4, 20, 24, 86, OAK).r(36, 20, 56, 86, CRIMSON)
    s.e(24, 34, 36, 46, GOLD)
    s.d.ellipse([(28, 38), (32, 42)], fill=hexc("#1a1424"))
    eye_mark(s, 30, 8, 4)


@item(40, 30)
def sin_ledger(s):
    """The ledger of what was confessed, chained to its chest, in case anyone thought the Eye forgets."""
    s.r(2, 12, 38, 29, OAK).r(2, 16, 38, 18, IRON)
    s.p([(6, 12), (8, 4), (32, 4), (34, 12)], PAPER)
    s.d.line([(20, 4), (20, 12)], fill=hexc("#b0a488"))
    s.l([(34, 8), (38, 14)], IRON, 1)


@item(20, 60)
def penitent_candle(s):
    """A penitent's tall candle on an iron spike, burnt down to a third, the wax run over the spike."""
    s.r(8, 24, 12, 55, IRON).r(2, 54, 18, 59, IRON)
    s.r(6, 8, 14, 26, WAX)
    s.p([(5, 26), (8, 22), (15, 24), (16, 32), (12, 28)], WAX)
    s.d.point([(10, 5), (10, 6)], fill=FLAME)
    s.d.point([(10, 4)], fill=HOT)


# ------------------------------------------------------------------ 5: the zealots' vestry
@item(56, 60)
def censer_rack(s):
    """The zealots' rack of censers, each on its chain, the brass blackened with smoke."""
    s.r(2, 4, 6, 59, OAK).r(50, 4, 54, 59, OAK).r(0, 4, 56, 8, OAK).r(0, 56, 56, 59, OAK)
    for x in (14, 28, 42):
        s.l([(x, 8), (x, 24)], IRON, 1)
        s.e(x - 5, 24, x + 5, 36, GOLD).r(x - 2, 21, x + 2, 25, GOLD)


@item(44, 30)
def incense_sacks(s):
    """Sacks of incense resin, one split and spilling amber grains."""
    s.p([(0, 29), (2, 8), (8, 2), (16, 4), (20, 29)], PAPER)
    s.p([(18, 29), (22, 12), (30, 8), (38, 12), (42, 29)], PAPER)
    s.p([(30, 29), (36, 24), (44, 29)], GOLD)


@item(44, 22)
def fallen_thurible(s):
    """A great thurible fallen off its chain, its lid open, cold ash spilled across the floor."""
    s.e(0, 6, 20, 21, GOLD).p([(2, 8), (10, 0), (18, 8)], GOLD)
    s.l([(18, 10), (40, 18)], IRON, 1)
    s.p([(14, 21), (24, 16), (44, 21)], PAPER)


# ------------------------------------------------------------------ 6: the choir
@item(90, 60)
def choir_stalls(s):
    """The choir stalls of carved oak, a canopy over each seat, an Eye carved in every one."""
    s.r(0, 30, 90, 59, OAK).r(0, 26, 90, 31, OAK)
    for x in range(0, 90, 18):
        s.r(x, 4, x + 2, 30, OAK).p([(x, 6), (x + 9, 0), (x + 18, 6)], OAK)
        eye_mark(s, x + 9, 16, 3)
    s.r(0, 44, 90, 48, OAK)


@item(70, 100)
def organ_console(s):
    """The organ's console and the foot of its pipes, the bench pushed back, a hymn open on the rack."""
    for i, x in enumerate(range(6, 64, 8)):
        h = 60 - abs(i - 3) * 8
        s.r(x, 64 - h, x + 5, 64, GOLD)
        s.d.ellipse([(x + 1, 66 - h), (x + 4, 68 - h)], fill=hexc("#432818"))
    s.r(2, 60, 68, 90, OAK).r(8, 64, 62, 70, MARBLE)
    for x in range(10, 60, 4):
        s.d.line([(x, 64), (x, 68)], fill=hexc("#1a1424"))
    s.r(24, 54, 46, 62, PAPER)
    s.r(14, 92, 56, 96, OAK).r(16, 96, 20, 99, OAK).r(50, 96, 54, 99, OAK)


@item(20, 50)
def music_stand(s):
    """A choirmaster's stand, the baton laid on the sheet."""
    s.r(9, 16, 11, 46, IRON).l([(2, 49), (10, 44), (18, 49)], IRON, 1)
    s.p([(0, 4), (20, 2), (20, 16), (0, 18)], PAPER)
    s.l([(4, 4), (16, 10)], OAK, 1)


# ------------------------------------------------------------------ 7: the baptistery
@item(70, 60)
def font_of_seeing(s):
    """The Font of Seeing: every newborn is lifted over it and their eyes looked into. The prince was too, once."""
    s.r(10, 50, 60, 59, MARBLE)
    s.p([(18, 50), (22, 30), (48, 30), (52, 50)], MARBLE)
    s.e(4, 14, 66, 34, MARBLE).e(10, 17, 60, 27, WATER)
    eye_mark(s, 35, 40, 6)
    s.r(33, 0, 37, 16, GOLD).e(29, 0, 41, 6, GOLD)


@item(36, 56)
def infant_register(s):
    """The register of the newborn on its stand: name, father, eyes. One page cut out, long ago."""
    s.r(16, 22, 20, 52, OAK).r(8, 52, 28, 55, OAK)
    s.p([(0, 22), (36, 14), (36, 22), (0, 30)], OAK)
    s.p([(2, 20), (17, 17), (17, 24), (2, 27)], PAPER)
    s.p([(19, 16), (34, 13), (34, 20), (19, 23)], OAK)


@item(30, 22)
def swaddling_cloths(s):
    """White swaddling cloths folded on a bench by the font, each with the Eye sewn at its corner."""
    s.r(0, 14, 30, 21, OAK)
    for y in (10, 6, 2):
        s.r(3, y, 27, y + 4, MARBLE)
    s.d.point([(24, 4), (24, 8)], fill=hexc("#eed878"))


# ------------------------------------------------------------------ 8: the hall of the law
@item(44, 70)
def tablets_of_law(s):
    """The law cut in two marble tablets on their stand; the last line, on the eyes, added later in a different hand."""
    s.r(4, 62, 40, 69, MARBLE).r(18, 50, 26, 62, MARBLE)
    for x in (2, 23):
        s.p([(x, 50), (x, 10), (x + 9, 2), (x + 19, 10), (x + 19, 50)], MARBLE)
        lines_of_text(s, x + 3, x + 17, 14, 44, 4)
    s.d.line([(26, 46), (39, 46)], fill=hexc("#963440"))
    eye_mark(s, 22, 6, 4)


@item(60, 40)
def judgement_bench(s):
    """The bench where the law sat in judgement on the eyes of the accused, a gold Eye on its back."""
    s.r(0, 20, 60, 39, OAK).r(0, 16, 60, 21, OAK)
    s.r(20, 0, 40, 16, OAK)
    eye_mark(s, 30, 8, 5)
    s.r(4, 24, 56, 28, CRIMSON)


@item(36, 24)
def sealed_scrolls(s):
    """Judgements rolled and sealed in crimson wax, stacked in a basket by the bench."""
    s.p([(0, 10), (36, 10), (32, 23), (4, 23)], OAK)
    for x, y in ((4, 4), (12, 2), (20, 4), (26, 6)):
        s.r(x, y, x + 6, y + 12, PAPER)
        s.e(x + 1, y + 5, x + 5, y + 9, CRIMSON)


# ------------------------------------------------------------------ 9: the crypt stair
@item(90, 40)
def tomb_effigy(s):
    """A Seer's tomb: the effigy lies with folded hands and the blindfold with the painted eye, even in stone."""
    s.r(0, 20, 90, 39, MARBLE)
    for x in range(6, 86, 16):
        s.r(x, 24, x + 10, 36, STONE)
    s.p([(10, 20), (14, 12), (70, 10), (78, 14), (80, 20)], MARBLE)
    s.e(68, 4, 82, 16, MARBLE).r(68, 8, 82, 11, AZURE)
    eye_mark(s, 75, 9, 2)
    s.e(40, 8, 50, 14, MARBLE)


@item(60, 40)
def funeral_bier(s):
    """A bier waiting at the crypt stair, an azure pall over it, two candles at its head."""
    s.r(4, 20, 8, 39, OAK).r(52, 20, 56, 39, OAK).r(0, 18, 60, 22, OAK)
    s.p([(2, 18), (6, 8), (54, 8), (58, 18), (56, 30), (4, 30)], AZURE)
    eye_mark(s, 30, 16, 5)
    candle(s, 2, 8, 6)
    candle(s, 56, 8, 6)


@item(40, 70)
def crypt_gate(s):
    """The iron gate to the crypt stair, an Eye at its crown, chained shut."""
    s.r(0, 4, 4, 69, STONE).r(36, 4, 40, 69, STONE).e(0, 0, 40, 24, STONE)
    s.r(4, 12, 36, 69, IRON)
    for x in range(6, 36, 5):
        s.r(x, 12, x + 1, 69, IRON)
    eye_mark(s, 20, 8, 4)
    s.l([(4, 40), (36, 48)], IRON, 1).r(18, 42, 22, 48, IRON)


# ------------------------------------------------------------------ 10: the high altar
@item(120, 80)
def great_altar(s):
    """The high altar under the rose window: white marble, a gold sunburst behind the Eye, the Seer's place before it."""
    s.r(10, 50, 110, 79, MARBLE).r(4, 46, 116, 52, MARBLE)
    s.r(20, 56, 100, 74, AZURE).r(20, 56, 100, 58, GOLD)
    for k in range(12):
        a = math.pi + k * math.pi / 11
        s.l([(60, 30), (60 + int(math.cos(a) * 30), 30 + int(math.sin(a) * 28))], GOLD, 2)
    s.e(46, 18, 74, 42, GOLD)
    eye_mark(s, 60, 30, 10)
    candle(s, 14, 46, 10)
    candle(s, 104, 46, 10)


@item(16, 80)
def altar_candlestick(s):
    """A gold candlestick taller than a man, its candle burning day and night."""
    s.r(6, 14, 10, 74, GOLD).r(0, 74, 16, 79, GOLD).e(2, 10, 14, 16, GOLD)
    for y in (30, 50):
        s.e(3, y, 13, y + 4, GOLD)
    s.r(6, 0, 10, 10, WAX)
    s.d.point([(8, 0)], fill=FLAME)


@item(30, 12)
def offering_plate(s):
    """The gold plate for offerings set down before the altar, a few coins on it."""
    s.e(0, 2, 30, 11, GOLD).e(4, 3, 26, 8, GOLD)
    s.d.point([(10, 5), (16, 6), (20, 5)], fill=hexc("#b38f2e"))


# ------------------------------------------------------------------ small things
@item(8, 10)
def candle_stub(s):
    candle(s, 3, 9, 5)


@item(16, 8)
def hymn_page(s):
    s.p([(0, 7), (2, 1), (14, 0), (16, 7)], PAPER)


@item(8, 8)
def incense_cone(s):
    s.p([(0, 7), (4, 0), (8, 7)], GOLD)


@item(18, 6)
def eye_beads(s):
    for x in range(0, 18, 4):
        s.e(x, 1, x + 3, 4, AZURE)


@item(10, 8)
def wax_seal(s):
    s.e(0, 0, 10, 8, CRIMSON)


@item(12, 6)
def glass_shards(s):
    s.p([(0, 5), (2, 1), (5, 5)], AZURE).p([(5, 5), (8, 0), (9, 5)], CRIMSON).p([(9, 5), (11, 2), (12, 5)], GOLD)


@item(8, 8)
def offering_coin(s):
    s.e(0, 0, 8, 8, GOLD)


@item(12, 8)
def prayer_card(s):
    s.r(0, 1, 12, 8, PAPER)
    s.d.point([(6, 4)], fill=hexc("#eed878"))


@item(16, 8)
def kneeler_cushion(s):
    s.r(0, 2, 16, 8, CRIMSON)


@item(18, 6)
def gold_thread(s):
    s.l([(0, 4), (6, 1), (12, 4), (18, 2)], GOLD, 1)


@item(16, 6)
def spilled_ash(s):
    s.p([(0, 5), (6, 1), (12, 2), (16, 5)], PAPER)


@item(14, 6)
def lily_stems(s):
    s.l([(0, 5), (12, 3)], OAK, 1)
    s.p([(10, 4), (14, 0), (14, 5)], MARBLE)


STANDS = {}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "Cathedral", "*.png")):
        if os.path.basename(old)[:-4] not in ITEMS:
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        save(img, f"Backgrounds/Scenes/Cathedral/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#3a3448").save(os.path.join(ROOT, "Art", "Previews", "cathedral_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
