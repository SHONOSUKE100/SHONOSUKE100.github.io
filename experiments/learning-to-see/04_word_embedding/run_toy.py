"""Experiment 4A: Word2Vec on a made-up corpus. Do relationships appear as directions?

Run: python run_toy.py   (writes results/04_toy.json)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from gensim.models import Word2Vec
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import write_json  # noqa: E402

from analogy import Vectors, analogy_accuracy  # noqa: E402
from corpus import CATEGORIES, analogy_sets, make_corpus  # noqa: E402

SEEDS = [0, 1, 2, 3, 4]
CONFIG = {"sentences": 60_000, "dim": 32, "window": 5, "negative": 5, "epochs": 20, "sg": 1}


def measure(v: Vectors, seed: int) -> dict:
    words = [w for ws in CATEGORIES.values() for w in ws]
    labels = [c for c, ws in CATEGORIES.items() for _ in ws]
    x = np.stack([v.vec(w) for w in words])
    ari = adjusted_rand_score(labels, KMeans(len(CATEGORIES), n_init=10, random_state=seed).fit_predict(x))
    out = {"category_ari": float(ari)}
    for k, pairs in analogy_sets().items():
        out[f"analogy_{k}"], out[f"analogy_{k}_kind"] = analogy_accuracy(v, pairs)
    return out


def main() -> None:
    result = {"config": CONFIG, "seeds": SEEDS, "metrics": {"learned": [], "random": []}}
    for seed in SEEDS:
        corpus = make_corpus(CONFIG["sentences"], seed)
        model = Word2Vec(vector_size=CONFIG["dim"], window=CONFIG["window"], min_count=1, sg=CONFIG["sg"],
                         negative=CONFIG["negative"], workers=1, seed=seed)
        model.build_vocab(corpus)
        words = model.wv.index_to_key
        rng = np.random.default_rng(seed)
        result["metrics"]["random"].append(measure(Vectors(words, rng.normal(size=(len(words), CONFIG["dim"]))), seed))
        snapshots = []
        shown = [w for ws in CATEGORIES.values() for w in ws]
        for epoch in range(CONFIG["epochs"] + 1):
            if seed == 0 and (epoch <= 5 or epoch % 5 == 0):
                x = np.stack([model.wv[w] for w in shown])
                snapshots.append({"epoch": epoch, "xy": PCA(2, random_state=0).fit_transform(x / np.linalg.norm(x, axis=1, keepdims=True)).round(4).tolist()})
            if epoch < CONFIG["epochs"]:
                a = 0.025 - 0.0249 * epoch / CONFIG["epochs"]
                model.train(corpus, total_examples=len(corpus), epochs=1, start_alpha=a, end_alpha=a - 0.0249 / CONFIG["epochs"])
        v = Vectors(words, np.stack([model.wv[w] for w in words]))
        m = measure(v, seed)
        result["metrics"]["learned"].append(m)
        if seed == 0:
            result["shown"] = shown
            result["categories"] = [c for c, ws in CATEGORIES.items() for _ in ws]
            result["snapshots"] = snapshots
            result["neighbors"] = {w: v.nearest(v.vec(w), 5, (w,)) for w in ("cat", "tokyo", "doctor", "ate", "cats")}
            result["examples"] = {f"{b} - {a} + {c}": v.analogy(a, b, c, 3) for a, b, c in
                                  [("japan", "tokyo", "france"), ("cat", "cats", "horse"), ("eat", "ate", "swim"), ("doctor", "hospital", "pilot")]}
            # PCA of just the capital pairs, to show the country -> capital arrows.
            pairs = analogy_sets()["capital"]
            x = np.stack([v.vec(w) for p in pairs for w in p])
            result["capital_pca"] = {"pairs": pairs, "xy": PCA(2, random_state=0).fit_transform(x - x.mean(0)).round(4).tolist()}
        print(f"seed {seed}: {m}", flush=True)
    for kind in ("learned", "random"):
        ms = result["metrics"][kind]
        print(kind, {k: f"{np.mean([x[k] for x in ms]):.3f}±{np.std([x[k] for x in ms]):.3f}" for k in ms[0]})
    print(result["examples"])
    print(result["neighbors"])
    write_json("04_toy.json", result)


if __name__ == "__main__":
    main()
