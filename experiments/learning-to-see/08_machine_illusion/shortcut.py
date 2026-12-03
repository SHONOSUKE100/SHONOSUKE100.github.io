"""Experiment 8B: a shape classifier trained where background colour gives the answer away.

Training images: circles on blue and squares on red, for a fraction of the images (the
correlation, swept from 80% to 100%); the rest have the opposite colour. Test images: the
correlated pairing, the reversed pairing, and a neutral grey background. A second model is
trained with random background colours for comparison.

Run: python shortcut.py   (writes results/08_shortcut.json and results/08_shortcut_samples.npz)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import RESULTS, seed_everything, write_json  # noqa: E402

from models import SmallCNN, accuracy, train  # noqa: E402

SIZE = 32
SEEDS = [0, 1, 2, 3, 4]
BLUE, RED, GREY = np.array([0.15, 0.3, 0.8]), np.array([0.8, 0.2, 0.15]), np.array([0.5, 0.5, 0.5])
CORRELATIONS = [1.0, 0.99, 0.95, 0.8]


def draw(shape: int, background: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """A white circle (0) or square (1) of random size and position on a slightly noisy background."""
    img = np.tile((background + rng.normal(0, 0.04, 3)).clip(0, 1)[:, None, None], (1, SIZE, SIZE))
    r = rng.uniform(5, 9)
    cx, cy = rng.uniform(r + 1, SIZE - r - 1, 2)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    mask = np.hypot(xx - cx, yy - cy) <= r if shape == 0 else (np.abs(xx - cx) <= r * 0.85) & (np.abs(yy - cy) <= r * 0.85)
    img[:, mask] = 0.95
    return img.astype(np.float32)


def make(n: int, mode: str, seed: int, correlation: float = 1.0):
    """mode: 'correlated' (circle->blue, square->red for a `correlation` fraction), 'reversed', 'grey', or 'random' (any colour)."""
    rng = np.random.default_rng(seed)
    shapes = rng.integers(0, 2, n)
    imgs = []
    for s in shapes:
        if mode == "correlated":
            bg = (BLUE if s == 0 else RED) if rng.uniform() < correlation else (RED if s == 0 else BLUE)
        elif mode == "reversed":
            bg = RED if s == 0 else BLUE
        elif mode == "grey":
            bg = GREY
        else:
            bg = rng.uniform(0.1, 0.9, 3)
        imgs.append(draw(s, bg, rng))
    return torch.tensor(np.stack(imgs)), torch.tensor(shapes)


def saliency(model, x: torch.Tensor) -> np.ndarray:
    """Absolute input gradient of the predicted class score, summed over colour channels."""
    x = x.clone().requires_grad_(True)
    out = model(x)
    out.gather(1, out.argmax(1, keepdim=True)).sum().backward()
    return x.grad.abs().sum(1).numpy()


def main() -> None:
    torch.set_num_threads(4)
    tests = {mode: make(2000, mode, 1000 + k) for k, mode in enumerate(["correlated", "reversed", "grey"])}
    result = {"config": {"n_train": 6000, "epochs": 5, "correlations": CORRELATIONS}, "seeds": SEEDS,
              "runs": {**{f"corr_{c}": [] for c in CORRELATIONS}, "random_bg": []}}
    settings = [(f"corr_{c}", "correlated", c) for c in CORRELATIONS] + [("random_bg", "random", 1.0)]
    for seed in SEEDS:
        for name, mode, corr in settings:
            seed_everything(seed)
            x, y = make(6000, mode, seed, corr)
            model = train(SmallCNN(3, 2, SIZE), x, y, epochs=5, seed=seed)
            accs = {m: accuracy(model, tx, ty) for m, (tx, ty) in tests.items()}
            result["runs"][name].append(accs)
            print(f"{name} seed {seed}: {accs}", flush=True)
            if seed == 0 and name in ("corr_1.0", "random_bg"):
                sample = {m: tx[:6] for m, (tx, _) in tests.items()}
                with torch.no_grad():
                    preds = {m: model(s).softmax(1)[:, 0].numpy() for m, s in sample.items()}  # P(circle)
                np.savez_compressed(RESULTS / f"08_shortcut_{name}.npz",
                                    **{f"img_{m}": s.numpy() for m, s in sample.items()},
                                    **{f"sal_{m}": saliency(model, s) for m, s in sample.items()},
                                    **{f"pcircle_{m}": p for m, p in preds.items()},
                                    **{f"label_{m}": tests[m][1][:6].numpy() for m in sample},
                                    train=x[:8].numpy(), train_label=y[:8].numpy())
    for name, runs in result["runs"].items():
        print(name, {m: f"{np.mean([r[m] for r in runs]):.3f}±{np.std([r[m] for r in runs]):.3f}" for m in runs[0]})
    write_json("08_shortcut.json", result)


if __name__ == "__main__":
    main()
