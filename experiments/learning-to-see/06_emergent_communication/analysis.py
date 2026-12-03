"""What the emerged messages mean: mutual information with attributes, and compositionality."""
from __future__ import annotations

import itertools

import numpy as np
from scipy.stats import spearmanr


def mutual_information(xs, ys) -> float:
    """MI in bits between two discrete sequences."""
    xs, ys = np.asarray(xs), np.asarray(ys)
    mi = 0.0
    for x in np.unique(xs):
        for y in np.unique(ys):
            pxy = np.mean((xs == x) & (ys == y))
            if pxy > 0:
                mi += pxy * np.log2(pxy / (np.mean(xs == x) * np.mean(ys == y)))
    return float(mi)


def position_attribute_mi(messages: np.ndarray, objects: np.ndarray) -> np.ndarray:
    """(positions, attributes) matrix of MI, normalised by each attribute's entropy (1 = the position fully names it)."""
    out = np.zeros((messages.shape[1], objects.shape[1]))
    for p in range(messages.shape[1]):
        for a in range(objects.shape[1]):
            h = mutual_information(objects[:, a], objects[:, a])
            out[p, a] = mutual_information(messages[:, p], objects[:, a]) / h
    return out


def topographic_similarity(messages: np.ndarray, objects: np.ndarray) -> float:
    """Spearman correlation between attribute differences and message differences over all pairs.

    High when similar objects get similar messages, as in a compositional language.
    """
    pairs = list(itertools.combinations(range(len(objects)), 2))
    meaning = [np.sum(objects[i] != objects[j]) for i, j in pairs]
    form = [np.sum(messages[i] != messages[j]) for i, j in pairs]
    return float(spearmanr(meaning, form).statistic)
