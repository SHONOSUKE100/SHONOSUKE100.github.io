"""A 1-D regression task: two waves on top of each other, observed with noise on part of the axis."""
from __future__ import annotations

import numpy as np

TRAIN_RANGE = (-3.0, 2.0)   # the model only ever sees x in this range
PLOT_RANGE = (-3.0, 4.0)    # x in (2, 4] is never observed: extrapolation
NOISE = 0.1


def true_fn(x: np.ndarray) -> np.ndarray:
    return np.sin(2 * x) + 0.3 * np.cos(5 * x)


def make_data(seed: int, n_train: int = 200, n_test: int = 400) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    x_train = rng.uniform(*TRAIN_RANGE, n_train)
    x_in = rng.uniform(*TRAIN_RANGE, n_test)            # fresh points inside the observed range
    x_out = rng.uniform(TRAIN_RANGE[1], PLOT_RANGE[1], n_test)  # points beyond it
    return {
        "x_train": x_train, "y_train": true_fn(x_train) + rng.normal(0, NOISE, n_train),
        "x_in": x_in, "y_in": true_fn(x_in),
        "x_out": x_out, "y_out": true_fn(x_out),
    }
