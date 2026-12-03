"""The target image: a small flower drawn here from simple shapes (no external artwork)."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

SIZE = 40   # the drawing; the grid adds padding around it
PAD = 8


def flower(size: int = SIZE, scale: int = 8) -> np.ndarray:
    """RGBA float array (size, size, 4) with premultiplied colour, drawn at `scale`x and downsampled for smooth edges."""
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = s * 0.5, s * 0.40
    # Stem and two leaves.
    d.line([(cx, cy), (cx, s * 0.95)], fill=(46, 125, 50, 255), width=int(s * 0.05))
    d.ellipse([cx - s * 0.30, s * 0.66, cx - s * 0.02, s * 0.80], fill=(67, 160, 71, 255))
    d.ellipse([cx + s * 0.02, s * 0.58, cx + s * 0.30, s * 0.72], fill=(67, 160, 71, 255))
    # Six petals around the centre.
    r = s * 0.17
    for k in range(6):
        a = 2 * math.pi * k / 6
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        d.ellipse([px - s * 0.12, py - s * 0.12, px + s * 0.12, py + s * 0.12], fill=(236, 72, 153, 255))
    d.ellipse([cx - s * 0.10, cy - s * 0.10, cx + s * 0.10, cy + s * 0.10], fill=(250, 204, 21, 255))
    small = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255
    small[..., :3] *= small[..., 3:4]   # premultiply alpha
    return small


def padded() -> np.ndarray:
    return np.pad(flower(), ((PAD, PAD), (PAD, PAD), (0, 0)))
