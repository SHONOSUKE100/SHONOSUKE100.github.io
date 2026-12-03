"""Word arithmetic with pretrained fastText vectors (Common Crawl, 300 dimensions).

Download the vectors yourself (they are large and not stored in this repository), keeping
only the 200,000 most frequent words:

    curl -sL https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.ja.300.vec.gz | gunzip | head -n 200001 > cc.ja.200k.vec
    curl -sL https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.en.300.vec.gz | gunzip | head -n 200001 > cc.en.200k.vec

Run: python3 word_arithmetic.py /path/to/vectors/dir   (writes word_arithmetic.json)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

QUERIES = {
    "ja": [("東京", "日本", "フランス"), ("パリ", "フランス", "ドイツ"), ("夏", "暑い", "寒い"), ("父", "男", "女"),
           ("医者", "病院", "学校"), ("月曜日", "月", "火"), ("王", "男", "女"), ("寿司", "日本", "イタリア"), ("ラーメン", "日本", "韓国")],
    "en": [("Tokyo", "Japan", "France"), ("Paris", "France", "Germany"), ("summer", "hot", "cold"), ("father", "man", "woman"),
           ("doctor", "hospital", "school"), ("walk", "walked", "ran"), ("king", "man", "woman"), ("sushi", "Japan", "Italy"), ("cat", "kitten", "puppy")],
}
# Seven of sixteen candidate pairs, chosen so the labels in the figure do not overlap.
PAIRS = {
    "ja": [("日本", "東京"), ("韓国", "ソウル"), ("イタリア", "ローマ"), ("ギリシャ", "アテネ"), ("ドイツ", "ベルリン"), ("ロシア", "モスクワ"), ("トルコ", "アンカラ")],
    "en": [("Japan", "Tokyo"), ("Korea", "Seoul"), ("Italy", "Rome"), ("Greece", "Athens"), ("Germany", "Berlin"), ("Russia", "Moscow"), ("Turkey", "Ankara")],
}


def load(path: Path) -> tuple[list[str], dict[str, int], np.ndarray]:
    words, vecs = [], []
    with path.open(encoding="utf-8") as f:
        next(f)  # header: count and dimension
        for line in f:
            parts = line.rstrip().split(" ")
            words.append(parts[0])
            vecs.append(np.asarray(parts[1:], dtype=np.float32))
    v = np.stack(vecs)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return words, {w: i for i, w in enumerate(words)}, v


def nearest(words, vecs, query, k, exclude=()):
    sims = vecs @ (query / np.linalg.norm(query))
    out = []
    for i in np.argsort(-sims):
        if words[i] not in exclude:
            out.append([words[i], round(float(sims[i]), 3)])
        if len(out) == k:
            return out


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    result = {}
    for lang in ("ja", "en"):
        words, index, vecs = load(src / f"cc.{lang}.200k.vec")
        analogies = []
        for a, b, c in QUERIES[lang]:
            q = vecs[index[a]] - vecs[index[b]] + vecs[index[c]]
            # The usual convention excludes the three input words; "raw" shows what happens without it.
            row = {"a": a, "b": b, "c": c, "top": nearest(words, vecs, q, 3, (a, b, c)), "raw": nearest(words, vecs, q, 3)}
            analogies.append(row)
            print(f"{a} - {b} + {c} = {row['top']}  (raw: {row['raw'][0][0]})")
        # Project country and capital vectors onto their first two principal components.
        names = [w for pair in PAIRS[lang] for w in pair]
        m = vecs[[index[w] for w in names]]
        m = m - m.mean(0)
        _, _, vt = np.linalg.svd(m, full_matrices=False)
        xy = m @ vt[:2].T
        result[lang] = {"analogies": analogies, "pca": {w: [round(float(x), 4), round(float(y), 4)] for w, (x, y) in zip(names, xy)},
                        "pairs": PAIRS[lang]}
    (HERE / "word_arithmetic.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
