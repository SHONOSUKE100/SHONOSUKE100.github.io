"""Figures and animation for experiment 7. Run after evaluate.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BG, INK, LANGS, RESULTS, ROSE, SLATE, SUB, TEAL, bare, read_json, save, save_animation, setup  # noqa: E402

T = {
    "ja": {"target": "目標の絵", "step": "{s} 回目", "steps": "更新回数", "mse": "目標との誤差", "empty": "何も描かない場合の誤差",
           "run": "実行 {k}", "damage": "一部を消した直後", "regen": "{s} 回あとの再生"},
    "en": {"target": "Target", "step": "step {s}", "steps": "Updates", "mse": "Error from the target", "empty": "Error of an empty canvas",
           "run": "run {k}", "damage": "Right after erasing", "regen": "{s} updates later"},
}


def upscale(frame: np.ndarray, scale: int = 6) -> Image.Image:
    return Image.fromarray(frame).resize((frame.shape[1] * scale, frame.shape[0] * scale), Image.NEAREST)


def growth_strip(fr, t, lang):
    steps = [0, 10, 20, 30, 45, 60, 90, 200]
    fig, axes = plt.subplots(1, len(steps) + 1, figsize=(16, 2.4))
    for ax, s in zip(axes, steps):
        ax.imshow(fr["growth"][s])
        ax.set_title(t["step"].format(s=s), fontsize=10)
        bare(ax)
    axes[-1].imshow(fr["target"])
    axes[-1].set_title(t["target"], fontsize=10, color=SUB)
    bare(axes[-1])
    fig.tight_layout()
    save(fig, "07-growth.png", lang)


def animation(fr, t, lang):
    """Growth from one cell, then the regeneration run (grown for 300 steps, a disc erased, then regrowing)."""
    frames = [upscale(f) for f in fr["growth"][:121]] + [upscale(fr["growth"][120])] * 10
    frames += [upscale(f) for f in fr["regen"][:151]]
    save_animation(frames, "07-grow-regen.webp", lang, duration_ms=50, last_hold_ms=2000)


def runs_figure(fr, t, lang):
    fig, axes = plt.subplots(2, 4, figsize=(9, 4.8))
    for k in range(4):
        axes[0, k].imshow(fr["snap_200"][k])
        axes[0, k].set_title(t["run"].format(k=k + 1) + " · " + t["step"].format(s=200), fontsize=9)
        axes[1, k].imshow(fr["snap_2000"][k])
        axes[1, k].set_title(t["run"].format(k=k + 1) + " · " + t["step"].format(s="2,000"), fontsize=9)
        bare(axes[0, k])
        bare(axes[1, k])
    fig.tight_layout()
    save(fig, "07-runs.png", lang)


def regen_strip(fr, t, lang):
    steps = [0, 5, 10, 20, 40, 80, 150]
    fig, axes = plt.subplots(1, len(steps), figsize=(13, 2.4))
    for ax, s in zip(axes, steps):
        ax.imshow(fr["regen"][s])
        ax.set_title(t["damage"] if s == 0 else t["regen"].format(s=s), fontsize=9)
        bare(ax)
    fig.tight_layout()
    save(fig, "07-regen.png", lang)


def curve_figure(e, t, lang):
    y = np.asarray(e["growth_curve_median"])
    x = np.arange(len(y)) * 5
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot(x, y, color=TEAL, lw=2.2)
    ax.axhline(e["empty_mse"], color=SLATE, ls=(0, (4, 3)), lw=1.2, label=t["empty"])
    ax.set_yscale("log")
    ax.set_xlabel(t["steps"])
    ax.set_ylabel(t["mse"])
    ax.legend(loc="upper right", fontsize=9)
    fig.tight_layout()
    save(fig, "07-curve.png", lang)


def main() -> None:
    fr = np.load(RESULTS / "07_frames.npz")
    e = read_json("07_eval.json")
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        growth_strip(fr, t, lang)
        if lang == "ja":
            animation(fr, t, lang)  # no text in it, so both articles share the one file
        runs_figure(fr, t, lang)
        regen_strip(fr, t, lang)
        curve_figure(e, t, lang)


if __name__ == "__main__":
    main()
