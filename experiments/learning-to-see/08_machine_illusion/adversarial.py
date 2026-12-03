"""Experiment 8A: tiny pixel changes that flip a digit classifier (FGSM and PGD), on a model trained here.

Run: python adversarial.py   (downloads MNIST into data/; writes results/08_adversarial.json and results/08_examples.npz)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torchvision import datasets

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import RESULTS, seed_everything, write_json  # noqa: E402

from models import SmallCNN, accuracy, train  # noqa: E402

HERE = Path(__file__).resolve().parent
SEEDS = [0, 1, 2]
EPSILONS = [0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3]   # maximum change per pixel, on a 0-1 scale
PGD_STEPS = 20


def load():
    out = {}
    for split, flag in (("train", True), ("test", False)):
        ds = datasets.MNIST(HERE / "data", train=flag, download=True)
        out[split] = (ds.data.float().unsqueeze(1) / 255, ds.targets.clone())
    return out


def fgsm(model, x, y, eps):
    x = x.clone().requires_grad_(True)
    nn.functional.cross_entropy(model(x), y).backward()
    return (x + eps * x.grad.sign()).clamp(0, 1).detach()


def pgd(model, x, y, eps, steps=PGD_STEPS):
    """Repeated small FGSM steps, each time projected back into the allowed eps-box around the original."""
    alpha = eps / 8 * 2.5
    adv = x.clone()
    for _ in range(steps):
        adv.requires_grad_(True)
        loss = nn.functional.cross_entropy(model(adv), y)
        grad, = torch.autograd.grad(loss, adv)
        adv = (adv + alpha * grad.sign()).detach()
        adv = (x + (adv - x).clamp(-eps, eps)).clamp(0, 1)
    return adv


def random_sign(x, eps, gen):
    """Noise of the same per-pixel size, but in random directions."""
    noise = torch.randint(0, 2, x.shape, generator=gen).float() * 2 - 1
    return (x + eps * noise).clamp(0, 1)


def batched(fn, model, x, y, eps, batch=1000):
    return torch.cat([fn(model, x[i:i + batch], y[i:i + batch], eps) for i in range(0, len(x), batch)])


def main() -> None:
    torch.set_num_threads(4)
    data = load()
    xtr, ytr = data["train"]
    xte, yte = data["test"][0][:5000], data["test"][1][:5000]
    result = {"epsilons": EPSILONS, "seeds": SEEDS, "config": {"epochs": 3, "batch": 128, "lr": 1e-3, "pgd_steps": PGD_STEPS, "test_images": 5000},
              "runs": []}
    for seed in SEEDS:
        seed_everything(seed)
        model = train(SmallCNN(1, 10, 28), xtr, ytr, epochs=3, seed=seed)
        gen = torch.Generator().manual_seed(seed)
        run = {"clean": accuracy(model, xte, yte), "fgsm": [], "pgd": [], "random": []}
        for eps in EPSILONS:
            run["fgsm"].append(accuracy(model, batched(fgsm, model, xte, yte, eps), yte))
            run["pgd"].append(accuracy(model, batched(pgd, model, xte, yte, eps), yte))
            run["random"].append(accuracy(model, random_sign(xte, eps, gen), yte))
        result["runs"].append(run)
        print(f"seed {seed}: clean {run['clean']:.4f}\n  fgsm {np.round(run['fgsm'], 3)}\n  pgd {np.round(run['pgd'], 3)}\n  random {np.round(run['random'], 3)}", flush=True)
        if seed == 0:
            # Examples: the first eight correctly classified test digits, attacked with PGD at eps = 0.1.
            idx = [i for i in range(200) if model(xte[i:i + 1]).argmax(1).item() == yte[i].item()][:8]
            x, y = xte[idx], yte[idx]
            examples = {"eps": [], "orig_prob": [], "adv_label": [], "adv_prob": []}
            advs = {}
            for eps in (0.05, 0.1, 0.2):
                adv = pgd(model, x, y, eps)
                with torch.no_grad():
                    p0, p1 = model(x).softmax(1), model(adv).softmax(1)
                advs[str(eps)] = adv.squeeze(1).numpy()
                examples["eps"].append(eps)
                examples["orig_prob"].append(p0.max(1).values.tolist())
                examples["adv_label"].append(p1.argmax(1).tolist())
                examples["adv_prob"].append(p1.max(1).values.tolist())
            examples["labels"] = y.tolist()
            result["examples"] = examples
            np.savez_compressed(RESULTS / "08_examples.npz", orig=x.squeeze(1).numpy(), **{f"adv_{k}": v for k, v in advs.items()})
    write_json("08_adversarial.json", result)


if __name__ == "__main__":
    main()
