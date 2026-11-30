"""
Volume shading for flat pixel shapes, lit from the top-left like the knight:
a thick shadow band on the bottom-right of every shape, crisp highlight specks on its top-left edge,
and cast shadows where one part lies on top of another.

How: the shape's mask is blurred; the blur's gradient is the surface normal, its dot product with the
light tells how much a pixel faces the light. Big shapes get wide bands, thin ones a 1 px edge.
"""
import numpy as np
from PIL import Image, ImageFilter

LIGHT = np.array([-0.6, -0.8])   # towards the light, screen coords (y down)
OUTLINE = (39, 40, 51)            # #272833, never shaded


def dark(c, k=1.0):
    """Shadow tone for any colour: darker and cooler (shadows lean violet, like the knight's)."""
    r, g, b = c[:3]
    return (int(r * (1 - 0.36 * k)), int(g * (1 - 0.40 * k)), int(min(255, b * (1 - 0.26 * k) + 6 * k)), c[3])


def light(c):
    """Lit tone in the colour's own hue: dark stone gets a little lighter, not beige."""
    r, g, b = c[:3]
    return (min(255, int(r * 1.3 + 10)), min(255, int(g * 1.3 + 9)), min(255, int(b * 1.25 + 8)), c[3])


def facing(mask):
    """Per pixel of a bool mask: how much it faces the light (-1 shadow .. 1 lit), and whether it is on the edge."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None, None
    bw, bh = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
    r = int(np.clip(round(min(bw, bh) * 0.22), 1, 5))
    p = 2 * r + 2
    m = np.pad(mask.astype(np.uint8) * 255, p)
    blur = np.asarray(Image.fromarray(m).filter(ImageFilter.GaussianBlur(r)), dtype=float) / 255
    gy, gx = np.gradient(blur)
    s = -(gx * LIGHT[0] + gy * LIGHT[1]) * 2.5 * r
    s = s[p:-p, p:-p]
    # lower parts of a volume sit a little deeper in shadow
    yrel = (np.arange(mask.shape[0])[:, None] - ys.min()) / max(1, bh - 1)
    s = s - 0.3 * (yrel - 0.4)
    e = np.zeros_like(mask)
    pm = np.pad(mask, 1)
    e |= mask & ~pm[:-2, 1:-1]
    e |= mask & ~pm[1:-1, :-2]
    return s, e


def shade_mask(px, mask, tone):
    """Applies tones inside `mask` of the RGBA array `px`; tone(colour, kind) with kind in hi/sh."""
    s, edge = facing(mask)
    if s is None:
        return
    thin = min(np.ptp(np.nonzero(mask)[0]), np.ptp(np.nonzero(mask)[1])) < 2
    for y, x in zip(*np.nonzero(mask)):
        c = tuple(int(v) for v in px[y, x])
        if c[3] == 0 or c[:3] == OUTLINE:
            continue
        if thin:
            kind = "sh" if x + 1 >= mask.shape[1] or not mask[y, x + 1] else None
        elif s[y, x] < -0.28:
            kind = "sh"
        elif s[y, x] > 0.5 and edge[y, x]:
            kind = "hi"
        else:
            kind = None
        if kind:
            px[y, x] = tone(c, kind)


def regions(px, wrap=False, min_px=6):
    """Connected areas of one opaque colour (4-neighbour). With wrap, x = 0 and x = w-1 touch."""
    h, w = px.shape[:2]
    seen = np.zeros((h, w), bool)
    key = (px[..., 0].astype(np.int64) << 24) | (px[..., 1].astype(np.int64) << 16) | (px[..., 2].astype(np.int64) << 8) | px[..., 3]
    opaque = px[..., 3] == 255
    out = []
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0, x0] or not opaque[y0, x0]:
                continue
            k = key[y0, x0]
            stack, pts = [(y0, x0)], []
            seen[y0, x0] = True
            while stack:
                y, x = stack.pop()
                pts.append((y, x))
                for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if wrap:
                        nx %= w
                    if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and key[ny, nx] == k:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            if len(pts) >= min_px:
                out.append(pts)
    return out


def shade_flat(img, wrap=False, min_px=6, skip=()):
    """
    Shades a flat-coloured image region by region (props, background layers). `wrap`: the layer tiles
    sideways, so shapes crossing the seam are shaded as one. Colours in `skip` stay as they are.
    """
    px = np.array(img.convert("RGBA"))
    w = px.shape[1]
    big = np.concatenate([px, px, px], axis=1) if wrap else px   # shapes across the seam stay whole
    work = big.copy()
    skip = {tuple(s[:3]) for s in skip}
    pad = 14
    for pts in regions(big, False, min_px):
        c = tuple(int(v) for v in big[pts[0]])
        if c[:3] == OUTLINE or c[:3] in skip:
            continue
        ys = np.array([p[0] for p in pts])
        xs = np.array([p[1] for p in pts])
        y0, y1 = max(0, ys.min() - pad), min(big.shape[0], ys.max() + pad + 1)
        x0, x1 = max(0, xs.min() - pad), min(big.shape[1], xs.max() + pad + 1)
        mask = np.zeros((y1 - y0, x1 - x0), bool)
        mask[ys - y0, xs - x0] = True
        sub = work[y0:y1, x0:x1]
        shade_mask(sub, mask, lambda col, kind: dark(col) if kind == "sh" else light(col))
    if wrap:
        work = work[:, w:2 * w]
    return Image.fromarray(work)


def shaded(spr, **kw):
    """shade_flat for a (sprite, feet) prop or a plain image."""
    if isinstance(spr, tuple):
        return shade_flat(spr[0], **kw), spr[1]
    return shade_flat(spr, **kw)


def cast_shadow(base, top_alpha, down):
    """Darkens `base` (RGBA array) just below-right of the shape `top_alpha` that is about to cover it."""
    a = top_alpha > 0
    h, w = a.shape
    s = np.zeros_like(a)
    for dx, dy in ((1, 1), (1, 2), (2, 2)):
        s[dy:, dx:] |= a[:h - dy, :w - dx]
    s &= ~a
    for y, x in zip(*np.nonzero(s)):
        c = tuple(int(v) for v in base[y, x])
        if c[3] and c[:3] != OUTLINE:
            base[y, x] = down(c)
