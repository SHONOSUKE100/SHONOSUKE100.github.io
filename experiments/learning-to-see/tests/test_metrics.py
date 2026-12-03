"""Small checks for the measurement code that the article's numbers depend on.

Run from experiments/learning-to-see:  python -m pytest tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import networkx as nx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for sub in ("03_graph_embedding", "04_word_embedding", "06_emergent_communication"):
    sys.path.insert(0, str(ROOT / sub))

from analogy import Vectors, analogy_accuracy  # noqa: E402
from analysis import mutual_information, position_attribute_mi, topographic_similarity  # noqa: E402
from metrics import align, neighbor_recall  # noqa: E402


def test_mutual_information_of_identical_sequences_is_entropy():
    xs = [0, 1, 2, 3] * 5
    assert abs(mutual_information(xs, xs) - 2.0) < 1e-9


def test_position_mi_detects_a_symbol_that_names_an_attribute():
    objects = np.array([[c, s] for c in range(3) for s in range(3)])
    messages = np.stack([objects[:, 0], np.zeros(len(objects), dtype=int)], 1)  # position 0 = colour, position 1 = constant
    mi = position_attribute_mi(messages, objects)
    assert abs(mi[0, 0] - 1.0) < 1e-9 and mi[0, 1] < 1e-9 and mi[1].max() < 1e-9


def test_topographic_similarity_is_one_for_a_perfectly_compositional_code():
    objects = np.array([[c, s] for c in range(3) for s in range(3)])
    assert topographic_similarity(objects.copy(), objects) > 0.99


def test_procrustes_alignment_undoes_rotation_and_scale():
    coords = np.random.default_rng(0).normal(size=(20, 2))
    theta = 0.7
    rot = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
    aligned, disparity = align(coords @ rot * 3 + 5, coords)
    assert disparity < 1e-9 and np.allclose(aligned, coords, atol=1e-6)


def test_neighbor_recall_is_one_when_embedding_matches_a_path():
    g = nx.path_graph(10)
    g = nx.relabel_nodes(g, {i: f"n{i}" for i in g})
    nodes = sorted(g.nodes, key=lambda n: int(n[1:]))
    angles = np.linspace(0, np.pi / 2, 10)  # positions along an arc: cosine neighbours are graph neighbours
    emb = np.stack([np.cos(angles), np.sin(angles)], 1)
    assert neighbor_recall(g, nodes, emb, k=2) == 1.0


def test_analogy_accuracy_on_a_hand_built_space():
    # a, b, c, d where b - a == d - c exactly.
    words = ["man", "king", "woman", "queen", "apple"]
    vecs = np.array([[1, 0, 0], [1, 1, 0], [0, 0, 1], [0, 1, 1], [5, -3, 2]], dtype=float)
    exact, kind = analogy_accuracy(Vectors(words, vecs), [("man", "king"), ("woman", "queen")])
    assert exact == 1.0 and kind == 1.0
