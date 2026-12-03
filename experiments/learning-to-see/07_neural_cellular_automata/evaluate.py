"""Grow the flower, keep it running, damage it, and watch it regrow. Also exports weights for the browser demo.

Run: python evaluate.py   (writes results/07_eval.json, results/07_frames.npz, public/demos/learning-to-see/nca-weights.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import RESULTS, ROOT, write_json  # noqa: E402

from nca import NCA, rgba, seed_state, to_image  # noqa: E402
from target import padded  # noqa: E402

HERE = Path(__file__).resolve().parent
DEMO = ROOT.parents[1] / "public/demos/learning-to-see"
RUNS = 8           # independent runs (the updates are random, so every run differs)
LONG = 2000        # steps to check the shape persists
DAMAGE_AT = 300


def mse(x, target) -> np.ndarray:
    return ((rgba(x).clamp(0, 1) - target) ** 2).mean((1, 2, 3)).numpy()


def erase(x: torch.Tensor, kind: str) -> torch.Tensor:
    h, w = x.shape[-2:]
    yy, xx = torch.meshgrid(torch.arange(h), torch.arange(w), indexing="ij")
    if kind == "disc":
        keep = (yy - h * 0.42) ** 2 + (xx - w * 0.55) ** 2 > (h * 0.18) ** 2
    elif kind == "bottom":
        keep = yy < h * 0.55
    else:  # right half
        keep = xx < w * 0.5
    return x * keep.float()


def main() -> None:
    torch.manual_seed(0)
    model = NCA()
    model.load_state_dict(torch.load(HERE / "checkpoints" / "nca.pt", map_location="cpu"))
    model.eval()
    target = torch.tensor(padded()).permute(2, 0, 1).unsqueeze(0)
    h, w = target.shape[-2:]
    result = {"steps": LONG, "runs": RUNS}
    with torch.no_grad():
        # Growth and persistence: several runs from a single cell.
        x = seed_state(RUNS, h, w)
        curve, frames = [mse(x, target)], [to_image(x[:1])[0].numpy()]
        snapshots = {}
        for step in range(1, LONG + 1):
            x = model(x)
            curve.append(mse(x, target))
            if step <= 200:
                frames.append(to_image(x[:1])[0].numpy())
            if step in (50, 100, 200, 500, 1000, 2000):
                snapshots[step] = to_image(x)[:4].numpy()
        curve = np.array(curve)
        result["growth_mse"] = {str(s): curve[s].round(5).tolist() for s in (0, 25, 50, 100, 200, 500, 1000, 2000)}
        result["growth_curve_median"] = np.median(curve, 1)[::5].round(5).tolist()
        result["empty_mse"] = float(((target) ** 2).mean())

        # Regeneration: grow, then erase part of the flower and keep running.
        regen = {}
        regen_frames = None
        for kind in ("disc", "bottom", "right"):
            x = model(seed_state(RUNS, h, w), DAMAGE_AT)
            before = mse(x, target)
            x = erase(x, kind)
            after = mse(x, target)
            c, fr = [after], [to_image(x[:1])[0].numpy()]
            for step in range(1, 301):
                x = model(x)
                c.append(mse(x, target))
                if kind == "disc":
                    fr.append(to_image(x[:1])[0].numpy())
            c = np.array(c)
            regen[kind] = {"before": before.round(5).tolist(), "just_after": after.round(5).tolist(),
                           "after_50": c[50].round(5).tolist(), "after_300": c[300].round(5).tolist()}
            if kind == "disc":
                regen_frames = fr
        result["regeneration"] = regen

    np.savez_compressed(RESULTS / "07_frames.npz", growth=(np.array(frames) * 255).astype(np.uint8),
                        regen=(np.array(regen_frames) * 255).astype(np.uint8),
                        **{f"snap_{s}": (v * 255).astype(np.uint8) for s, v in snapshots.items()},
                        target=(to_image(target)[0].numpy() * 255).astype(np.uint8))
    write_json("07_eval.json", result)

    # Weights for the browser demo.
    DEMO.mkdir(parents=True, exist_ok=True)
    sd = model.state_dict()
    weights = {"channels": model.channels, "hidden": sd["update.0.weight"].shape[0], "fire_rate": model.fire_rate,
               "w1": sd["update.0.weight"][:, :, 0, 0].numpy().round(5).tolist(), "b1": sd["update.0.bias"].numpy().round(5).tolist(),
               "w2": sd["update.2.weight"][:, :, 0, 0].numpy().round(5).tolist(), "height": h, "width": w}
    (DEMO / "nca-weights.json").write_text(json.dumps(weights, separators=(",", ":")), encoding="utf-8")
    print({k: v for k, v in result.items() if k != "growth_curve_median"})


if __name__ == "__main__":
    main()
