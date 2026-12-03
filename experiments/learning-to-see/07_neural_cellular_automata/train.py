"""Train the update rule so that a single cell grows into the flower and keeps it, and repairs damage.

Uses a sample pool (Distill's "persistent" setup) and erases a random disc from some pool samples
("regenerating" setup). Run: python train.py   (writes checkpoints/nca.pt and results/07_train.json)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import device, seed_everything, write_json  # noqa: E402

from nca import NCA, rgba, seed_state  # noqa: E402
from target import padded  # noqa: E402

HERE = Path(__file__).resolve().parent
CONFIG = {"iterations": 6000, "pool": 1024, "batch": 8, "steps": [64, 96], "lr": 2e-3, "damaged_per_batch": 3, "seed": 0}


def damage(x: torch.Tensor, rng: np.random.Generator) -> torch.Tensor:
    """Erase a random disc from each state."""
    n, _, h, w = x.shape
    yy, xx = torch.meshgrid(torch.arange(h, device=x.device), torch.arange(w, device=x.device), indexing="ij")
    for i in range(n):
        cy, cx, r = rng.uniform(0.3, 0.7) * h, rng.uniform(0.3, 0.7) * w, rng.uniform(0.1, 0.25) * h
        x[i] *= ((yy - cy) ** 2 + (xx - cx) ** 2 > r ** 2).float()
    return x


def main() -> None:
    seed_everything(CONFIG["seed"])
    rng = np.random.default_rng(CONFIG["seed"])
    dev = device()
    target = torch.tensor(padded()).permute(2, 0, 1).unsqueeze(0).to(dev)
    h, w = target.shape[-2:]
    model = NCA().to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=CONFIG["lr"])
    sched = torch.optim.lr_scheduler.MultiStepLR(opt, [3000], 0.1)
    pool = seed_state(CONFIG["pool"], h, w, dev)
    losses, start = [], time.time()
    for it in range(CONFIG["iterations"]):
        idx = rng.choice(CONFIG["pool"], CONFIG["batch"], replace=False)
        x = pool[idx].clone()
        with torch.no_grad():
            order = torch.argsort(((rgba(x) - target) ** 2).mean((1, 2, 3)), descending=True)
        x = x[order]
        idx = idx[order.cpu().numpy()]
        x[0] = seed_state(1, h, w, dev)[0]                   # the worst sample restarts from a single cell
        x[-CONFIG["damaged_per_batch"]:] = damage(x[-CONFIG["damaged_per_batch"]:], rng)  # the best ones get damaged
        x = model(x, int(rng.integers(*CONFIG["steps"])))
        loss = ((rgba(x) - target) ** 2).mean()
        opt.zero_grad()
        loss.backward()
        for p in model.parameters():  # normalise gradients per parameter, as in the Distill article
            p.grad = p.grad / (p.grad.norm() + 1e-8)
        opt.step()
        sched.step()
        pool[idx] = x.detach()
        losses.append(loss.item())
        if it % 200 == 0:
            print(f"iter {it}: loss {np.mean(losses[-200:]):.5f} ({time.time() - start:.0f}s)", flush=True)
    (HERE / "checkpoints").mkdir(exist_ok=True)
    torch.save(model.state_dict(), HERE / "checkpoints" / "nca.pt")
    write_json("07_train.json", {"config": CONFIG, "loss": losses[::10], "seconds": time.time() - start})


if __name__ == "__main__":
    main()
