"""Experiment 3: learn embeddings for places from random walks alone, then compare them with the map.

Run: python run.py   (writes results/03_graph_embedding.json)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from gensim.models import Word2Vec
from sklearn.decomposition import PCA

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import write_json  # noqa: E402

from metrics import align, distance_correlation, district_ari, neighbor_recall  # noqa: E402
from town import build_town, random_walks  # noqa: E402

SEEDS = [0, 1, 2, 3, 4]
CONFIG = {"walks_per_node": 20, "walk_length": 40, "dim": 16, "window": 5, "negative": 5, "epochs": 30, "sg": 1}


def evaluate(g, nodes, coords, districts, emb, seed):
    flat = PCA(2, random_state=0).fit_transform(emb)
    aligned, disparity = align(flat, coords)
    return {"distance_spearman": distance_correlation(g, nodes, emb), "neighbor_recall@4": neighbor_recall(g, nodes, emb),
            "district_ari": district_ari(emb, districts, seed), "procrustes_disparity_pca2d": disparity}, aligned


def main() -> None:
    g, pos, district = build_town()
    nodes = sorted(g.nodes)
    coords = np.array([pos[n] for n in nodes], dtype=float)
    districts = [district[n] for n in nodes]
    result = {"config": CONFIG, "seeds": SEEDS, "nodes": nodes, "coords": coords.tolist(), "districts": districts,
              "edges": [[a, b] for a, b in g.edges], "metrics": {"learned": [], "random": []}}
    for seed in SEEDS:
        walks = random_walks(g, CONFIG["walks_per_node"], CONFIG["walk_length"], seed)
        model = Word2Vec(vector_size=CONFIG["dim"], window=CONFIG["window"], min_count=1, sg=CONFIG["sg"],
                         negative=CONFIG["negative"], workers=1, seed=seed)
        model.build_vocab(walks)
        rng = np.random.default_rng(seed)
        random_emb = rng.normal(size=(len(nodes), CONFIG["dim"]))
        m_rand, _ = evaluate(g, nodes, coords, districts, random_emb, seed)
        result["metrics"]["random"].append(m_rand)
        frames = []
        if seed == 0:
            result["walk_examples"] = [w[:8] for w in walks[:4]]
            init = np.array([model.wv[n] for n in nodes])
            frames.append({"epoch": 0, "xy": align(PCA(2, random_state=0).fit_transform(init), coords)[0].round(3).tolist()})
        # Train one epoch at a time so we can watch the layout form; the learning rate decays linearly overall.
        alpha0, alpha_min = 0.025, 0.0001
        # The layout forms within the first pass over the walks, so record that pass in small chunks.
        chunks = 20 if seed == 0 else 1
        for epoch in range(CONFIG["epochs"]):
            parts = np.array_split(np.arange(len(walks)), chunks if epoch == 0 else 1)
            for k, idx in enumerate(parts):
                frac = (epoch + k / len(parts)) / CONFIG["epochs"]
                frac_next = (epoch + (k + 1) / len(parts)) / CONFIG["epochs"]
                part = [walks[i] for i in idx]
                model.train(part, total_examples=len(part), epochs=1,
                            start_alpha=alpha0 - (alpha0 - alpha_min) * frac, end_alpha=alpha0 - (alpha0 - alpha_min) * frac_next)
                if seed == 0:
                    emb = np.array([model.wv[n] for n in nodes])
                    frames.append({"epoch": round(epoch + (k + 1) / len(parts), 3),
                                   "xy": align(PCA(2, random_state=0).fit_transform(emb), coords)[0].round(3).tolist(),
                                   "distance_spearman": distance_correlation(g, nodes, emb)})
        emb = np.array([model.wv[n] for n in nodes])
        m, aligned = evaluate(g, nodes, coords, districts, emb, seed)
        result["metrics"]["learned"].append(m)
        if seed == 0:
            result["frames"] = frames
            result["random_xy"] = align(PCA(2, random_state=0).fit_transform(random_emb), coords)[0].round(3).tolist()
            # Nearest places to a few query points, by cosine similarity in the full 16-D space.
            u = emb / np.linalg.norm(emb, axis=1, keepdims=True)
            sims = u @ u.T
            queries = {}
            for q in ("bridge", "village", "west"):
                qi = next(i for i, d in enumerate(districts) if d == q)
                order = [j for j in np.argsort(-sims[qi]) if j != qi][:6]
                queries[nodes[qi]] = [[nodes[j], round(float(sims[qi, j]), 3)] for j in order]
            result["queries"] = queries
        print(f"seed {seed}: learned {m}\n        random  {m_rand}", flush=True)
    for kind in ("learned", "random"):
        ms = result["metrics"][kind]
        print(kind, {k: f"{np.mean([x[k] for x in ms]):.3f}±{np.std([x[k] for x in ms]):.3f}" for k in ms[0]})
    write_json("03_graph_embedding.json", result)


if __name__ == "__main__":
    main()
