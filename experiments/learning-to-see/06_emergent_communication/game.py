"""The referential game: a Sender sees one object and sends a short message; a Receiver must pick that object out of several candidates."""
from __future__ import annotations

import itertools

import numpy as np
import torch
from torch import nn

COLORS = ["red", "blue", "green", "yellow"]
SHAPES = ["circle", "triangle", "square", "star"]
SIZES = ["small", "medium", "large"]
OBJECTS = list(itertools.product(range(len(COLORS)), range(len(SHAPES)), range(len(SIZES))))  # 48 objects
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def one_hot(objs: np.ndarray) -> torch.Tensor:
    """(N, 3) attribute indices -> (N, 11) concatenated one-hot vectors."""
    out = np.zeros((len(objs), len(COLORS) + len(SHAPES) + len(SIZES)), dtype=np.float32)
    out[np.arange(len(objs)), objs[:, 0]] = 1
    out[np.arange(len(objs)), len(COLORS) + objs[:, 1]] = 1
    out[np.arange(len(objs)), len(COLORS) + len(SHAPES) + objs[:, 2]] = 1
    return torch.tensor(out)


def split(seed: int, held_out: int = 8):
    """Hold out some combinations entirely, while every colour, shape, and size still appears in training."""
    rng = np.random.default_rng(seed)
    while True:
        test = rng.choice(len(OBJECTS), held_out, replace=False)
        train = np.setdiff1d(np.arange(len(OBJECTS)), test)
        seen = np.array([OBJECTS[i] for i in train])
        if all(len(set(seen[:, a])) == n for a, n in enumerate((len(COLORS), len(SHAPES), len(SIZES)))):
            return train, test


class Sender(nn.Module):
    def __init__(self, vocab: int, length: int, hidden: int = 64):
        super().__init__()
        self.vocab, self.length = vocab, length
        self.net = nn.Sequential(nn.Linear(11, hidden), nn.ReLU(), nn.Linear(hidden, vocab * length))

    def forward(self, x: torch.Tensor, tau: float = 1.0, hard: bool = True) -> torch.Tensor:
        """Message as (B, length, vocab) one-hots. Gumbel-softmax with straight-through gradients while training."""
        logits = self.net(x).view(-1, self.length, self.vocab)
        if self.training:
            return nn.functional.gumbel_softmax(logits, tau=tau, hard=hard)
        return nn.functional.one_hot(logits.argmax(-1), self.vocab).float()


class Receiver(nn.Module):
    def __init__(self, vocab: int, length: int, hidden: int = 64):
        super().__init__()
        self.read = nn.Sequential(nn.Linear(vocab * length, hidden), nn.ReLU(), nn.Linear(hidden, hidden))
        self.see = nn.Sequential(nn.Linear(11, hidden), nn.ReLU(), nn.Linear(hidden, hidden))

    def forward(self, message: torch.Tensor, candidates: torch.Tensor) -> torch.Tensor:
        """Scores for each candidate: (B, K)."""
        m = self.read(message.flatten(1))
        c = self.see(candidates)
        return (c @ m.unsqueeze(-1)).squeeze(-1)


def sample_round(pool: np.ndarray, distractor_pool: np.ndarray, batch: int, k: int, rng: np.random.Generator):
    """Targets from `pool`, distractors from `distractor_pool`; the target sits at a random position."""
    objs = np.array(OBJECTS)
    targets = rng.choice(pool, batch)
    cands = np.zeros((batch, k), dtype=int)
    answer = rng.integers(0, k, batch)
    for b in range(batch):
        others = rng.choice(distractor_pool[distractor_pool != targets[b]], k - 1, replace=False)
        cands[b] = np.insert(others, answer[b], targets[b])
    return one_hot(objs[targets]), one_hot(objs[cands.reshape(-1)]).view(batch, k, -1), torch.tensor(answer)
