"""Train the video predictor on next-frame prediction only. No positions, velocities, or gravity are given.

Run: python train.py [seed]   (writes checkpoints/predictor-<seed>.pt and results/05_train-<seed>.json)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import device, seed_everything, write_json  # noqa: E402

from model import OBSERVED, Predictor  # noqa: E402
from physics import dataset  # noqa: E402

HERE = Path(__file__).resolve().parent
CONFIG = {"n_train": 12000, "batch": 64, "epochs": 30, "lr": 1e-3, "hidden": 256, "data_seed": 100,
          "ball_weight": 30.0, "teacher_forcing_epochs": 8, "closed_loop_from_epoch": 20}


def ball_mask(frames: torch.Tensor) -> torch.Tensor:
    """1 where a pixel belongs to the ball (the only saturated colour), else 0."""
    return ((frames.amax(2, keepdim=True) - frames.amin(2, keepdim=True)) > 0.1).float()


def observed_frames(epoch: int, total: int) -> int:
    """Curriculum: first every frame is real; then fewer and fewer, down to OBSERVED, so the model learns to continue on its own."""
    a, b = CONFIG["teacher_forcing_epochs"], CONFIG["closed_loop_from_epoch"]
    if epoch < a:
        return total
    if epoch >= b:
        return OBSERVED
    return int(round(total - (total - OBSERVED) * (epoch - a) / (b - a)))


def main() -> None:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    seed_everything(seed)
    dev = device()
    data = dataset(CONFIG["n_train"], CONFIG["data_seed"])
    frames = torch.tensor(data["frames"])
    model = Predictor(CONFIG["hidden"]).to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=CONFIG["lr"])
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, CONFIG["epochs"])
    history = []
    start = time.time()
    for epoch in range(CONFIG["epochs"]):
        perm = torch.randperm(len(frames))
        total = 0.0
        for i in range(0, len(frames), CONFIG["batch"]):
            batch = frames[perm[i:i + CONFIG["batch"]]].to(dev)
            logits, _ = model(batch, observed_frames(epoch, batch.shape[1]))
            target = batch[:, 1:]
            # The ball covers ~3% of the pixels; without extra weight the model can just draw the background.
            weight = 1 + CONFIG["ball_weight"] * ball_mask(target)
            loss = (nn.functional.binary_cross_entropy_with_logits(logits, target, reduction="none") * weight).mean()
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            total += loss.item() * len(batch)
        sched.step()
        history.append(total / len(frames))
        print(f"epoch {epoch + 1}: loss {history[-1]:.5f}  ({time.time() - start:.0f}s)", flush=True)
    (HERE / "checkpoints").mkdir(exist_ok=True)
    torch.save(model.state_dict(), HERE / "checkpoints" / f"predictor-{seed}.pt")
    write_json(f"05_train-{seed}.json", {"config": CONFIG, "seed": seed, "loss": history, "seconds": time.time() - start})


if __name__ == "__main__":
    main()
