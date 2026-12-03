"""Experiment 4B: the same questions on real word vectors (fastText, Common Crawl + Wikipedia).

Download the vectors first (see README); only the 200,000 most frequent words are used.
Run: python run_real.py /path/to/vectors   (writes results/04_real.json and the demo's neighbor files)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import ROOT, write_json  # noqa: E402

from analogy import analogy_accuracy, load_fasttext  # noqa: E402

DEMO = ROOT.parents[1] / "public/demos/learning-to-see"
CAPITALS = {
    "ja": [("日本", "東京"), ("中国", "北京"), ("韓国", "ソウル"), ("タイ", "バンコク"), ("エジプト", "カイロ"), ("フランス", "パリ"),
           ("イタリア", "ローマ"), ("ギリシャ", "アテネ"), ("ドイツ", "ベルリン"), ("スペイン", "マドリード"), ("ロシア", "モスクワ"),
           ("イギリス", "ロンドン"), ("トルコ", "アンカラ"), ("カナダ", "オタワ"), ("ペルー", "リマ"), ("ケニア", "ナイロビ")],
    "en": [("Japan", "Tokyo"), ("China", "Beijing"), ("Korea", "Seoul"), ("Thailand", "Bangkok"), ("Egypt", "Cairo"), ("France", "Paris"),
           ("Italy", "Rome"), ("Greece", "Athens"), ("Germany", "Berlin"), ("Spain", "Madrid"), ("Russia", "Moscow"),
           ("Britain", "London"), ("Turkey", "Ankara"), ("Canada", "Ottawa"), ("Peru", "Lima"), ("Kenya", "Nairobi")],
}
# The figure shows 7 of the 16 pairs, chosen so the labels do not overlap.
FIGURE_PAIRS = {"ja": ["日本", "韓国", "イタリア", "ギリシャ", "ドイツ", "ロシア", "トルコ"],
                "en": ["Japan", "Korea", "Italy", "Greece", "Germany", "Russia", "Turkey"]}
EXTRA = {
    "en": {"plural": [(a, a + "s") for a in ["cat", "dog", "horse", "cow", "lion", "tiger", "bear", "rabbit", "fox", "bird"]],
           "past": [("eat", "ate"), ("run", "ran"), ("walk", "walked"), ("see", "saw"), ("go", "went"), ("sing", "sang"),
                    ("swim", "swam"), ("write", "wrote")]},
    "ja": {},  # Japanese verbs are split into stems and endings by the tokenizer, so tense pairs are not single words.
}
EXAMPLES = {
    "ja": [("日本", "東京", "フランス"), ("暑い", "夏", "寒い"), ("男", "父", "女"), ("病院", "医者", "学校"), ("猫", "子猫", "犬"),
           ("男", "王", "女"), ("日本", "寿司", "イタリア"), ("男", "医者", "女")],
    "en": [("Japan", "Tokyo", "France"), ("hot", "summer", "cold"), ("man", "father", "woman"), ("hospital", "doctor", "school"),
           ("cat", "cats", "horse"), ("walk", "walked", "swim"), ("man", "king", "woman"), ("Japan", "sushi", "Italy"), ("he", "doctor", "she")],
}
NEIGHBOR_QUERIES = {"ja": ["猫", "東京", "雨", "悲しい"], "en": ["cat", "Tokyo", "rain", "sad"]}
DEMO_PATTERN = {"ja": re.compile(r"^[぀-ヿ一-鿿]{2,}$"), "en": re.compile(r"^[a-z]{3,}$")}


def demo_neighbors(v, lang: str, n_words: int = 3000, pool: int = 40_000, k: int = 10) -> dict:
    """Top-k neighbors for frequent words, so the browser demo needs no vectors."""
    pattern = DEMO_PATTERN[lang]
    candidates = np.array([i for i in range(pool) if pattern.match(v.words[i])])
    words = candidates[:n_words]
    out = {}
    for i in words:
        sims = v.unit[candidates] @ v.unit[i]
        order = candidates[np.argsort(-sims)]
        out[v.words[i]] = [[v.words[j], round(float(v.unit[j] @ v.unit[i]), 3)] for j in order if j != i][:k]
    return out


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Desktop/ml-lab"
    result = {}
    DEMO.mkdir(parents=True, exist_ok=True)
    for lang in ("ja", "en"):
        v = load_fasttext(src / f"cc.{lang}.200k.vec")
        r = {"accuracy": {}, "examples": [], "neighbors": {}}
        for name, pairs in {"capital": CAPITALS[lang], **EXTRA[lang]}.items():
            exact, kind = analogy_accuracy(v, pairs)
            r["accuracy"][name] = {"exact": exact, "kind": kind, "pairs": len(pairs)}
        for a, b, c in EXAMPLES[lang]:
            r["examples"].append({"a": a, "b": b, "c": c, "top": v.analogy(a, b, c, 3), "raw": v.analogy(a, b, c, 1, exclude_inputs=False)})
        for q in NEIGHBOR_QUERIES[lang]:
            r["neighbors"][q] = v.nearest(v.vec(q), 6, (q,))
        pairs = [p for p in CAPITALS[lang] if p[0] in FIGURE_PAIRS[lang]]
        x = np.stack([v.vec(w) for p in pairs for w in p])
        r["capital_pca"] = {"pairs": pairs, "xy": PCA(2, random_state=0).fit_transform(x - x.mean(0)).round(4).tolist()}
        result[lang] = r
        (DEMO / f"neighbors-{lang}.json").write_text(json.dumps(demo_neighbors(v, lang), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(lang, r["accuracy"])
        for e in r["examples"]:
            print(f"  {e['b']} - {e['a']} + {e['c']} = {[w for w, _ in e['top']]}  raw: {e['raw'][0][0]}")
        print("  neighbors:", {q: [w for w, _ in n] for q, n in r["neighbors"].items()})
    write_json("04_real.json", result)


if __name__ == "__main__":
    main()
