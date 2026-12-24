"""Clouds for the wallpaper: small volumes of fog, lit from the upper left.

    pip install numpy scipy pillow
    python clouds.py <output folder> [names]

Each cloud is a heap of balls with a flat base, roughened with noise. Light is
marched down through the fog first, then the picture is marched front to back.
wallpaper.html places the results.
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import zoom

# name: (seed, width, height, balls across, roughness)
CLOUDS = {'big': (4, 880, 344, 9, 0.62), 'wide': (11, 800, 288, 8, 0.66), 'small': (23, 420, 140, 6, 0.8), 'far': (31, 480, 96, 8, 0.85)}


def noise(rng, shape, cell, octaves=6):
    total, amp, out = 0, 1, np.zeros(shape, np.float32)
    for _ in range(octaves):
        coarse = rng.random([max(2, int(s / cell) + 3) for s in shape], np.float32)
        fine = zoom(coarse, max(1, cell), order=1)[:shape[0], :shape[1], :shape[2]] if cell >= 1 else 0
        out += amp * fine
        total += amp
        amp *= 0.55
        cell //= 2
        if cell < 2:
            break
    return out / total


def cloud(seed, w, h, n, rough):
    rng = np.random.default_rng(seed)
    d = int(h * 0.75)
    y, x, z = np.mgrid[0:h, 0:w, 0:d].astype(np.float32)
    base = h * 0.84
    field = np.full((h, w, d), -9, np.float32)
    for i in range(n * 3):
        u = (i % n + 0.5 + rng.uniform(-0.35, 0.35)) / n
        hump = np.sin(np.pi * u) ** 0.8 * rng.uniform(0.6, 1.05)
        r = h * (0.13 + 0.2 * hump) * rng.uniform(0.75, 1.1)
        cx = w * (0.12 + 0.76 * u)
        cy = base - r * 0.6 - rng.random() * hump * h * 0.38
        cz = d / 2 + rng.uniform(-0.16, 0.16) * d
        q = 1 - np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / r
        np.maximum(field, q, out=field)
    lumps = noise(rng, field.shape, 32 if h < 300 else 64)
    field += (lumps - 0.56) * 2.1 * rough
    field -= np.clip((y - base) / (h * 0.09), 0, None)
    edge = np.minimum(np.minimum(x, w - x) / 14, np.minimum(np.minimum(z, d - z) / 6, y / 10))
    dens = np.clip(field * 3.2, 0, 1) * np.clip(edge, 0, 1)

    # How much fog the sun crosses on its way to each point.
    k, slant_x, slant_z = 0.085, 0.75, 0.55
    depth = np.zeros_like(dens)
    for j in range(1, h):
        a = depth[j - 1] + dens[j - 1] * k * 1.35
        a = (1 - slant_x) * a + slant_x * np.roll(a, 1, 0)
        depth[j] = (1 - slant_z) * a + slant_z * np.roll(a, 1, 1)
    sun = 0.62 * np.exp(-depth) + 0.38 * np.exp(-depth * 0.22)

    step = 1 - np.exp(-dens * k * 1.7)
    seen = np.cumprod(1 - step, axis=2)
    weight = step * np.concatenate([np.ones((h, w, 1), np.float32), seen[:, :, :-1]], axis=2)
    alpha = 1 - seen[:, :, -1]
    lit = (weight * sun).sum(2) / np.maximum(alpha, 1e-4)
    lit = np.clip((lit - 0.1) / 0.72, 0, 1)[..., None] ** 0.8
    shade, light = np.array([142, 186, 222]), np.array([255, 255, 255])
    rgb = shade + (light - shade) * lit
    out = np.dstack([rgb, alpha[..., None] * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


if __name__ == '__main__':
    out, names = sys.argv[1], sys.argv[2:] or list(CLOUDS)
    for name in names:
        cloud(*CLOUDS[name]).save(f'{out}/cloud-{name}.png')
