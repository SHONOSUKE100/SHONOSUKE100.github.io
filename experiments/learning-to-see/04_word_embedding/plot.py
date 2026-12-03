"""Figures and animation for experiment 4. Run after run_toy.py and run_real.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import AMBER, BLUE, GRID, INK, LANGS, PALETTE, SLATE, SUB, TEAL, bare, fig_to_image, read_json, save, save_animation, setup  # noqa: E402

# Japanese labels for the toy corpus's English tokens (figures only; the corpus itself is English).
JA = {"cat": "猫", "dog": "犬", "horse": "馬", "cow": "牛", "sheep": "羊", "lion": "ライオン", "tiger": "トラ", "bear": "クマ",
      "rabbit": "ウサギ", "fox": "キツネ", "bread": "パン", "rice": "米", "apple": "リンゴ", "cheese": "チーズ", "fish": "魚",
      "soup": "スープ", "noodles": "麺", "cake": "ケーキ", "japan": "日本", "france": "フランス", "italy": "イタリア",
      "germany": "ドイツ", "spain": "スペイン", "egypt": "エジプト", "china": "中国", "kenya": "ケニア", "peru": "ペルー",
      "canada": "カナダ", "india": "インド", "brazil": "ブラジル", "tokyo": "東京", "paris": "パリ", "rome": "ローマ",
      "berlin": "ベルリン", "madrid": "マドリード", "cairo": "カイロ", "beijing": "北京", "nairobi": "ナイロビ", "lima": "リマ",
      "ottawa": "オタワ", "delhi": "デリー", "brasilia": "ブラジリア", "doctor": "医者", "teacher": "教師", "farmer": "農家",
      "chef": "料理人", "pilot": "パイロット", "librarian": "司書", "eat": "食べる", "run": "走る", "walk": "歩く", "see": "見る",
      "go": "行く", "sing": "歌う", "swim": "泳ぐ", "write": "書く"}
T = {
    "ja": {"animal": "動物", "food": "食べ物", "country": "国", "city": "都市", "job": "職業", "verb": "動詞",
           "epoch": "{e} 周目の学習", "exact": "対応する単語まで正解", "kind": "関係の種類は正解", "random": "ランダムなベクトル",
           "capital": "国 → 首都", "plural": "単数 → 複数", "past": "現在 → 過去", "workplace": "職業 → 職場",
           "country_l": "国", "capital_l": "首都"},
    "en": {"animal": "Animals", "food": "Food", "country": "Countries", "city": "Cities", "job": "Jobs", "verb": "Verbs",
           "epoch": "epoch {e}", "exact": "Exactly the right word", "kind": "Right kind of word", "random": "Random vectors",
           "capital": "country → capital", "plural": "singular → plural", "past": "present → past", "workplace": "job → workplace",
           "country_l": "Country", "capital_l": "Capital"},
}
CAT_COLORS = {"animal": TEAL, "food": AMBER, "country": BLUE, "city": "#0E7490", "job": "#9D174D", "verb": "#CA8A04"}


def label(word, lang):
    return JA.get(word, word) if lang == "ja" else word


def toy_panel(ax, r, xy, lang, t, labels=True):
    xy = np.asarray(xy)
    for cat, color in CAT_COLORS.items():
        idx = [i for i, c in enumerate(r["categories"]) if c == cat]
        ax.scatter(xy[idx, 0], xy[idx, 1], color=color, s=36, label=t[cat], zorder=2, lw=0)
        if labels:
            for i in idx:
                ax.annotate(label(r["shown"][i], lang), xy[i], xytext=(4, 3), textcoords="offset points", fontsize=8.5, color=SUB)
    ax.set_aspect("equal", adjustable="datalim")
    bare(ax)


def toy_space(r, t, lang):
    """Words inside a category sit almost on top of each other, so label the categories, not the words."""
    xy = np.asarray(r["snapshots"][-1]["xy"])
    fig, ax = plt.subplots(figsize=(8, 6.4))
    toy_panel(ax, r, xy, lang, t, labels=False)
    for cat, color in CAT_COLORS.items():
        idx = [i for i, c in enumerate(r["categories"]) if c == cat]
        cx, cy = xy[idx].mean(0)
        ax.annotate(t[cat], (cx, cy), xytext=(12, -4), textcoords="offset points", fontsize=12, color=color, weight="bold")
    save(fig, "04-toy-space.png", lang)


def toy_accuracy(r, t, lang):
    rels = ["capital", "plural", "past", "workplace"]
    learned, rand = r["metrics"]["learned"], r["metrics"]["random"]
    x = np.arange(len(rels))
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for k, (key, color, name) in enumerate([("_kind", TEAL, t["kind"]), ("", AMBER, t["exact"])]):
        means = [np.mean([m[f"analogy_{rel}{key}"] for m in learned]) for rel in rels]
        sds = [np.std([m[f"analogy_{rel}{key}"] for m in learned]) for rel in rels]
        ax.bar(x + (k - 0.5) * 0.36, means, 0.34, yerr=sds, color=color, label=name, capsize=3, error_kw={"ecolor": SUB, "lw": 1})
    ax.bar(x + 0.5 * 0.36 + 0.2, [np.mean([m[f"analogy_{rel}_kind"] for m in rand]) for rel in rels], 0.08, color=SLATE, label=t["random"])
    ax.set_xticks(x, [t[rel] for rel in rels])
    ax.set_ylim(0, 1.05)
    ax.set_yticks([0, 0.5, 1], ["0%", "50%", "100%"])
    ax.legend(loc="upper right", fontsize=9, ncol=3, bbox_to_anchor=(1, 1.15))
    fig.tight_layout()
    save(fig, "04-toy-accuracy.png", lang)


def capitals(real, t, lang):
    r = real[lang]["capital_pca"]
    xy = np.asarray(r["xy"])
    fig, ax = plt.subplots(figsize=(9, 5.2))
    for k, (country, capital) in enumerate(r["pairs"]):
        p, q = xy[2 * k], xy[2 * k + 1]
        ax.annotate("", q, p, arrowprops={"arrowstyle": "-|>", "color": AMBER, "lw": 1.6, "shrinkA": 6, "shrinkB": 6})
        down = q[1] < p[1]
        ax.scatter(*p, color=BLUE, s=50, zorder=3)
        ax.scatter(*q, color=TEAL, s=50, zorder=3)
        ax.annotate(country, p, xytext=(0, 9 if down else -15), textcoords="offset points", ha="center", fontsize=11)
        ax.annotate(capital, q, xytext=(0, -15 if down else 9), textcoords="offset points", ha="center", fontsize=11)
    ax.scatter([], [], color=BLUE, label=t["country_l"])
    ax.scatter([], [], color=TEAL, label=t["capital_l"])
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.1), ncol=2)
    ax.margins(0.12)
    bare(ax)
    save(fig, "04-capitals.png", lang)


def main() -> None:
    toy = read_json("04_toy.json")
    real = read_json("04_real.json")
    for lang in LANGS:
        setup(lang)
        t = T[lang]
        toy_space(toy, t, lang)
        toy_accuracy(toy, t, lang)
        capitals(real, t, lang)


if __name__ == "__main__":
    main()
