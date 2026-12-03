"""Shared plotting style, paths, and helpers for every experiment.

Figures are written for both languages: Japanese into public/images/writings/learning-to-see/
and English into its en/ subdirectory. Text in a figure comes from a {"ja": ..., "en": ...} dict.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = ROOT.parents[1] / "public/images/writings/learning-to-see"
LANGS = ("ja", "en")

BG = "#F4F6F8"
PANEL = "#FFFFFF"
INK = "#26323D"
SUB = "#52606D"
GRID = "#D5DCE3"
TEAL = "#0F766E"
AMBER = "#B45309"
BLUE = "#1D4E89"
ROSE = "#9D174D"
GOLD = "#CA8A04"
SLATE = "#94A3B8"
PALETTE = [TEAL, AMBER, BLUE, ROSE, GOLD, "#4D7C0F", "#6D28D9", "#0E7490"]


def setup(lang: str) -> None:
    """Apply the shared matplotlib style for one language."""
    plt.rcParams.update({
        "font.family": ["Hiragino Sans", "Helvetica Neue", "DejaVu Sans"] if lang == "ja" else ["Helvetica Neue", "DejaVu Sans"],
        "font.size": 12,
        "axes.facecolor": PANEL,
        "figure.facecolor": BG,
        "savefig.facecolor": BG,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.grid": False,
        "xtick.color": SUB,
        "ytick.color": SUB,
        "text.color": INK,
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def out_path(name: str, lang: str) -> Path:
    path = FIGURES / name if lang == "ja" else FIGURES / "en" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def save(fig, name: str, lang: str, dpi: int = 160) -> Path:
    path = out_path(name, lang)
    fig.savefig(path, dpi=dpi, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return path


def bare(ax) -> None:
    """Hide ticks and spines for panels where axes carry no meaning."""
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
    except ImportError:
        pass


def device():
    import torch
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def write_json(name: str, data) -> Path:
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def read_json(name: str):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def save_animation(frames: list, name: str, lang: str, duration_ms: int = 80, last_hold_ms: int = 1500) -> Path:
    """Save PIL frames as an animated WebP that loops forever."""
    path = out_path(name, lang)
    durations = [duration_ms] * (len(frames) - 1) + [last_hold_ms]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=80, method=4)
    return path


def fig_to_image(fig):
    """Render a matplotlib figure to a PIL image."""
    from PIL import Image
    fig.canvas.draw()
    img = Image.frombuffer("RGBA", fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert("RGB")
    plt.close(fig)
    return img
