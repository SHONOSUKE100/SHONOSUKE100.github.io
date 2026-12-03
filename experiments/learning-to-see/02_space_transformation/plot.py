"""Figures and animation for experiment 2. Run after run.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BLUE, INK, LANGS, RESULTS, ROSE, SUB, TEAL, bare, fig_to_image, read_json, save, save_animation, setup  # noqa: E402

T = {
    "ja": {"input": "元の空間", "learned": "学習した空間（2次元）", "step": "{s} 回目の更新", "before": "学習前",
           "after": "学習後", "layer": "{k} 層目", "bottleneck": "最後の層（2次元）", "wide": "幅の広い NN（PCA）",
           "probe": "直線で分けた正解率 {a:.0%}", "spiral": "二重らせん", "circles": "同心円", "moons": "三日月",
           "xor": "XOR"},
    "en": {"input": "Original space", "learned": "Learned space (2-D)", "step": "update {s}", "before": "Before training",
           "after": "After training", "layer": "Layer {k}", "bottleneck": "Last layer (2-D)", "wide": "Wide NN (PCA)",
           "probe": "Straight-line accuracy {a:.0%}", "spiral": "Double spiral", "circles": "Circles", "moons": "Moons",
           "xor": "XOR"},
}
CLASS = np.array([TEAL, AMBER])


def draw_grid(ax, grid, alpha=0.55):
    grid = np.asarray(grid)
    half = len(grid) // 2
    for k, line in enumerate(grid):
        ax.plot(line[:, 0], line[:, 1], color=BLUE if k < half else ROSE, lw=0.7, alpha=alpha, zorder=1)


def draw_points(ax, pts, labels, size=9):
    pts = np.asarray(pts)
    ax.scatter(pts[:, 0], pts[:, 1], c=CLASS[np.asarray(labels)], s=size, lw=0, alpha=0.85, zorder=2)


def draw_boundary(ax, b, lim=1.15):
    w0, w1, c = b
    xs = np.linspace(-lim, lim, 2)
    if abs(w1) > 1e-6:
        ax.plot(xs, -(w0 * xs + c) / w1, color=INK, lw=1.6, ls=(0, (5, 3)), zorder=3)
    else:
        ax.axvline(-c / w0, color=INK, lw=1.6, ls=(0, (5, 3)), zorder=3)


def square(ax, lim=1.15):
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    bare(ax)


def learned_panel(ax, ex, snap):
    """The bottleneck at one moment. The axes zoom to the points, since early in training they sit in a tiny region."""
    pts = np.asarray(snap["points"])
    lo, hi = pts.min(0), pts.max(0)
    center, half = (lo + hi) / 2, max((hi - lo).max() / 2 * 1.15, 0.02)
    draw_grid(ax, snap["grid"])
    draw_points(ax, pts, ex["labels"])
    draw_boundary(ax, snap["boundary"], lim=4)
    ax.set_xlim(center[0] - half, center[0] + half)
    ax.set_ylim(center[1] - half, center[1] + half)
    ax.set_aspect("equal")
    bare(ax)


def input_panel(ax, ex):
    draw_grid(ax, ex["grid_input"])
    draw_points(ax, ex["input"], ex["labels"])
    square(ax)


def transform_animation(ex, t, lang):
    snaps = ex["snapshots"]
    # Most of the change happens in the first few hundred updates; show those densely.
    picks = [s for s in snaps if s["step"] <= 300][::2] + [s for s in snaps if s["step"] > 300][::4]
    frames = []
    for snap in [snaps[0]] * 8 + picks:
        fig, axes = plt.subplots(1, 2, figsize=(9, 4.6))
        input_panel(axes[0], ex)
        axes[0].set_title(t["input"], loc="left")
        learned_panel(axes[1], ex, snap)
        axes[1].set_title(t["learned"], loc="left")
        fig.suptitle(t["step"].format(s=f"{snap['step']:,}"), x=0.02, ha="left", fontsize=11, color=SUB)
        fig.tight_layout()
        frames.append(fig_to_image(fig))
    save_animation(frames, "02-transform.webp", lang, duration_ms=110, last_hold_ms=3000)


def before_after(ex, t, lang):
    by_step = {s["step"]: s for s in ex["snapshots"]}
    fig, axes = plt.subplots(1, 5, figsize=(18, 4.2))
    input_panel(axes[0], ex)
    axes[0].set_title(t["input"], loc="left")
    for ax, step in zip(axes[1:], [0, 40, 120, 3000]):
        learned_panel(ax, ex, by_step[step])
        ax.set_title(t["step"].format(s=f"{step:,}"), loc="left")
    fig.tight_layout()
    save(fig, "02-before-after.png", lang)


def layers_figure(ex, metrics, t, lang):
    probes = np.mean([m["layer_linear"] for m in metrics], 0)
    input_probe = np.mean([m["input_linear"] for m in metrics])
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.9))
    panels = [(ex["input"], t["input"], input_probe)] + [
        (layer, t["layer"].format(k=k + 1) + " (PCA)", p) for k, (layer, p) in enumerate(zip(ex["layers"][:-1], probes[:-1]))
    ] + [(ex["layers"][-1], t["bottleneck"], probes[-1])]
    for ax, (pts, title, acc) in zip(axes, panels):
        pts = np.asarray(pts)
        draw_points(ax, pts, ex["labels"], size=6)
        ax.set_title(title, loc="left", fontsize=11)
        ax.set_aspect("equal", adjustable="datalim")
        bare(ax)
        ax.text(0.5, -0.08, t["probe"].format(a=acc), transform=ax.transAxes, ha="center", va="top", fontsize=10, color=SUB)
    fig.tight_layout()
    save(fig, "02-layers.png", lang)


def datasets_figure(r, t, lang):
    names = ["circles", "moons", "xor", "spiral"]
    fig, axes = plt.subplots(2, 4, figsize=(14, 7.2))
    for k, name in enumerate(names):
        ex = r["examples"][name]
        input_panel(axes[0, k], ex)
        axes[0, k].set_title(t[name], loc="left")
        learned_panel(axes[1, k], ex, ex["snapshots"][-1])
    axes[0, 0].text(-0.08, 0.5, t["input"], transform=axes[0, 0].transAxes, rotation=90, ha="right", va="center", color=SUB)
    axes[1, 0].text(-0.08, 0.5, t["learned"], transform=axes[1, 0].transAxes, rotation=90, ha="right", va="center", color=SUB)
    fig.tight_layout()
    save(fig, "02-datasets.png", lang)


def load_examples() -> dict:
    """Rebuild the per-dataset example dicts from results/02_examples.npz."""
    npz = np.load(RESULTS / "02_examples.npz")
    out = {}
    for name in sorted({k.split("/")[0] for k in npz.files}):
        g = lambda k: npz[f"{name}/{k}"].astype(np.float32)  # noqa: E731
        snaps = [{"step": int(s), "points": p, "grid": gr, "boundary": b}
                 for s, p, gr, b in zip(npz[f"{name}/steps"], g("points"), g("grid"), g("boundary"))]
        layers = [g(f"layer{k}") for k in range(sum(f.startswith(f"{name}/layer") for f in npz.files))]
        out[name] = {"snapshots": snaps, "input": g("input"), "labels": npz[f"{name}/labels"], "grid_input": g("grid_input"), "layers": layers}
    return out


def main() -> None:
    r = read_json("02_space_transformation.json")
    r["examples"] = load_examples()
    ex = r["examples"]["spiral"]
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        transform_animation(ex, t, lang)
        before_after(ex, t, lang)
        layers_figure(ex, r["metrics"]["spiral"], t, lang)
        datasets_figure(r, t, lang)


if __name__ == "__main__":
    main()
