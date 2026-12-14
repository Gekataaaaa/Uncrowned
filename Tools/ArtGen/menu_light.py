"""
Soft light for the main menu (smooth alpha, no dither; imported bilinear, everything under /Menu/ is):

  Assets/Resources/Art/Menu/Light/
    shaft   160x360: pale light from above, soft sides, fading out over its lowest fifth so it melts onto the
            pedestal's capstone instead of ending on a line
    fade    256x1: dark running clear to the right, stretched behind the title and the buttons

Run:  python Tools/ArtGen/menu_light.py
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Resources", "Art", "Menu", "Light")


def shaft():
    w, h = 160, 360
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    k = yy / (h - 1)
    half = 22 + k * 52
    side = np.clip(1 - np.abs(xx + 0.5 - w / 2) / half, 0, 1) ** 1.6
    a = side * (0.16 + 0.10 * k) * np.clip(k * 6, 0, 1) * np.clip((1 - k) / 0.22, 0, 1) ** 1.4
    img = np.dstack([np.full((h, w), 190), np.full((h, w), 240), np.full((h, w), 240), a * 255]).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def fade():
    a = (1 - np.linspace(0, 1, 256)) ** 1.6
    img = np.dstack([np.full((1, 256), 3), np.full((1, 256), 7), np.full((1, 256), 9), a[None] * 255]).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def main():
    os.makedirs(OUT, exist_ok=True)
    shaft().save(os.path.join(OUT, "shaft.png"))
    fade().save(os.path.join(OUT, "fade.png"))
    print("menu light ->", OUT)


if __name__ == "__main__":
    main()
