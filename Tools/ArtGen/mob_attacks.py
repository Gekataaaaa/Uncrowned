"""Attack frames for the mobs that mob_art.py has not redrawn yet.

Art/MobAttacks/<mob>/        <mob>_attack0..4.png (idle, windup, strike, impact, recover), a strip of all 5,
                             a x4 preview gif; _all_attacks.png / .gif with everyone.
Assets/Resources/Art/Mobs/Attacks/<sprite>/<sprite>_attack1..4.png
                             what the game plays (frame 0 is the mob's own sprite). These are re-centred on the
                             mob's feet so the bottom-centre pivot works; anything drawn below the feet (dives)
                             is listed in Assets/Scripts/Enemies/MobAttackFrames.cs, which this script writes.

Poses: attack_frames.py (Act I's first seven) and attack_frames2.py (everyone after).
Run: python Tools/ArtGen/mob_attacks.py"""
import os
from PIL import Image, ImageDraw
import attack_frames
import attack_frames2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "Art", "MobAttacks")
GAME = os.path.join(HERE, "..", "..", "Assets", "Resources", "Art", "Mobs", "Attacks")
CS = os.path.join(HERE, "..", "..", "Assets", "Scripts", "Enemies", "MobAttackFrames.cs")
S = 4
BG = (46, 42, 58, 255); GROUND = (30, 26, 38, 255)
LABELS = ["idle", "windup", "strike", "impact", "recover"]
DUR = [350, 280, 90, 180, 220]


def game_frames(s):
    """Frames 1..4 padded so the feet sit on the bottom centre; returns them and the px below the feet."""
    fx = s.L + s.w // 2
    half = max(fx, s.W - fx)
    below = s.H - s.feet
    out = []
    for f in s.frames[1:]:
        img = Image.fromarray(f)
        c = Image.new("RGBA", (2 * half, s.H))
        c.alpha_composite(img, (half - fx, 0))
        out.append(c)
    return out, below


# Mobs redrawn by mob_art.py and the bosses (boss_anims.py) have full animations of their own and need none of these.
DRAWN = os.path.join(GAME, "..", "Anim")
BOSSES = {"grave_gnawer", "mother_of_murmurs", "echo_wyrm", "the_jailer", "ashen_stag", "iron_marshal", "ser_halvard", "high_seer"}
sheets = [(t, s) for t, s in [(t, fn()) for t, fn in attack_frames.ALL] + attack_frames2.build()
          if s.name not in BOSSES and not os.path.exists(os.path.join(DRAWN, s.name, "timings.txt"))]
rows, gifs, notes, registry = [], [], [], []
for title, s in sheets:
    slug = title.lower().replace(" ", "_")
    d = os.path.join(ROOT, slug)
    os.makedirs(d, exist_ok=True)
    frames = [Image.fromarray(f) for f in s.frames]
    strip = Image.new("RGBA", (s.W * len(frames), s.H))
    for i, f in enumerate(frames):
        f.save(os.path.join(d, f"{slug}_attack{i}.png"))
        strip.paste(f, (i * s.W, 0))
    strip.save(os.path.join(d, f"{slug}_attack_strip.png"))
    big = []
    for f in frames:
        c = Image.new("RGBA", (s.W, s.H + 3), BG)
        ImageDraw.Draw(c).rectangle([0, s.feet, s.W, s.H + 3], fill=GROUND)
        c.alpha_composite(f)
        big.append(c.resize((c.width * S, c.height * S), Image.NEAREST))
    big[0].save(os.path.join(d, f"{slug}_attack.gif"), save_all=True, append_images=big[1:],
                duration=DUR, loop=0, disposal=2)
    rows.append((title, big)); gifs.append(big)
    notes.append(f"| {title} | {s.W}x{s.H} | {s.L + s.w // 2}, {s.feet} |")

    g, below = game_frames(s)
    gd = os.path.join(GAME, s.name)
    os.makedirs(gd, exist_ok=True)
    for i, f in enumerate(g, start=1):
        f.save(os.path.join(gd, f"{s.name}_attack{i}.png"))
    registry.append((s.name, below))

# overview sheet + one gif with every mob (in rows of 8)
pad = 16
W = max(sum(b.width for b in bs) + pad * (len(bs) + 1) for _, bs in rows) + 170
H = sum(bs[0].height + pad + 20 for _, bs in rows) + pad
sheet = Image.new("RGBA", (W, H), (24, 22, 30, 255))
dr = ImageDraw.Draw(sheet)
y = pad
for title, bs in rows:
    dr.text((pad, y + bs[0].height // 2), title, fill=(230, 225, 240))
    x = 170
    for i, b in enumerate(bs):
        sheet.paste(b, (x, y + 16)); dr.text((x, y), LABELS[i], fill=(160, 155, 175)); x += b.width + pad
    y += bs[0].height + pad + 20
sheet.save(os.path.join(ROOT, "_all_attacks.png"))

PER_ROW = 8
lines = [gifs[i:i + PER_ROW] for i in range(0, len(gifs), PER_ROW)]
GW = max(sum(g[0].width for g in ln) + 10 * (len(ln) + 1) for ln in lines)
row_h = [max(g[0].height for g in ln) + 20 for ln in lines]
anim = []
for i in range(5):
    c = Image.new("RGBA", (GW, sum(row_h)), (24, 22, 30, 255))
    y0 = 0
    for ln, rh in zip(lines, row_h):
        x = 10
        for g in ln:
            c.paste(g[i], (x, y0 + rh - 10 - g[i].height)); x += g[i].width + 10
        y0 += rh
    anim.append(c.resize((c.width // 2, c.height // 2), Image.NEAREST))
anim[0].save(os.path.join(ROOT, "_all_attacks.gif"), save_all=True, append_images=anim[1:], duration=DUR, loop=0)

with open(CS, "w", encoding="utf8") as f:
    f.write("// Written by Tools/ArtGen/mob_attacks.py - do not edit by hand.\n")
    f.write("using System.Collections.Generic;\n\nnamespace Uncrowned.Enemies\n{\n")
    f.write("    /// <summary>Mobs with attack frames in Resources/Art/Mobs/Attacks/<mob>/<mob>_attack1..4\n")
    f.write("    /// (windup, strike, impact, recover), and how many px of each frame hang below the feet.</summary>\n")
    f.write("    public static class MobAttackFrames\n    {\n")
    f.write("        public static readonly Dictionary<string, int> BelowFeet = new()\n        {\n")
    for name, below in registry:
        f.write(f"            [\"{name}\"] = {below},\n")
    f.write("        };\n    }\n}\n")
print("\n".join(notes))
print(len(registry), "mobs written to", os.path.abspath(GAME))
