"""How well an embedding reflects the town graph."""
from __future__ import annotations

import networkx as nx
import numpy as np
from scipy.spatial import procrustes
from scipy.stats import spearmanr
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score


def cosine_distances(x: np.ndarray) -> np.ndarray:
    u = x / np.linalg.norm(x, axis=1, keepdims=True)
    return 1 - u @ u.T


def distance_correlation(g: nx.Graph, nodes: list[str], emb: np.ndarray) -> float:
    """Spearman correlation between shortest-path hops and embedding cosine distance, over all pairs."""
    hops = dict(nx.all_pairs_shortest_path_length(g))
    d = cosine_distances(emb)
    iu = np.triu_indices(len(nodes), 1)
    graph_d = np.array([[hops[a][b] for b in nodes] for a in nodes])[iu]
    return float(spearmanr(graph_d, d[iu]).statistic)


def neighbor_recall(g: nx.Graph, nodes: list[str], emb: np.ndarray, k: int = 4) -> float:
    """Of each place's k nearest places in the embedding, the fraction that are adjacent on the map."""
    d = cosine_distances(emb)
    np.fill_diagonal(d, np.inf)
    index = {n: i for i, n in enumerate(nodes)}
    hits = []
    for i, n in enumerate(nodes):
        nearest = np.argsort(d[i])[:k]
        adjacent = {index[m] for m in g.neighbors(n)}
        hits.append(len(adjacent & set(nearest)) / min(k, len(adjacent)))
    return float(np.mean(hits))


def district_ari(emb: np.ndarray, districts: list[str], seed: int = 0) -> float:
    """Agreement between k-means clusters of the embedding and the three districts (bridges and road excluded)."""
    keep = [i for i, d in enumerate(districts) if d in ("west", "east", "village")]
    u = emb[keep] / np.linalg.norm(emb[keep], axis=1, keepdims=True)
    labels = KMeans(3, n_init=10, random_state=seed).fit_predict(u)
    return float(adjusted_rand_score([districts[i] for i in keep], labels))


def align(emb2d: np.ndarray, coords: np.ndarray) -> tuple[np.ndarray, float]:
    """Rotate, reflect, scale, and shift a 2-D layout onto the true map; returns the layout in map units and the disparity."""
    mtx1, mtx2, disparity = procrustes(coords, emb2d)
    # procrustes standardises both; map the aligned layout back into the map's scale.
    scale = np.linalg.norm(coords - coords.mean(0))
    return mtx2 * scale + coords.mean(0), float(disparity)
