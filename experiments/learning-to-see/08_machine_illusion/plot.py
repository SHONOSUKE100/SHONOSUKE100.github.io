"""Figures for experiment 8. Run after adversarial.py and shortcut.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BLUE, INK, LANGS, RESULTS, ROSE, SLATE, SUB, TEAL, bare, read_json, save, setup  # noqa: E402

T = {
    "ja": {"orig": "元の画像", "delta": "加えた変化（強調）", "adv": "変化後の画像", "pred": "{d}（{p:.0%}）",
           "eps": "1ピクセルあたりの最大の変化量", "acc": "正解率", "pgd": "狙った変化（PGD）", "fgsm": "狙った変化（FGSM）",
           "random": "同じ大きさのランダムなノイズ", "train": "学習データ", "reversed": "評価：色を逆に", "grey": "評価：灰色の背景",
           "correlated": "評価：学習と同じ組み合わせ", "corr": "背景色との一致 {c:.0%}", "random_bg": "背景色はランダム",
           "circle": "円", "square": "四角", "pcircle": "円の確率 {p:.0%}", "saliency_short": "一致 100% で学習したモデル",
           "saliency_rand": "背景ランダムで学習したモデル", "image": "評価画像（色を逆に）"},
    "en": {"orig": "Original", "delta": "Change added (amplified)", "adv": "After the change", "pred": "{d} ({p:.0%})",
           "eps": "Maximum change per pixel", "acc": "Accuracy", "pgd": "Targeted change (PGD)", "fgsm": "Targeted change (FGSM)",
           "random": "Random noise of the same size", "train": "Training data", "reversed": "Test: colours reversed", "grey": "Test: grey background",
           "correlated": "Test: same pairing as training", "corr": "Background matches {c:.0%}", "random_bg": "Random background",
           "circle": "circle", "square": "square", "pcircle": "P(circle) {p:.0%}", "saliency_short": "Trained with 100% match",
           "saliency_rand": "Trained with random backgrounds", "image": "Test image (colours reversed)"},
}


def adversarial_examples(t, lang):
    r = read_json("08_adversarial.json")["examples"]
    npz = np.load(RESULTS / "08_examples.npz")
    k = r["eps"].index(0.2)
    orig, adv = npz["orig"], npz["adv_0.2"]
    n = len(orig)
    fig, axes = plt.subplots(3, n, figsize=(1.55 * n, 5.4))
    for i in range(n):
        axes[0, i].imshow(orig[i], cmap="gray_r", vmin=0, vmax=1)
        axes[0, i].set_title(t["pred"].format(d=r["labels"][i], p=r["orig_prob"][k][i]), fontsize=10, color=TEAL)
        axes[1, i].imshow(adv[i] - orig[i], cmap="RdBu_r", vmin=-0.2, vmax=0.2)
        axes[2, i].imshow(adv[i], cmap="gray_r", vmin=0, vmax=1)
        axes[2, i].set_title(t["pred"].format(d=r["adv_label"][k][i], p=r["adv_prob"][k][i]), fontsize=10, color=ROSE)
        for row in range(3):
            bare(axes[row, i])
    for row, key in enumerate(("orig", "delta", "adv")):
        axes[row, 0].set_ylabel(t[key], fontsize=10, rotation=0, ha="right", va="center", labelpad=10)
    fig.tight_layout()
    save(fig, "08-adversarial.png", lang)


def epsilon_curve(t, lang):
    r = read_json("08_adversarial.json")
    eps = r["epsilons"]
    fig, ax = plt.subplots(figsize=(8, 4))
    for key, color in (("random", SLATE), ("fgsm", AMBER), ("pgd", ROSE)):
        vals = np.array([run[key] for run in r["runs"]])
        ax.plot(eps, vals.mean(0), color=color, lw=2.4, marker="o", ms=5, label=t[key])
        ax.fill_between(eps, vals.min(0), vals.max(0), color=color, alpha=0.15, lw=0)
    ax.set_xlabel(t["eps"])
    ax.set_ylabel(t["acc"])
    ax.set_ylim(0, 1.02)
    ax.set_yticks([0, 0.5, 1], ["0%", "50%", "100%"])
    ax.legend(loc="lower left")
    fig.tight_layout()
    save(fig, "08-epsilon.png", lang)


def shortcut_data(t, lang):
    npz = np.load(RESULTS / "08_shortcut_corr_1.0.npz")
    rows = [("train", npz["train"][:6], npz["train_label"][:6]), ("reversed", npz["img_reversed"], npz["label_reversed"]),
            ("grey", npz["img_grey"], npz["label_grey"])]
    fig, axes = plt.subplots(3, 6, figsize=(10, 5.6))
    for r, (key, imgs, labels) in enumerate(rows):
        for c in range(6):
            axes[r, c].imshow(imgs[c].transpose(1, 2, 0))
            bare(axes[r, c])
            axes[r, c].set_title(t["circle"] if labels[c] == 0 else t["square"], fontsize=9, color=SUB)
        axes[r, 0].set_ylabel(t[key], fontsize=10, rotation=0, ha="right", va="center", labelpad=10)
    fig.tight_layout()
    save(fig, "08-shortcut-data.png", lang)


def shortcut_accuracy(t, lang):
    r = read_json("08_shortcut.json")
    names = [f"corr_{c}" for c in r["config"]["correlations"]] + ["random_bg"]
    labels = [t["corr"].format(c=c) for c in r["config"]["correlations"]] + [t["random_bg"]]
    tests = [("correlated", TEAL), ("reversed", ROSE), ("grey", SLATE)]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(11, 4))
    for k, (test, color) in enumerate(tests):
        vals = np.array([[run[test] for run in r["runs"][n]] for n in names])
        pos = x + (k - 1) * 0.26
        ax.bar(pos, vals.mean(1), 0.24, color=color, label=t[test])
        for i in range(len(names)):
            ax.scatter(np.full(vals.shape[1], pos[i]), vals[i], s=8, color=INK, zorder=3)
    ax.set_xticks(x, labels, fontsize=10)
    ax.set_ylim(0, 1.05)
    ax.set_yticks([0, 0.5, 1], ["0%", "50%", "100%"])
    ax.set_ylabel(t["acc"])
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.15), fontsize=10)
    fig.tight_layout()
    save(fig, "08-shortcut-accuracy.png", lang)


def saliency_figure(t, lang):
    short = np.load(RESULTS / "08_shortcut_corr_1.0.npz")
    rand = np.load(RESULTS / "08_shortcut_random_bg.npz")
    fig, axes = plt.subplots(3, 4, figsize=(8, 6.4))
    for c in range(4):
        axes[0, c].imshow(short["img_reversed"][c].transpose(1, 2, 0))
        for r, (npz, title) in enumerate(((short, "saliency_short"), (rand, "saliency_rand")), start=1):
            sal = npz["sal_reversed"][c]
            axes[r, c].imshow(sal / (sal.max() + 1e-8), cmap="magma", vmin=0, vmax=1)
            axes[r, c].set_title(t["pcircle"].format(p=npz["pcircle_reversed"][c]), fontsize=9, color=SUB)
        for r in range(3):
            bare(axes[r, c])
    for r, key in enumerate(("image", "saliency_short", "saliency_rand")):
        axes[r, 0].set_ylabel(t[key], fontsize=9.5, rotation=0, ha="right", va="center", labelpad=8)
    fig.tight_layout()
    save(fig, "08-saliency.png", lang)


def main() -> None:
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        adversarial_examples(t, lang)
        epsilon_curve(t, lang)
        shortcut_data(t, lang)
        shortcut_accuracy(t, lang)
        saliency_figure(t, lang)


if __name__ == "__main__":
    main()
