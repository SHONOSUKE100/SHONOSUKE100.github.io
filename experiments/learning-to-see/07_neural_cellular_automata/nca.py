"""Neural Cellular Automata (after Mordvintsev et al., "Growing Neural Cellular Automata", Distill 2020).

Every cell holds 16 numbers: RGBA plus 12 hidden channels. Each step, every cell looks at itself
and its 3x3 neighbourhood (through fixed Sobel filters), feeds that to the same small network,
and adds the output to its own state. Nothing else coordinates the cells.
"""
from __future__ import annotations

import torch
from torch import nn

CHANNELS = 16


class NCA(nn.Module):
    def __init__(self, channels: int = CHANNELS, hidden: int = 128, fire_rate: float = 0.5):
        super().__init__()
        self.channels, self.fire_rate = channels, fire_rate
        ident = torch.tensor([[0, 0, 0], [0, 1, 0], [0, 0, 0]], dtype=torch.float32)
        sobel_x = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], dtype=torch.float32) / 8
        kernels = torch.stack([ident, sobel_x, sobel_x.T])                  # (3, 3, 3)
        self.register_buffer("kernels", kernels.repeat(channels, 1, 1).unsqueeze(1))  # (3C, 1, 3, 3)
        self.update = nn.Sequential(nn.Conv2d(3 * channels, hidden, 1), nn.ReLU(), nn.Conv2d(hidden, channels, 1, bias=False))
        nn.init.zeros_(self.update[-1].weight)  # start as "do nothing"

    def perceive(self, x: torch.Tensor) -> torch.Tensor:
        return nn.functional.conv2d(nn.functional.pad(x, (1, 1, 1, 1), mode="circular"), self.kernels, groups=self.channels)

    @staticmethod
    def alive(x: torch.Tensor) -> torch.Tensor:
        """A cell is alive if it or a neighbour has alpha > 0.1."""
        return nn.functional.max_pool2d(x[:, 3:4], 3, 1, 1) > 0.1

    def forward(self, x: torch.Tensor, steps: int = 1) -> torch.Tensor:
        for _ in range(steps):
            pre = self.alive(x)
            dx = self.update(self.perceive(x))
            fire = (torch.rand_like(x[:, :1]) < self.fire_rate).float()  # cells update at random times
            x = x + dx * fire
            x = x * (pre & self.alive(x)).float()
        return x


def seed_state(n: int, h: int, w: int, device=None) -> torch.Tensor:
    """All zeros except one cell in the middle, whose alpha and hidden channels are 1."""
    x = torch.zeros(n, CHANNELS, h, w, device=device)
    x[:, 3:, h // 2, w // 2] = 1.0
    return x


def rgba(x: torch.Tensor) -> torch.Tensor:
    """The visible channels. Not clamped: clamping would zero the gradient at exactly 0 and 1, where every cell starts."""
    return x[:, :4]


def to_image(x: torch.Tensor) -> torch.Tensor:
    """RGB on a white background for display, (N, H, W, 3) in [0, 1]."""
    c = x[:, :4].clamp(0, 1)
    return (c[:, :3] + (1 - c[:, 3:4])).clamp(0, 1).permute(0, 2, 3, 1)
