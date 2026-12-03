"""MLPs whose layers we can look inside."""
from __future__ import annotations

import torch
from torch import nn


class BottleneckMLP(nn.Module):
    """2 -> hidden layers -> a 2-D bottleneck -> a single linear classifier.

    Because the classifier is linear, the bottleneck has to place the two classes on either
    side of a straight line. Plotting the bottleneck shows the space the network has learned.
    """

    def __init__(self, width: int = 16, depth: int = 3):
        super().__init__()
        layers, d = [], 2
        for _ in range(depth):
            layers.append(nn.Sequential(nn.Linear(d, width), nn.Tanh()))
            d = width
        layers.append(nn.Sequential(nn.Linear(d, 2), nn.Tanh()))
        self.layers = nn.ModuleList(layers)
        self.classifier = nn.Linear(2, 2)

    def representations(self, x: torch.Tensor) -> list[torch.Tensor]:
        """Output of every layer; the last one is the 2-D bottleneck."""
        out = []
        for layer in self.layers:
            x = layer(x)
            out.append(x)
        return out

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.representations(x)[-1])


class WideMLP(nn.Module):
    """A conventional MLP with no bottleneck; its last hidden layer is 128-D."""

    def __init__(self, width: int = 128):
        super().__init__()
        self.body = nn.Sequential(nn.Linear(2, width), nn.ReLU(), nn.Linear(width, width), nn.ReLU())
        self.classifier = nn.Linear(width, 2)

    def representations(self, x: torch.Tensor) -> list[torch.Tensor]:
        return [self.body(x)]

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.body(x))


def train(model: nn.Module, x, y, steps: int = 3000, lr: float = 1e-2, callback=None, every: set[int] | None = None):
    xt, yt = torch.tensor(x, dtype=torch.float32), torch.tensor(y)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    for step in range(steps + 1):
        if callback and every and step in every:
            callback(step)
        if step == steps:
            break
        opt.zero_grad()
        nn.functional.cross_entropy(model(xt), yt).backward()
        opt.step()


def accuracy(model: nn.Module, x, y) -> float:
    with torch.no_grad():
        return float((model(torch.tensor(x, dtype=torch.float32)).argmax(1).numpy() == y).mean())
