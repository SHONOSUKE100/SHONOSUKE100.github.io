"""Fit sin(x) with a one-hidden-layer ReLU network, written in NumPy only.

Each hidden neuron computes relu(w * x + b): a straight line with a single bend at x = -b / w.
The output adds the neurons up, so the network can only draw polylines. This script records
how those polylines approach sin(x) as the number of neurons grows and as training proceeds.

Run: python3 sin_fit.py  (writes sin_fit.json next to this file)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEED = 20261203
X = np.linspace(-np.pi, np.pi, 256)
Y = np.sin(X)
WIDTHS = [1, 2, 4, 8, 32]
STEPS = 20_000
SNAPSHOTS = [0, 100, 500, 2_000, 20_000]


class Net:
    def __init__(self, width: int, rng: np.random.Generator):
        self.w1 = rng.normal(0, 1, width)
        self.b1 = rng.uniform(-np.pi, np.pi, width) * np.abs(self.w1)  # spread the bends over the range
        self.w2 = rng.normal(0, 1 / np.sqrt(width), width)
        self.b2 = 0.0
        self.params = ["w1", "b1", "w2", "b2"]
        self.m = {p: 0.0 for p in self.params}
        self.v = {p: 0.0 for p in self.params}
        self.t = 0

    def hidden(self, x: np.ndarray) -> np.ndarray:
        return np.maximum(0, np.outer(x, self.w1) + self.b1)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return self.hidden(x) @ self.w2 + self.b2

    def bends(self) -> list[float]:
        """x positions of the bends that fall inside the plotted range."""
        xs = -self.b1 / np.where(self.w1 == 0, 1e-12, self.w1)
        return sorted(float(x) for x in xs if -np.pi <= x <= np.pi)

    def step(self, lr: float = 0.01) -> float:
        pre = np.outer(X, self.w1) + self.b1
        h = np.maximum(0, pre)
        err = h @ self.w2 + self.b2 - Y
        loss = float(np.mean(err ** 2))
        d = 2 * err / len(X)
        dh = np.outer(d, self.w2) * (pre > 0)
        grads = {"w2": h.T @ d, "b2": d.sum(), "w1": (dh * X[:, None]).sum(0), "b1": dh.sum(0)}
        self.t += 1
        for p in self.params:  # Adam
            self.m[p] = 0.9 * self.m[p] + 0.1 * grads[p]
            self.v[p] = 0.999 * self.v[p] + 0.001 * grads[p] ** 2
            m_hat = self.m[p] / (1 - 0.9 ** self.t)
            v_hat = self.v[p] / (1 - 0.999 ** self.t)
            setattr(self, p, getattr(self, p) - lr * m_hat / (np.sqrt(v_hat) + 1e-8))
        return loss


def snapshot(net: Net, step: int) -> dict:
    return {
        "step": step,
        "mse": float(np.mean((net(X) - Y) ** 2)),
        "y": [round(float(v), 4) for v in net(X)],
        "bends": [round(b, 4) for b in net.bends()],
        "parts": [[round(float(v), 4) for v in col * w] for col, w in zip(net.hidden(X).T, net.w2)],
        "b2": round(float(net.b2), 4),
    }


def main() -> None:
    result = {"x": [round(float(v), 4) for v in X], "target": [round(float(v), 4) for v in Y], "widths": {}, "training": []}
    for width in WIDTHS:
        net = Net(width, np.random.default_rng(SEED))
        for step in range(STEPS + 1):
            if width == 8 and step in SNAPSHOTS:
                result["training"].append(snapshot(net, step))
            if step < STEPS:
                net.step()
        result["widths"][str(width)] = snapshot(net, STEPS)
        print(f"neurons={width:>2}  mse={result['widths'][str(width)]['mse']:.5f}  bends={len(net.bends())}")
    for s in result["training"]:
        print(f"8 neurons, step {s['step']:>6}: mse={s['mse']:.5f}")
    (HERE / "sin_fit.json").write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
