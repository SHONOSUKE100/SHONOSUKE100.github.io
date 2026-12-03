"""Two-class 2-D datasets that a straight line cannot separate."""
from __future__ import annotations

import numpy as np


def spiral(n: int, rng: np.random.Generator, turns: float = 1.75, noise: float = 0.025):
    t = np.sqrt(rng.uniform(0.02, 1, n))  # sqrt spreads points evenly along the arms
    label = rng.integers(0, 2, n)
    angle = 2 * np.pi * turns * t + np.pi * label
    x = np.stack([t * np.cos(angle), t * np.sin(angle)], 1) + rng.normal(0, noise, (n, 2))
    return x, label


def circles(n: int, rng: np.random.Generator, noise: float = 0.05):
    label = rng.integers(0, 2, n)
    angle = rng.uniform(0, 2 * np.pi, n)
    r = np.where(label == 0, 0.35, 0.85)
    return np.stack([r * np.cos(angle), r * np.sin(angle)], 1) + rng.normal(0, noise, (n, 2)), label


def moons(n: int, rng: np.random.Generator, noise: float = 0.07):
    label = rng.integers(0, 2, n)
    angle = rng.uniform(0, np.pi, n)
    x = np.where(label[:, None] == 0, np.stack([np.cos(angle), np.sin(angle)], 1),
                 np.stack([1 - np.cos(angle), 0.5 - np.sin(angle)], 1))
    x = (x - [0.5, 0.25]) / 1.3
    return x + rng.normal(0, noise, (n, 2)), label


def xor(n: int, rng: np.random.Generator, noise: float = 0.08):
    centers = np.array([[-0.5, -0.5], [0.5, 0.5], [-0.5, 0.5], [0.5, -0.5]])
    k = rng.integers(0, 4, n)
    return centers[k] + rng.normal(0, noise * 2, (n, 2)), (k >= 2).astype(int)


DATASETS = {"spiral": spiral, "circles": circles, "moons": moons, "xor": xor}


def make(name: str, seed: int, n_train: int = 2000, n_test: int = 1000):
    rng = np.random.default_rng(seed)
    x, y = DATASETS[name](n_train + n_test, rng)
    return (x[:n_train], y[:n_train]), (x[n_train:], y[n_train:])
