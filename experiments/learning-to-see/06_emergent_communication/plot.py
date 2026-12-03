"""Figures and animation for experiment 6. Run after run.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BLUE, GRID, INK, LANGS, SLATE, SUB, TEAL, bare, fig_to_image, read_json, save, save_animation, setup  # noqa: E402

from game import LETTERS, OBJECTS  # noqa: E402

FILL = {0: "#DC2626", 1: "#2563EB", 2: "#16A34A", 3: "#EAB308"}
MARKER = {0: "o", 1: "^", 2: "s", 3: "*"}
SCALE = {0: 150, 1: 330, 2: 600}
T = {
    "ja": {"size": ["小", "中", "大"], "color": "色", "shape": "形", "sizeattr": "大きさ", "pos": "{p} 文字目",
           "seed": "シード {s}", "step": "{s} 回目の更新", "held": "学習で一度も出ていない組み合わせ",
           "train": "学習した組み合わせ", "heldacc": "見たことのない組み合わせ", "topsim": "組み合わせ性（topsim）",
           "acc": "正解率", "chance": "当てずっぽう（20%）",
           "settings": {"v8_l3": "8種類 × 3文字", "v4_l2": "4種類 × 2文字", "v8_l1": "8種類 × 1文字", "v48_l1": "48種類 × 1文字"},
           "sizepanel": "大きさ：{s}"},
    "en": {"size": ["small", "medium", "large"], "color": "colour", "shape": "shape", "sizeattr": "size", "pos": "symbol {p}",
           "seed": "seed {s}", "step": "update {s}", "held": "Combination never seen in training",
           "train": "Seen combinations", "heldacc": "Unseen combinations", "topsim": "Compositionality (topsim)",
           "acc": "Accuracy", "chance": "Chance (20%)",
           "settings": {"v8_l3": "8 symbols × 3", "v4_l2": "4 symbols × 2", "v8_l1": "8 symbols × 1", "v48_l1": "48 symbols × 1"},
           "sizepanel": "size: {s}"},
}


def message_table(fig, axes, messages, held, t):
    """Three 4x4 panels (one per size): colour by row, shape by column, each object drawn with its message."""
    for size, ax in enumerate(axes):
        for k, (c, s, z) in enumerate(OBJECTS):
            if z != size:
                continue
            x, y = s, 3 - c
            ax.scatter(x, y + 0.12, s=SCALE[z], marker=MARKER[s], color=FILL[c], edgecolor=INK if k in held else "none",
                       lw=1.6, zorder=2)
            ax.text(x, y - 0.32, "".join(LETTERS[i] for i in messages[k]), ha="center", va="center", fontsize=12,
                    family="monospace", color=INK, weight="bold" if k in held else "normal")
        ax.set_xlim(-0.6, 3.6)
        ax.set_ylim(-0.75, 3.6)
        bare(ax)
        ax.set_title(t["sizepanel"].format(s=t["size"][size]), loc="left", fontsize=12)


def messages_figure(run, t, lang, name):
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.0))
    message_table(fig, axes, run["messages"], set(run["held_out"]), t)
    fig.text(0.01, 0.01, "○ " + t["held"], fontsize=10, color=SUB)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, name, lang)


def evolution_animation(run, t, lang):
    frames = []
    for snap in run["snapshots"]:
        fig, axes = plt.subplots(1, 3, figsize=(12, 4.6))
        message_table(fig, axes, snap["messages"], set(), t)
        fig.suptitle(t["step"].format(s=f"{snap['step']:,}"), x=0.01, ha="left", fontsize=12, color=SUB)
        fig.tight_layout()
        frames.append(fig_to_image(fig))
    save_animation(frames, "06-evolution.webp", lang, duration_ms=1200, last_hold_ms=3000)


def mi_figure(runs, t, lang):
    fig, axes = plt.subplots(1, len(runs), figsize=(3.0 * len(runs), 3.4))
    for k, (ax, run) in enumerate(zip(axes, runs)):
        mi = np.asarray(run["mi"])
        ax.imshow(mi, cmap="Greens", vmin=0, vmax=1)
        for (p, a), v in np.ndenumerate(mi):
            ax.text(a, p, f"{v:.2f}", ha="center", va="center", fontsize=9, color="white" if v > 0.6 else INK)
        ax.set_xticks(range(3), [t["color"], t["shape"], t["sizeattr"]], fontsize=9)
        ax.set_yticks(range(mi.shape[0]), [t["pos"].format(p=p + 1) for p in range(mi.shape[0])], fontsize=9)
        ax.set_title(t["seed"].format(s=k), loc="left", fontsize=11)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.tight_layout()
    save(fig, "06-mi.png", lang)


def settings_figure(r, t, lang):
    names = list(r["settings"])
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    x = np.arange(len(names))
    for k, (key, color, label) in enumerate([("train_acc", TEAL, t["train"]), ("held_out_acc", AMBER, t["heldacc"])]):
        vals = np.array([[run[key] for run in r["runs"][n]] for n in names])
        axes[0].bar(x + (k - 0.5) * 0.38, vals.mean(1), 0.36, color=color, label=label)
        for i in range(len(names)):
            axes[0].scatter(np.full(vals.shape[1], x[i] + (k - 0.5) * 0.38), vals[i], s=10, color=INK, zorder=3)
    axes[0].axhline(0.2, color=SLATE, ls=(0, (4, 3)), lw=1.2, label=t["chance"])
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel(t["acc"])
    axes[0].legend(fontsize=9, loc="lower left", ncol=3, bbox_to_anchor=(0, 1.0))
    vals = np.array([[run["topsim"] for run in r["runs"][n]] for n in names])
    axes[1].bar(x, vals.mean(1), 0.5, color=BLUE)
    for i in range(len(names)):
        axes[1].scatter(np.full(vals.shape[1], x[i]), vals[i], s=10, color=INK, zorder=3)
    axes[1].set_ylim(0, 1)
    axes[1].set_title(t["topsim"], loc="left", fontsize=11)
    for ax in axes:
        ax.set_xticks(x, [t["settings"][n] for n in names], fontsize=9.5)
    fig.tight_layout()
    save(fig, "06-settings.png", lang)


def main() -> None:
    r = read_json("06_emergent_communication.json")
    runs = r["runs"]["v8_l3"]
    # The seed whose symbol positions line up most clearly with single attributes (stated in the article).
    clearest = int(np.argmax([np.asarray(run["mi"]).max(1).mean() for run in runs]))
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        messages_figure(runs[clearest], t, lang, "06-messages-clearest.png")
        evolution_animation(runs[0], t, lang)
        mi_figure(runs, t, lang)
        settings_figure(r, t, lang)
    print("clearest seed:", clearest)


if __name__ == "__main__":
    main()
