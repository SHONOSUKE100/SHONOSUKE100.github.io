"""Short videos of a bouncing ball. The physical quantities are kept for evaluation only.

Each video varies the start position and velocity, gravity, bounciness, ball colour, and
ball size. Some videos also have a grey wall in front of the scene that hides the ball.
"""
from __future__ import annotations

import colorsys

import numpy as np

SIZE = 32       # frames are SIZE x SIZE RGB
FRAMES = 24
TRAIN_GRAVITY = (0.15, 0.45)   # pixels / step^2
OOD_GRAVITY = (0.45, 0.6)      # stronger gravity than anything in training


def simulate(rng: np.random.Generator, gravity_range=TRAIN_GRAVITY, occluder_prob: float = 0.5):
    g = rng.uniform(*gravity_range)
    e = rng.uniform(0.6, 0.95)             # coefficient of restitution
    r = rng.uniform(2.5, 4.0)
    x, y = rng.uniform(r, SIZE - r), rng.uniform(r, SIZE * 0.6)
    vx, vy = rng.uniform(-1.5, 1.5), rng.uniform(-1.0, 1.0)
    color = np.array(colorsys.hsv_to_rgb(rng.uniform(), rng.uniform(0.6, 1.0), rng.uniform(0.75, 1.0)))
    occluder = None
    if rng.uniform() < occluder_prob:
        x0 = rng.uniform(4, SIZE - 12)
        occluder = (x0, x0 + rng.uniform(6, 9))   # a vertical wall covering this x range
    states = []
    for _ in range(FRAMES):
        states.append((x, y, vx, vy))
        vy += g
        x, y = x + vx, y + vy
        if x < r:
            x, vx = 2 * r - x, -vx * e
        if x > SIZE - r:
            x, vx = 2 * (SIZE - r) - x, -vx * e
        if y > SIZE - r:   # floor (y grows downward)
            y, vy = 2 * (SIZE - r) - y, -vy * e
        if y < r:
            y, vy = 2 * r - y, -vy * e
    return np.array(states, dtype=np.float32), {"gravity": g, "restitution": e, "radius": r, "color": color, "occluder": occluder}


def render(states: np.ndarray, params: dict) -> tuple[np.ndarray, np.ndarray]:
    """Frames (T, 3, H, W) in [0, 1] and, per frame, whether the ball is hidden by the wall."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    frames = np.zeros((len(states), 3, SIZE, SIZE), dtype=np.float32)
    hidden = np.zeros(len(states), dtype=bool)
    occ = params["occluder"]
    for t, (x, y, _, _) in enumerate(states):
        # Soft edge so sub-pixel motion is visible.
        mask = np.clip(params["radius"] + 0.5 - np.hypot(xx - x, yy - y), 0, 1)
        frames[t] = mask[None] * params["color"][:, None, None]
        if occ:
            wall = (xx >= occ[0]) & (xx < occ[1])
            frames[t][:, wall] = 0.45
            hidden[t] = occ[0] + params["radius"] <= x <= occ[1] - params["radius"]
    return frames, hidden


def dataset(n: int, seed: int, gravity_range=TRAIN_GRAVITY, occluder_prob: float = 0.5) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    frames, states, hidden, phys = [], [], [], []
    for _ in range(n):
        s, p = simulate(rng, gravity_range, occluder_prob)
        f, h = render(s, p)
        frames.append(f)
        states.append(s)
        hidden.append(h)
        phys.append([p["gravity"], p["restitution"], p["radius"]])
    return {"frames": np.stack(frames), "states": np.stack(states), "hidden": np.stack(hidden), "physics": np.array(phys, dtype=np.float32)}
