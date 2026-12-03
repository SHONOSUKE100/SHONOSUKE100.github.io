"""Figures and animation for experiment 3. Run after run.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BLUE, GOLD, GRID, INK, LANGS, ROSE, SLATE, SUB, TEAL, bare, fig_to_image, read_json, save, save_animation, setup  # noqa: E402

COLORS = {"west": TEAL, "east": BLUE, "village": AMBER, "bridge": ROSE, "road": GOLD}
T = {
    "ja": {"map": "本当の街（モデルには見せない）", "walks": "モデルが見る移動記録", "random": "学習前（ランダム）",
           "learned": "学習後（PCA で2次元に）", "epoch": "移動記録を {e} 周分学習", "query": "{q} に近い場所",
           "west": "西地区", "east": "東地区", "village": "村", "bridge": "橋", "road": "一本道", "river": "川"},
    "en": {"map": "The real town (never shown to the model)", "walks": "What the model sees: walks", "random": "Before training (random)",
           "learned": "After training (PCA to 2-D)", "epoch": "{e} passes over the walks", "query": "Places near {q}",
           "west": "West district", "east": "East district", "village": "Village", "bridge": "Bridge", "road": "Road", "river": "River"},
}


def draw_town(ax, r, xy, node_size=26, highlight=None):
    xy = np.asarray(xy)
    index = {n: i for i, n in enumerate(r["nodes"])}
    for a, b in r["edges"]:
        p, q = xy[index[a]], xy[index[b]]
        ax.plot([p[0], q[0]], [p[1], q[1]], color=GRID, lw=1.0, zorder=1)
    colors = [COLORS[d] for d in r["districts"]]
    alpha = 1.0 if highlight is None else 0.25
    ax.scatter(xy[:, 0], xy[:, 1], c=colors, s=node_size, zorder=2, lw=0, alpha=alpha)
    ax.set_aspect("equal")
    bare(ax)


def legend(fig, t):
    handles = [plt.Line2D([], [], marker="o", ls="", color=COLORS[k], label=t[k]) for k in COLORS]
    fig.legend(handles=handles, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.02))


def map_figure(r, t, lang):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4), gridspec_kw={"width_ratios": [1.1, 1]})
    ax = axes[0]
    ax.axvspan(7.6, 9.4, ymin=0, ymax=0.42, color="#DCEBF5", zorder=0)
    draw_town(ax, r, r["coords"])
    ax.text(8.5, 3.5, t["river"], ha="center", va="center", color=BLUE, fontsize=10)
    ax.set_title(t["map"], loc="left")
    ax = axes[1]
    bare(ax)
    ax.set_title(t["walks"], loc="left")
    for k, walk in enumerate(r["walk_examples"]):
        ax.text(0.0, 0.85 - k * 0.2, " → ".join(walk[:6]) + " → …", transform=ax.transAxes, fontsize=11.5,
                family="monospace", color=INK)
    legend(fig, t)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "03-map.png", lang)


def learned_figure(r, t, lang):
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
    for ax, (xy, title) in zip(axes, [(r["coords"], t["map"]), (r["random_xy"], t["random"]), (r["frames"][-1]["xy"], t["learned"])]):
        draw_town(ax, r, xy)
        ax.set_title(title, loc="left", fontsize=12)
    legend(fig, t)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "03-learned.png", lang)


def epochs_animation(r, t, lang):
    xy_all = np.concatenate([np.asarray(f["xy"]) for f in r["frames"]])
    lo, hi = np.percentile(xy_all, 1, axis=0) - 1.5, np.percentile(xy_all, 99, axis=0) + 1.5
    frames = []
    # Every chunk of the first pass, then every fifth epoch.
    seq = [r["frames"][0]] * 6 + [f for f in r["frames"] if f["epoch"] <= 1] + [f for f in r["frames"] if f["epoch"] > 1][4::5]
    for f in seq:
        fig, ax = plt.subplots(figsize=(6.4, 6.4))
        draw_town(ax, r, f["xy"])
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_title(t["epoch"].format(e=f"{f['epoch']:g}"), loc="left")
        frames.append(fig_to_image(fig))
    save_animation(frames, "03-epochs.webp", lang, duration_ms=180, last_hold_ms=2500)


def query_figure(r, t, lang):
    index = {n: i for i, n in enumerate(r["nodes"])}
    coords = np.asarray(r["coords"])
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0))
    for ax, (q, near) in zip(axes, r["queries"].items()):
        draw_town(ax, r, coords, highlight=True)
        pts = coords[[index[n] for n, _ in near]]
        ax.scatter(pts[:, 0], pts[:, 1], s=70, facecolor="none", edgecolor=INK, lw=1.8, zorder=3)
        ax.scatter(*coords[index[q]], s=150, marker="*", color=INK, zorder=4)
        ax.set_title(t["query"].format(q=q), loc="left", fontsize=12)
    fig.tight_layout()
    save(fig, "03-query.png", lang)


def main() -> None:
    r = read_json("03_graph_embedding.json")
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        map_figure(r, t, lang)
        learned_figure(r, t, lang)
        epochs_animation(r, t, lang)
        query_figure(r, t, lang)
    print("queries:", {q: [n for n, _ in v] for q, v in r["queries"].items()})
    print("spearman by frame:", [(f["epoch"], round(f["distance_spearman"], 3)) for f in r["frames"][1:]][:6], r["frames"][-1]["distance_spearman"])


if __name__ == "__main__":
    main()
