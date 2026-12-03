"""Word vector helpers shared by the toy corpus and the real vectors."""
from __future__ import annotations

import numpy as np


class Vectors:
    def __init__(self, words: list[str], vecs: np.ndarray):
        self.words = words
        self.index = {w: i for i, w in enumerate(words)}
        self.unit = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)

    def __contains__(self, word: str) -> bool:
        return word in self.index

    def vec(self, word: str) -> np.ndarray:
        return self.unit[self.index[word]]

    def nearest(self, query: np.ndarray, k: int = 5, exclude=(), among: np.ndarray | None = None) -> list[tuple[str, float]]:
        """Nearest words by cosine similarity in the full space (not a 2-D projection)."""
        sims = self.unit @ (query / np.linalg.norm(query))
        order = np.argsort(-sims) if among is None else among[np.argsort(-sims[among])]
        out = []
        for i in order:
            if self.words[i] not in exclude:
                out.append((self.words[i], float(sims[i])))
                if len(out) == k:
                    break
        return out

    def analogy(self, a: str, b: str, c: str, k: int = 3, exclude_inputs: bool = True, among=None):
        """b - a + c: "a is to b as c is to ?"."""
        q = self.vec(b) - self.vec(a) + self.vec(c)
        return self.nearest(q, k, (a, b, c) if exclude_inputs else (), among)


def analogy_accuracy(v: Vectors, pairs: list[tuple[str, str]], among=None) -> tuple[float, float]:
    """For every ordered pair of pairs (a, b), (c, d), take the top answer to b - a + c.

    Returns (exact, kind): the fraction where the answer is exactly d, and the fraction where it is
    at least the right kind of word (any second element of a pair, e.g. any capital).
    """
    pairs = [p for p in pairs if p[0] in v and p[1] in v]
    targets = {b for _, b in pairs}
    exact = kind = total = 0
    for a, b in pairs:
        for c, d in pairs:
            if a == c:
                continue
            answer = v.analogy(a, b, c, 1, among=among)[0][0]
            total += 1
            exact += answer == d
            kind += answer in targets
    return exact / total, kind / total


def load_fasttext(path, limit: int = 200_000) -> Vectors:
    words, vecs = [], []
    with open(path, encoding="utf-8") as f:
        next(f)
        for i, line in enumerate(f):
            if i >= limit:
                break
            parts = line.rstrip().split(" ")
            words.append(parts[0])
            vecs.append(np.asarray(parts[1:], dtype=np.float32))
    return Vectors(words, np.stack(vecs))
