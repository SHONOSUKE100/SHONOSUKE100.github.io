"""Figures and animation for experiment 1. Run after run.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BLUE, GRID, LANGS, PALETTE, SLATE, SUB, TEAL, fig_to_image, read_json, save, save_animation, setup  # noqa: E402

from data import TRAIN_RANGE  # noqa: E402

T = {
    "ja": {
        "linear": "線形回帰", "poly3": "3次の多項式", "poly9": "9次の多項式", "mlp_linear": "活性化関数なしの NN",
        "mlp_relu": "ReLU の NN", "mlp_tanh": "Tanh の NN", "unseen": "観測していない範囲", "truth": "本当の関数",
        "data": "学習データ", "pred": "モデルの予測", "step": "{s} 回目の更新", "feature": "部品 {k}",
        "big": "大きな波 sin(2x)", "small": "小さな波 0.3·cos(5x)", "steps": "学習の更新回数（対数）", "share": "学習できた割合",
    },
    "en": {
        "linear": "Linear regression", "poly3": "Cubic polynomial", "poly9": "Degree-9 polynomial", "mlp_linear": "NN without activation",
        "mlp_relu": "NN with ReLU", "mlp_tanh": "NN with Tanh", "unseen": "Never observed", "truth": "True function",
        "data": "Training data", "pred": "Model prediction", "step": "update {s}", "feature": "part {k}",
        "big": "Big wave sin(2x)", "small": "Small wave 0.3·cos(5x)", "steps": "Training updates (log)", "share": "Fraction learned",
    },
}


def frame(ax, r, t, y, color=TEAL, show_legend=False):
    grid = np.array(r["grid"])
    ax.axvspan(TRAIN_RANGE[1], grid[-1], color="#EEF1F4", zorder=0)
    ax.scatter(r["train_points"]["x"], r["train_points"]["y"], s=7, color=SLATE, alpha=0.6, lw=0, label=t["data"], zorder=1)
    ax.plot(grid, r["true"], color=SUB, ls=(0, (4, 3)), lw=1.4, label=t["truth"], zorder=2)
    ax.plot(grid, y, color=color, lw=2.4, label=t["pred"], zorder=3)
    ax.set_ylim(-2.4, 2.4)
    ax.set_xlim(grid[0], grid[-1])
    ax.axhline(0, color=GRID, lw=0.8, zorder=0)
    ax.set_yticks([])
    ax.set_xticks([-3, 0, 2, 4])
    if show_legend:
        ax.legend(loc="lower left", fontsize=9, ncol=3)


def models_figure(r, t, lang):
    names = ["linear", "poly3", "poly9", "mlp_linear", "mlp_relu", "mlp_tanh"]
    fig, axes = plt.subplots(2, 3, figsize=(12, 5.6))
    for ax, name in zip(axes.flat, names):
        frame(ax, r, t, r["curves"][name], TEAL if name.startswith("mlp_") and name != "mlp_linear" else AMBER)
        test_in = np.mean([m["test_in"] for m in r["metrics"][name]])
        ax.set_title(t[name], loc="left")
        ax.text(0.98, 0.04, f"MSE {test_in:.3f}", transform=ax.transAxes, ha="right", fontsize=10, color=SUB)
    axes[0, 0].text(3.0, 2.05, t["unseen"], ha="center", fontsize=9, color=SUB)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "01-models.png", lang)


def training_animation(r, t, lang):
    snaps = r["snapshots"]
    # Early updates change the curve fastest, so sample them densely.
    by_step = {s["step"]: s["y"] for s in snaps}
    available = sorted(by_step)
    steps = sorted({min(available, key=lambda a: abs(a - g)) for g in np.geomspace(1, 6000, 80)} | {0})
    frames = []
    for s in steps:
        fig, ax = plt.subplots(figsize=(8, 3.6))
        frame(ax, r, t, by_step[s], show_legend=True)
        ax.set_title(t["step"].format(s=f"{s:,}"), loc="left")
        frames.append(fig_to_image(fig))
    save_animation(frames, "01-training.webp", lang, duration_ms=90, last_hold_ms=2500)


def features_figure(r, t, lang):
    grid = np.array(r["grid"])
    fig, axes = plt.subplots(2, 4, figsize=(12, 4.2))
    for k, (ax, f) in enumerate(zip(axes.flat, r["features"])):
        ax.axvspan(TRAIN_RANGE[1], grid[-1], color="#EEF1F4", zorder=0)
        ax.plot(grid, f, color=PALETTE[k % len(PALETTE)], lw=2.2)
        ax.set_title(t["feature"].format(k=k + 1), loc="left", fontsize=11)
        ax.set_xticks([-3, 0, 2, 4])
        ax.set_yticks([])
    fig.tight_layout()
    save(fig, "01-features.png", lang)


def spectral_figure(r, t, lang):
    """How much of each wave the prediction contains, inside the observed range, as training goes on."""
    grid = np.array(r["grid"])
    inside = grid <= TRAIN_RANGE[1]
    basis = np.stack([np.sin(2 * grid), np.cos(5 * grid), np.ones_like(grid)], 1)[inside]
    steps, big, small = [], [], []
    for s in r["snapshots"]:
        coef, *_ = np.linalg.lstsq(basis, np.array(s["y"])[inside], rcond=None)
        steps.append(max(s["step"], 1))
        big.append(coef[0] / 1.0)
        small.append(coef[1] / 0.3)
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(steps, big, color=TEAL, lw=2.4, label=t["big"])
    ax.plot(steps, small, color=AMBER, lw=2.4, label=t["small"])
    ax.axhline(1, color=GRID, lw=1)
    ax.set_xscale("log")
    ax.set_xlabel(t["steps"])
    ax.set_ylabel(t["share"])
    ax.set_ylim(-0.2, 1.2)
    ax.legend(loc="upper left")
    fig.tight_layout()
    save(fig, "01-spectral.png", lang)
    return {"steps": steps, "big": big, "small": small}


def main() -> None:
    r = read_json("01_nonlinear.json")
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        models_figure(r, t, lang)
        training_animation(r, t, lang)
        features_figure(r, t, lang)
        spec = spectral_figure(r, t, lang)
    for target in (0.5, 0.9):
        first = lambda xs: next(s for s, v in zip(spec["steps"], xs) if v >= target)  # noqa: E731
        print(f"reaches {target:.0%}: big wave at step {first(spec['big'])}, small wave at step {first(spec['small'])}")


if __name__ == "__main__":
    main()
