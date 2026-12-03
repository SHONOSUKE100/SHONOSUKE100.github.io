"""Experiment 2: watch an MLP bend the plane until two tangled classes become linearly separable.

Run: python run.py   (writes results/02_space_transformation.json)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import RESULTS, seed_everything, write_json  # noqa: E402

from data import DATASETS, make  # noqa: E402
from models import BottleneckMLP, WideMLP, accuracy, train  # noqa: E402

SEEDS = [0, 1, 2, 3, 4]
SNAPSHOTS = set(range(0, 200, 4)) | set(range(200, 1000, 20)) | set(range(1000, 3001, 50))


def grid_lines(lo: float = -1.1, hi: float = 1.1, n_lines: int = 15, n_points: int = 120) -> np.ndarray:
    """Horizontal and vertical lines covering the input square, as (lines, points, 2)."""
    ticks = np.linspace(lo, hi, n_lines)
    pts = np.linspace(lo, hi, n_points)
    horizontal = [np.stack([pts, np.full_like(pts, t)], 1) for t in ticks]
    vertical = [np.stack([np.full_like(pts, t), pts], 1) for t in ticks]
    return np.array(horizontal + vertical)


def to_list(a: np.ndarray, digits: int = 3):
    return np.round(a, digits).tolist()


def linear_probe(train_feats, y_train, test_feats, y_test) -> float:
    return float(LogisticRegression(max_iter=2000).fit(train_feats, y_train).score(test_feats, y_test))


def main() -> None:
    torch.set_num_threads(4)
    lines = grid_lines()
    result = {"config": {"width": 16, "depth": 3, "activation": "tanh", "steps": 3000, "lr": 1e-2, "optimizer": "Adam",
                         "n_train": 2000, "n_test": 1000}, "metrics": {}, "seeds": SEEDS}
    for name in DATASETS:
        for seed in SEEDS:
            (xtr, ytr), (xte, yte) = make(name, seed)
            seed_everything(seed)
            model = BottleneckMLP()
            record = []

            def snapshot(step):
                with torch.no_grad():
                    reps = model.representations(torch.tensor(xte[:600], dtype=torch.float32))
                    grid = model.representations(torch.tensor(lines.reshape(-1, 2), dtype=torch.float32))[-1]
                    record.append({"step": step, "points": to_list(reps[-1].numpy()),
                                   "grid": to_list(grid.numpy().reshape(lines.shape)),
                                   "boundary": to_list(np.concatenate([model.classifier.weight.numpy()[1] - model.classifier.weight.numpy()[0],
                                                                       [model.classifier.bias.numpy()[1] - model.classifier.bias.numpy()[0]]]), 4)})

            keep = seed == 0
            train(model, xtr, ytr, callback=snapshot if keep else None, every=SNAPSHOTS if keep else None)
            with torch.no_grad():
                tr_reps = [r.numpy() for r in model.representations(torch.tensor(xtr, dtype=torch.float32))]
                te_reps = [r.numpy() for r in model.representations(torch.tensor(xte, dtype=torch.float32))]
            m = {
                "input_linear": linear_probe(xtr, ytr, xte, yte),       # a straight line in the original space
                "bottleneck_linear": linear_probe(tr_reps[-1], ytr, te_reps[-1], yte),  # a straight line in the learned space
                "model": accuracy(model, xte, yte),
                "layer_linear": [linear_probe(a, ytr, b, yte) for a, b in zip(tr_reps, te_reps)],
            }
            seed_everything(seed)
            wide = WideMLP()
            train(wide, xtr, ytr, lr=3e-3)
            m["wide_model"] = accuracy(wide, xte, yte)
            result["metrics"].setdefault(name, []).append(m)
            if keep:
                # Per-layer views for the figure: hidden layers are 16-D, so project them with PCA.
                layers = [to_list(PCA(2, random_state=0).fit_transform(r[:600])) for r in te_reps[:-1]] + [to_list(te_reps[-1][:600])]
                with torch.no_grad():
                    wide_rep = wide.representations(torch.tensor(xte[:600], dtype=torch.float32))[0].numpy()
                pca = PCA(2, random_state=0).fit(wide_rep)
                result.setdefault("examples", {})[name] = {
                    "input": to_list(xte[:600]), "labels": yte[:600].tolist(), "grid_input": to_list(lines),
                    "snapshots": record if name == "spiral" else [record[0], record[-1]], "layers": layers,
                    "wide_pca": to_list(pca.transform(wide_rep)), "wide_pca_variance": pca.explained_variance_ratio_.round(3).tolist(),
                }
        ms = result["metrics"][name]
        summary = {k: (np.mean([m[k] for m in ms]), np.std([m[k] for m in ms])) for k in ("input_linear", "bottleneck_linear", "model", "wide_model")}
        print(name, " ".join(f"{k}={v[0]:.3f}±{v[1]:.3f}" for k, v in summary.items()),
              "layers:", np.mean([m["layer_linear"] for m in ms], 0).round(3).tolist(), flush=True)
    save_examples(result.pop("examples"))
    write_json("02_space_transformation.json", result)


def save_examples(examples: dict) -> None:
    """Snapshots for the figures go into a compressed float16 file; they are too large for JSON."""
    arrays = {}
    for name, ex in examples.items():
        snaps = ex["snapshots"]
        arrays[f"{name}/steps"] = np.array([s["step"] for s in snaps])
        arrays[f"{name}/points"] = np.array([s["points"] for s in snaps], dtype=np.float16)
        arrays[f"{name}/grid"] = np.array([s["grid"] for s in snaps], dtype=np.float16)
        arrays[f"{name}/boundary"] = np.array([s["boundary"] for s in snaps], dtype=np.float32)
        arrays[f"{name}/input"] = np.array(ex["input"], dtype=np.float32)
        arrays[f"{name}/labels"] = np.array(ex["labels"])
        arrays[f"{name}/grid_input"] = np.array(ex["grid_input"], dtype=np.float16)
        for k, layer in enumerate(ex["layers"]):
            arrays[f"{name}/layer{k}"] = np.array(layer, dtype=np.float16)
    np.savez_compressed(RESULTS / "02_examples.npz", **arrays)


if __name__ == "__main__":
    main()
