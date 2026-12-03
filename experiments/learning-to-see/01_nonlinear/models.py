"""Models compared in experiment 1: closed-form polynomial fits and small MLPs."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn


class Polynomial:
    """Least-squares polynomial of a given degree (degree 1 is linear regression)."""

    def __init__(self, degree: int):
        self.degree = degree

    def fit(self, x: np.ndarray, y: np.ndarray) -> "Polynomial":
        # Scale x so high powers stay well conditioned.
        self.scale = np.abs(x).max()
        self.coef = np.polynomial.polynomial.polyfit(x / self.scale, y, self.degree)
        return self

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return np.polynomial.polynomial.polyval(x / self.scale, self.coef)


def mlp(width: int = 64, depth: int = 2, activation: str | None = "relu") -> nn.Sequential:
    acts = {"relu": nn.ReLU, "tanh": nn.Tanh, None: nn.Identity}
    layers: list[nn.Module] = []
    d_in = 1
    for _ in range(depth):
        layers += [nn.Linear(d_in, width), acts[activation]()]
        d_in = width
    layers.append(nn.Linear(d_in, 1))
    return nn.Sequential(*layers)


def train_mlp(model: nn.Module, x: np.ndarray, y: np.ndarray, steps: int = 6000, lr: float = 3e-3,
              snapshot_steps: set[int] | None = None, grid: np.ndarray | None = None):
    """Full-batch Adam on the squared error. Optionally records predictions on `grid` during training."""
    xt = torch.tensor(x, dtype=torch.float32)[:, None]
    yt = torch.tensor(y, dtype=torch.float32)[:, None]
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    snaps = []
    for step in range(steps + 1):
        if snapshot_steps and step in snapshot_steps:
            snaps.append((step, predict(model, grid)))
        if step == steps:
            break
        opt.zero_grad()
        loss = ((model(xt) - yt) ** 2).mean()
        loss.backward()
        opt.step()
    return snaps


def predict(model: nn.Module, x: np.ndarray) -> np.ndarray:
    with torch.no_grad():
        return model(torch.tensor(x, dtype=torch.float32)[:, None])[:, 0].numpy()


def hidden_features(model: nn.Sequential, x: np.ndarray) -> np.ndarray:
    """Outputs of the last hidden layer (after its activation) for each x."""
    with torch.no_grad():
        return model[:-1](torch.tensor(x, dtype=torch.float32)[:, None]).numpy()
