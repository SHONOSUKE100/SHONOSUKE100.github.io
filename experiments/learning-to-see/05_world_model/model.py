"""A small video predictor: CNN encoder -> GRU -> deconvolution decoder."""
from __future__ import annotations

import torch
from torch import nn

OBSERVED = 8  # frames shown to the model before it has to continue on its own


class Predictor(nn.Module):
    def __init__(self, hidden: int = 256):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Conv2d(3, 32, 4, 2, 1), nn.ReLU(),
            nn.Conv2d(32, 64, 4, 2, 1), nn.ReLU(),
            nn.Conv2d(64, 64, 4, 2, 1), nn.ReLU(),
            nn.Flatten(), nn.Linear(64 * 4 * 4, 128), nn.ReLU(),
        )
        self.gru = nn.GRUCell(128, hidden)
        self.decoder_in = nn.Linear(hidden, 64 * 4 * 4)
        self.decoder = nn.Sequential(
            nn.ReLU(), nn.Unflatten(1, (64, 4, 4)),
            nn.ConvTranspose2d(64, 64, 4, 2, 1), nn.ReLU(),
            nn.ConvTranspose2d(64, 32, 4, 2, 1), nn.ReLU(),
            nn.ConvTranspose2d(32, 3, 4, 2, 1),
        )
        self.hidden = hidden

    def forward(self, frames: torch.Tensor, observed: int = OBSERVED):
        """frames: (B, T, 3, H, W). Returns logits for frames 1..T-1 and the hidden state after each input.

        For the first `observed` steps the input is the real frame; after that the model's own
        prediction is fed back in, so it has to carry the ball's state forward by itself.
        """
        b, t = frames.shape[:2]
        h = frames.new_zeros(b, self.hidden)
        logits, states = [], []
        x = frames[:, 0]
        for step in range(t - 1):
            h = self.gru(self.encoder(x), h)
            states.append(h)
            out = self.decoder(self.decoder_in(h))
            logits.append(out)
            x = frames[:, step + 1] if step + 1 < observed else torch.sigmoid(out)
        return torch.stack(logits, 1), torch.stack(states, 1)
