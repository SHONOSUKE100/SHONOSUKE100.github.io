"""Experiment 1: train every model on several seeds and record errors, curves, and training snapshots.

Run: python run.py   (writes results/01_nonlinear.json)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import seed_everything, write_json  # noqa: E402

from data import PLOT_RANGE, TRAIN_RANGE, make_data, true_fn  # noqa: E402
from models import Polynomial, hidden_features, mlp, predict, train_mlp  # noqa: E402

SEEDS = [0, 1, 2, 3, 4]
# Dense snapshots early, when the curve changes fastest.
SNAPSHOT_STEPS = set(range(0, 500, 10)) | set(range(500, 6001, 50))
GRID = np.linspace(*PLOT_RANGE, 400)
MODELS = {
    "linear": lambda: Polynomial(1),
    "poly3": lambda: Polynomial(3),
    "poly9": lambda: Polynomial(9),
    "mlp_linear": lambda: mlp(64, 2, None),
    "mlp_relu": lambda: mlp(64, 2, "relu"),
    "mlp_tanh": lambda: mlp(64, 2, "tanh"),
}
SIZES = [(4, 1), (16, 1), (64, 1), (16, 2), (64, 2), (64, 3)]  # (width, depth) for the ReLU sweep


def mse(a, b) -> float:
    return float(np.mean((a - b) ** 2))


def evaluate(f, d) -> dict:
    return {"train": mse(f(d["x_train"]), d["y_train"]), "test_in": mse(f(d["x_in"]), d["y_in"]),
            "test_out": mse(f(d["x_out"]), d["y_out"])}


def main() -> None:
    torch.set_num_threads(4)
    result = {"grid": GRID.round(4).tolist(), "true": true_fn(GRID).round(4).tolist(), "seeds": SEEDS,
              "metrics": {}, "curves": {}, "sizes": {}, "config": {"steps": 6000, "lr": 3e-3, "optimizer": "Adam", "noise": 0.1, "n_train": 200}}
    for seed in SEEDS:
        d = make_data(seed)
        if seed == 0:
            result["train_points"] = {"x": d["x_train"].round(4).tolist(), "y": d["y_train"].round(4).tolist()}
        for name, build in MODELS.items():
            seed_everything(seed)
            model = build()
            if isinstance(model, Polynomial):
                model.fit(d["x_train"], d["y_train"])
                f = model
            else:
                snaps = train_mlp(model, d["x_train"], d["y_train"], snapshot_steps=SNAPSHOT_STEPS if (seed == 0 and name == "mlp_relu") else None, grid=GRID)
                if snaps:
                    result["snapshots"] = [{"step": s, "y": p.round(4).tolist()} for s, p in snaps]
                    feats = hidden_features(model, GRID)
                    inside = GRID <= TRAIN_RANGE[1]
                    active = np.argsort(-feats[inside].std(0))[:8]  # the eight features that vary most where data exists
                    result["features"] = feats[:, active].T.round(4).tolist()
                f = lambda x, m=model: predict(m, x)  # noqa: E731
            result["metrics"].setdefault(name, []).append(evaluate(f, d))
            if seed == 0:
                result["curves"][name] = f(GRID).round(4).tolist()
        for width, depth in SIZES:
            seed_everything(seed)
            model = mlp(width, depth, "relu")
            train_mlp(model, d["x_train"], d["y_train"])
            result["sizes"].setdefault(f"{width}x{depth}", []).append(evaluate(lambda x, m=model: predict(m, x), d))
        print("seed", seed, "done", flush=True)
    for name, runs in result["metrics"].items():
        print(f"{name:11} " + "  ".join(f"{k}={np.mean([r[k] for r in runs]):.4f}±{np.std([r[k] for r in runs]):.4f}" for k in runs[0]))
    for name, runs in result["sizes"].items():
        print(f"relu {name:6} " + "  ".join(f"{k}={np.mean([r[k] for r in runs]):.4f}" for k in runs[0]))
    write_json("01_nonlinear.json", result)


if __name__ == "__main__":
    main()
