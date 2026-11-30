"""
Main-menu key art (1920x1080, painted raster, not pixel art): the exiled prince at the bottom of the Abyss,
looking up at the thin crack of light where Etheraion and its crown wait. Dark violet depths, god rays,
layered fog, glowing crystals, ash in the air; the hero is the in-game knight scaled up as a dark
silhouette with a gold rim light and his two eyes burning, one ice-blue, one red.

  Assets/Resources/Art/Menu/key_art.png
  Art/Previews/key_art.png (half size)

Run:  python Tools/ArtGen/key_art.py
"""
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
W, H = 1920, 1080
rng = random.Random(7)
np_rng = np.random.default_rng(7)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient():
    top, mid, bot = (32, 22, 52), (14, 10, 24), (6, 4, 10)
    a = np.zeros((H, W, 3), np.float32)
    for y in range(H):
        t = y / H
        c = lerp(top, mid, t / 0.55) if t < 0.55 else lerp(mid, bot, (t - 0.55) / 0.45)
        a[y, :, :] = c
    return a


def add(base, layer, alpha):
    """Screen-like additive light: base + layer * alpha."""
    return np.clip(base + layer * alpha[..., None], 0, 255)


def over(base, color, alpha):
    c = np.array(color, np.float32)
    return base * (1 - alpha[..., None]) + c * alpha[..., None]


def blurred_noise(scale, blur, seed):
    small = np_rng.random((H // scale + 2, W // scale + 2)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im, np.float32) / 255.0


def ridge(y_base, amp, rough, seed):
    r = random.Random(seed)
    pts, x, y = [], 0, y_base
    while x <= W + 40:
        pts.append((x, y))
        x += r.randint(18, 60)
        y = y_base + r.uniform(-amp, amp) * (0.6 + 0.4 * math.sin(x / rough))
    return pts


def silhouette_mask(points, bottom=True):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    poly = points + ([(W + 40, H), (0, H)] if bottom else [(W + 40, 0), (0, 0)])
    d.polygon(poly, fill=255)
    return np.asarray(m, np.float32) / 255.0


def main():
    img = gradient()
    cx = int(W * 0.66)   # the light and the hero sit right of centre; the menu takes the left

    # The crack of daylight far above, and Etheraion's spires in it.
    glow = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(glow)
    d.ellipse([cx - 260, -220, cx + 260, 160], fill=255)
    glow = np.asarray(glow.filter(ImageFilter.GaussianBlur(120)), np.float32) / 255.0
    img = add(img, np.full((H, W, 3), (255, 214, 150), np.float32), glow * 0.95)
    spires = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(spires)
    for i, (dx, h, w) in enumerate([(-120, 70, 14), (-70, 110, 18), (-20, 150, 22), (30, 120, 18), (80, 85, 14), (130, 60, 12)]):
        x = cx + dx
        d.rectangle([x - w // 2, 60 - h + 60, x + w // 2, 120], fill=255)
        d.polygon([(x - w // 2 - 3, 60 - h + 60), (x + w // 2 + 3, 60 - h + 60), (x, 60 - h + 20)], fill=255)
    spires = np.asarray(spires.filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255.0
    img = over(img, (120, 96, 110), spires * 0.55)

    # God rays falling from the crack.
    rays = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(rays)
    for i in range(9):
        a = rng.uniform(-0.42, 0.42)
        spread = rng.uniform(0.03, 0.08)
        top = (cx + rng.uniform(-90, 90), 40)
        L = H * 1.3
        p1 = (top[0] + math.sin(a - spread) * L, top[1] + math.cos(a - spread) * L)
        p2 = (top[0] + math.sin(a + spread) * L, top[1] + math.cos(a + spread) * L)
        d.polygon([top, p1, p2], fill=rng.randint(40, 90))
    rays = np.asarray(rays.filter(ImageFilter.GaussianBlur(28)), np.float32) / 255.0
    fall = np.linspace(1.0, 0.15, H, dtype=np.float32)[:, None]
    img = add(img, np.full((H, W, 3), (235, 200, 255), np.float32), rays * fall * 1.15)

    # Cave walls closing in: three layers, lighter (more fog) the further away.
    for k, (col, base, amp, side) in enumerate([((40, 30, 62), 0.30, 160, 0), ((24, 17, 38), 0.18, 120, 1), ((12, 8, 20), 0.08, 90, 2)]):
        m = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(m)
        r = random.Random(20 + k)
        for left in (True, False):
            pts = []
            for y in range(-20, H + 40, 30):
                inner = W * (base + 0.08 * math.sin(y / 140 + k)) + r.uniform(-amp, amp) * 0.25
                pts.append((inner if left else W - inner * (0.9 if k == 0 else 1.0), y))
            poly = pts + ([(0, H + 40), (0, -20)] if left else [(W, H + 40), (W, -20)])
            d.polygon(poly, fill=255)
        mask = np.asarray(m.filter(ImageFilter.GaussianBlur(3 + 4 * (2 - k))), np.float32) / 255.0
        img = over(img, col, mask * (0.85 + 0.05 * k))
        # Stalactites hanging from that layer.
        st = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(st)
        for _ in range(26):
            x = r.uniform(0, W)
            if abs(x - cx) < 240 and k == 0:
                continue
            ln = r.uniform(60, 260) * (1.3 - 0.3 * k)
            wd = r.uniform(10, 34)
            d.polygon([(x - wd, -10), (x + wd, -10), (x + r.uniform(-6, 6), ln)], fill=255)
        st = np.asarray(st.filter(ImageFilter.GaussianBlur(2 + 3 * (2 - k))), np.float32) / 255.0
        img = over(img, col, st * 0.9)

    # Fog banks.
    for k, (y0, strength, color) in enumerate([(0.55, 0.35, (90, 60, 130)), (0.75, 0.45, (60, 40, 92)), (0.9, 0.55, (40, 26, 60))]):
        n = blurred_noise(60 + 30 * k, 30, k)
        band = np.clip(1 - np.abs(np.linspace(0, 1, H)[:, None] - y0) / 0.18, 0, 1)
        img = over(img, color, n * band * strength)

    # The ledge the hero stands on, with a skull pile and violet crystals.
    ledge_pts = [(cx - 520, H), (cx - 430, 905), (cx - 300, 880), (cx - 160, 872), (cx + 20, 868), (cx + 170, 874),
                 (cx + 300, 890), (cx + 420, 930), (cx + 520, H)]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(ledge_pts, fill=255)
    ledge = np.asarray(m.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0
    img = over(img, (10, 7, 15), ledge)
    rim = Image.new("L", (W, H), 0)
    ImageDraw.Draw(rim).line(ledge_pts[1:-1], fill=255, width=4)
    rim = np.asarray(rim.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255.0
    img = add(img, np.full((H, W, 3), (180, 140, 200), np.float32), rim * 0.35)
    floor = silhouette_mask(ridge(990, 40, 90, 3))
    img = over(img, (6, 4, 9), floor)

    crystals = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(crystals)
    for x, y, h, w in [(cx - 380, 900, 120, 26), (cx - 340, 905, 70, 18), (cx + 330, 905, 140, 30), (cx + 380, 912, 80, 20),
                       (220, 1000, 160, 34), (270, 1010, 90, 22), (W - 160, 995, 130, 28)]:
        d.polygon([(x - w, y), (x - w * 0.3, y - h), (x + w * 0.2, y - h * 0.85), (x + w, y)], fill=255)
    cr = np.asarray(crystals.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    img = over(img, (70, 30, 130), cr)
    inner = np.asarray(crystals.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255.0
    img = add(img, np.full((H, W, 3), (220, 170, 255), np.float32), inner * 0.55)
    bloom = np.asarray(crystals.filter(ImageFilter.GaussianBlur(40)), np.float32) / 255.0
    img = add(img, np.full((H, W, 3), (180, 107, 255), np.float32), bloom * 0.7)

    # The hero: the in-game knight, big, dark, rim-lit from the light above.
    knight = Image.open(os.path.join(ROOT, "Assets", "Resources", "Art", "Hero", "knight_idle0.png")).convert("RGBA")
    S = 13
    knight = knight.crop((24, 20, 84, 64))          # just the knight and his blade
    big = knight.resize((knight.width * S, knight.height * S), Image.NEAREST)
    feet_x, feet_y = (54 - 24) * S, (64 - 8 - 20) * S
    ox, oy = cx - feet_x, 872 - feet_y
    a = np.asarray(big, np.float32)
    alpha = a[..., 3] / 255.0
    body = a[..., :3] * 0.13 + np.array([6, 4, 11], np.float32)   # near-silhouette, the armour's shapes barely there
    # Rim light where the pixel above is empty (light comes from above).
    above = np.zeros_like(alpha); above[S:, :] = alpha[:-S, :]
    left = np.zeros_like(alpha); left[:, S:] = alpha[:, :-S]
    rim = np.clip(alpha - above, 0, 1) * 1.0 + np.clip(alpha - left, 0, 1) * 0.35
    rim_img = Image.fromarray((rim * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
    rim = np.asarray(rim_img, np.float32) / 255.0 * alpha
    body = body + np.array([255, 214, 160], np.float32) * rim[..., None] * 1.1
    hero = np.zeros((H, W, 4), np.float32)
    h, w = alpha.shape
    hero[oy:oy + h, ox:ox + w, :3] = body
    hero[oy:oy + h, ox:ox + w, 3] = alpha
    back = Image.new("L", (W, H), 0)
    ImageDraw.Draw(back).ellipse([cx - 330, 380, cx + 330, 900], fill=255)
    back = np.asarray(back.filter(ImageFilter.GaussianBlur(110)), np.float32) / 255.0
    img = add(img, np.full((H, W, 3), (150, 110, 200), np.float32), back * 0.45)
    img = img * (1 - hero[..., 3:4]) + hero[..., :3] * hero[..., 3:4]

    # The eyes: ice-blue and red, burning.
    for (ex, ey, col, r) in [(54 - 24, 38 - 20, (130, 215, 240), 46), (59.5 - 24, 38 - 20, (255, 50, 70), 52)]:
        x, y = ox + ex * S + S // 2, oy + ey * S + S // 2
        e = Image.new("L", (W, H), 0)
        ImageDraw.Draw(e).ellipse([x - 6, y - 4, x + 6, y + 4], fill=255)
        core = np.asarray(e, np.float32) / 255.0
        halo = np.asarray(e.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255.0
        img = add(img, np.full((H, W, 3), col, np.float32), np.clip(halo * 6, 0, 1) * 0.55 + core)
        streak = Image.new("L", (W, H), 0)
        ImageDraw.Draw(streak).line([(x - 70, y), (x + 70, y)], fill=200, width=2)
        streak = np.asarray(streak.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255.0
        img = add(img, np.full((H, W, 3), col, np.float32), streak * 0.6)

    # A crown of light high in the shaft: what he climbs for.
    crown = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(crown)
    kx, ky = cx, 300
    d.polygon([(kx - 60, ky + 30), (kx - 60, ky - 10), (kx - 35, ky + 8), (kx - 12, ky - 34), (kx, ky - 6), (kx + 12, ky - 34),
               (kx + 35, ky + 8), (kx + 60, ky - 10), (kx + 60, ky + 30)], fill=255)
    c = np.asarray(crown.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255.0
    img = add(img, np.full((H, W, 3), (255, 220, 140), np.float32), c * 0.55)
    img = add(img, np.full((H, W, 3), (255, 200, 120), np.float32), np.asarray(crown.filter(ImageFilter.GaussianBlur(60)), np.float32) / 255.0 * 0.5)

    # Ash and dust in the air: small bright motes, some out of focus.
    motes = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(motes)
    for _ in range(420):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        near = abs(x - cx) < 420
        r = rng.choice([1, 1, 1.5, 2, 3, 5]) if near else rng.choice([1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=rng.randint(70, 255) if near else rng.randint(30, 110))
    m1 = np.asarray(motes.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255.0
    img = add(img, np.full((H, W, 3), (255, 210, 190), np.float32), m1 * 0.7)

    # Grade: deepen the left (the menu lives there), vignette, a little grain.
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.clip(((xx - W * 0.6) / (W * 0.75)) ** 2 + ((yy - H * 0.5) / (H * 0.75)) ** 2, 0, 1)
    img = img * (1 - 0.65 * vig[..., None])
    left_shade = np.clip(1 - xx / (W * 0.55), 0, 1) ** 1.5
    img = img * (1 - 0.45 * left_shade[..., None])
    img = img + np_rng.normal(0, 3.0, img.shape).astype(np.float32)
    img = np.clip(img, 0, 255).astype(np.uint8)

    out = Image.fromarray(img, "RGB")
    path = os.path.join(ROOT, "Assets", "Resources", "Art", "Menu", "key_art.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path)
    prev = os.path.join(ROOT, "Art", "Previews", "key_art.png")
    out.resize((W // 2, H // 2), Image.LANCZOS).save(prev)
    print("key art ->", path)


if __name__ == "__main__":
    main()
