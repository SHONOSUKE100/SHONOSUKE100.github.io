"""Figures and animation for experiment 5. Run after evaluate.py (seed 0 is shown; other seeds appear in the metrics)."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BG, BLUE, INK, LANGS, RESULTS, ROSE, SLATE, SUB, TEAL, bare, read_json, save, save_animation, setup  # noqa: E402

from model import OBSERVED  # noqa: E402

SEED = 0
T = {
    "ja": {"truth": "実際", "pred": "モデル", "observed": "観測中", "imagined": "予測（自分の予測だけで先へ）",
           "horizon": "観測をやめてからのステップ数", "err": "ボール位置の誤差（中央値・ピクセル）", "model": "学習したモデル",
           "constant_velocity": "等速で直進すると仮定", "stay": "最後の位置にとどまると仮定", "test": "学習と同じ範囲の重力",
           "ood": "学習より強い重力", "r2": "線形に読み取れた度合い（R²）", "trained": "学習後", "untrained": "学習前（ランダムな重み）",
           "x": "横位置", "y": "高さ", "vx": "横の速度", "vy": "縦の速度", "gravity": "重力", "restitution": "反発係数",
           "true_v": "実際の縦の速度", "probe_v": "内部状態から読み取った縦の速度", "frame": "{t} 枚目",
           "latent": "内部状態の軌跡（PCA）", "height": "ボールの高さ（下ほど大きい）"},
    "en": {"truth": "Actual", "pred": "Model", "observed": "Observing", "imagined": "Predicting (running on its own predictions)",
           "horizon": "Steps since observation stopped", "err": "Ball position error (median, pixels)", "model": "Trained model",
           "constant_velocity": "Assume constant velocity", "stay": "Assume it stays put", "test": "Gravity within the training range",
           "ood": "Stronger gravity than in training", "r2": "How linearly readable (R²)", "trained": "Trained", "untrained": "Untrained (random weights)",
           "x": "x position", "y": "height", "vx": "x velocity", "vy": "y velocity", "gravity": "gravity", "restitution": "bounciness",
           "true_v": "Actual vertical velocity", "probe_v": "Vertical velocity read from the hidden state", "frame": "frame {t}",
           "latent": "Hidden-state trajectories (PCA)", "height": "Ball height (larger is lower)"},
}


def tile(frame: np.ndarray, scale: int = 4) -> Image.Image:
    return Image.fromarray(frame.transpose(1, 2, 0)).resize((frame.shape[2] * scale, frame.shape[1] * scale), Image.NEAREST)


def rollout_animation(t, lang):
    ex = np.load(RESULTS / f"05_examples-{SEED}.npz")
    truth, pred = ex["test_truth"], ex["test_pred"]
    n, frames_total = truth.shape[:2]
    scale, gap, label_h = 4, 8, 28
    cell = 32 * scale
    w = n * cell + (n - 1) * gap + 90
    h = 2 * cell + gap + label_h + 10
    bg = tuple(int(BG[i:i + 2], 16) for i in (1, 3, 5))
    family = "Hiragino Sans" if lang == "ja" else "Helvetica Neue"
    font = ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family=family)), 15)
    out = []
    for step in range(frames_total):
        img = Image.new("RGB", (w, h), bg)
        d = ImageDraw.Draw(img)
        observing = step < OBSERVED
        d.text((90, 6), (t["observed"] if observing else t["imagined"]) + f"  ({step + 1}/{frames_total})",
               fill=tuple(int((TEAL if observing else ROSE)[i:i + 2], 16) for i in (1, 3, 5)), font=font)
        d.text((4, label_h + cell // 2), t["truth"], fill=(38, 50, 61), font=font)
        d.text((4, label_h + cell + gap + cell // 2), t["pred"], fill=(38, 50, 61), font=font)
        for i in range(n):
            x = 90 + i * (cell + gap)
            img.paste(tile(truth[i, step], scale), (x, label_h))
            # pred[k] is the prediction of frame k+1; frame 0 has no prediction, so show the real one.
            shown = truth[i, 0] if step == 0 else pred[i, step - 1]
            img.paste(tile(shown, scale), (x, label_h + cell + gap))
        out.append(img)
    save_animation(out, "05-rollout.webp", lang, duration_ms=220, last_hold_ms=1500)


def rollout_strip(t, lang):
    ex = np.load(RESULTS / f"05_examples-{SEED}.npz")
    truth, pred = ex["test_truth"][0], ex["test_pred"][0]
    steps = [3, 6, 8, 10, 13, 16, 19, 23]
    fig, axes = plt.subplots(2, len(steps), figsize=(1.6 * len(steps), 3.8))
    for k, s in enumerate(steps):
        axes[0, k].imshow(truth[s].transpose(1, 2, 0))
        axes[1, k].imshow(pred[s - 1].transpose(1, 2, 0))
        axes[0, k].set_title(t["frame"].format(t=s + 1), fontsize=9, color=TEAL if s < OBSERVED else ROSE)
        for r in range(2):
            bare(axes[r, k])
    axes[0, 0].set_ylabel(t["truth"], rotation=0, ha="right", va="center", fontsize=10)
    axes[1, 0].set_ylabel(t["pred"], rotation=0, ha="right", va="center", fontsize=10)
    fig.tight_layout()
    save(fig, "05-rollout-strip.png", lang)


def error_figure(evals, t, lang):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    for ax, key, title in ((axes[0], "test", t["test"]), (axes[1], "ood_gravity", t["ood"])):
        for name, color in (("stay", SLATE), ("constant_velocity", AMBER), ("model", TEAL)):
            vals = np.array([[np.nan if v is None else v for v in e["rollout"][key][name]] for e in evals], dtype=float)
            hz = np.arange(1, vals.shape[1] + 1)
            ax.plot(hz, np.nanmean(vals, 0), color=color, lw=2.4, marker="o", ms=4, label=t[name])
            if len(evals) > 1:
                ax.fill_between(hz, np.nanmin(vals, 0), np.nanmax(vals, 0), color=color, alpha=0.15, lw=0)
        ax.set_title(title, loc="left")
        ax.set_xlabel(t["horizon"])
    axes[0].set_ylabel(t["err"])
    axes[0].legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    save(fig, "05-error.png", lang)


def probe_figure(evals, t, lang):
    keys = ["x", "y", "vx", "vy", "gravity", "restitution"]

    def values(e, kind):
        p = e["probe"][kind]
        return [p["state_r2"][k] for k in keys[:4]] + [p["gravity_r2"], p["restitution_r2"]]

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.2), gridspec_kw={"width_ratios": [1.6, 1]})
    x = np.arange(len(keys))
    for k, (kind, color) in enumerate((("untrained", SLATE), ("trained", TEAL))):
        vals = np.array([values(e, kind) for e in evals])
        pos = x + (k - 0.5) * 0.38
        axes[0].bar(pos, vals.mean(0), 0.36, color=color, label=t[kind])
        for i in range(len(keys)):
            axes[0].scatter(np.full(len(evals), pos[i]), vals[:, i], s=10, color=INK, zorder=3)
    axes[0].set_xticks(x, [t[k] for k in keys])
    axes[0].set_ylim(min(0, axes[0].get_ylim()[0]), 1)
    axes[0].axhline(0, color=SLATE, lw=0.8)
    axes[0].set_ylabel(t["r2"])
    axes[0].legend(loc="upper right", fontsize=9)
    sc = evals[0]["probe"]["trained"]["velocity_scatter"]
    axes[1].scatter(sc["true"], sc["pred"], s=5, color=TEAL, alpha=0.4, lw=0)
    lim = [min(sc["true"]), max(sc["true"])]
    axes[1].plot(lim, lim, color=INK, lw=1, ls=(0, (4, 3)))
    axes[1].set_xlabel(t["true_v"])
    axes[1].set_ylabel(t["probe_v"])
    fig.tight_layout()
    save(fig, "05-probe.png", lang)


def latent_figure(e, t, lang):
    lat = e["latent"]
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    for xy, ys in zip(lat["xy"], lat["y"]):
        xy = np.asarray(xy)
        ax.plot(xy[:, 0], xy[:, 1], color=SLATE, lw=0.8, alpha=0.6, zorder=1)
        sc = ax.scatter(xy[:, 0], xy[:, 1], c=ys, cmap="viridis", s=18, zorder=2, vmin=0, vmax=32)
    fig.colorbar(sc, ax=ax, label=t["height"], shrink=0.8)
    ax.set_title(t["latent"], loc="left")
    bare(ax)
    save(fig, "05-latent.png", lang)


def occlusion_strip(t, lang):
    ex = np.load(RESULTS / f"05_examples-{SEED}.npz")
    truth, pred = ex["tf_truth"][0], ex["tf_pred"][0]
    fig, axes = plt.subplots(2, 12, figsize=(16, 3.4))
    for k, s in enumerate(range(6, 18)):
        axes[0, k].imshow(truth[s].transpose(1, 2, 0))
        axes[1, k].imshow(pred[s - 1].transpose(1, 2, 0))
        axes[0, k].set_title(t["frame"].format(t=s + 1), fontsize=9)
        for r in range(2):
            bare(axes[r, k])
    axes[0, 0].set_ylabel(t["truth"], rotation=0, ha="right", va="center", fontsize=10)
    axes[1, 0].set_ylabel(t["pred"], rotation=0, ha="right", va="center", fontsize=10)
    fig.tight_layout()
    save(fig, "05-occlusion.png", lang)


def main() -> None:
    evals = [read_json(p.name) for p in sorted(RESULTS.glob("05_eval-*.json"))]
    e0 = read_json(f"05_eval-{SEED}.json")
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        rollout_animation(t, lang)
        rollout_strip(t, lang)
        error_figure(evals, t, lang)
        probe_figure(evals, t, lang)
        latent_figure(e0, t, lang)
        occlusion_strip(t, lang)


if __name__ == "__main__":
    main()
