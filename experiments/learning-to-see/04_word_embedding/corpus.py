"""A small made-up corpus. Words are never defined; they only appear in sentences.

The templates put words into contexts the way real text does: a capital appears with its
country, a plural appears after "two", a past-tense verb appears after "yesterday". Whether
the vectors pick up those relationships is what the experiment checks.
"""
from __future__ import annotations

import numpy as np

ANIMALS = ["cat", "dog", "horse", "cow", "sheep", "lion", "tiger", "bear", "rabbit", "fox"]
FOODS = ["bread", "rice", "apple", "cheese", "fish", "soup", "noodles", "cake"]
CAPITALS = [("japan", "tokyo"), ("france", "paris"), ("italy", "rome"), ("germany", "berlin"), ("spain", "madrid"),
            ("egypt", "cairo"), ("china", "beijing"), ("kenya", "nairobi"), ("peru", "lima"), ("canada", "ottawa"),
            ("india", "delhi"), ("brazil", "brasilia")]
JOBS = [("doctor", "hospital"), ("teacher", "school"), ("farmer", "farm"), ("chef", "kitchen"), ("pilot", "airport"),
        ("librarian", "library")]
VERBS = [("eat", "ate"), ("run", "ran"), ("walk", "walked"), ("see", "saw"), ("go", "went"), ("sing", "sang"),
         ("swim", "swam"), ("write", "wrote")]
HABITATS = ["forest", "field", "barn", "meadow"]


def sentence(rng: np.random.Generator) -> list[str]:
    pick = lambda xs: xs[rng.integers(len(xs))]  # noqa: E731
    kind = rng.integers(6)
    if kind == 0:
        a = pick(ANIMALS)
        return pick([["the", a, "sleeps", "in", "the", pick(HABITATS)], ["one", a, "eats", pick(FOODS)],
                     ["a", a, "runs", "across", "the", pick(HABITATS)]])
    if kind == 1:
        a = pick(ANIMALS) + "s"
        return pick([["two", a, "sleep", "in", "the", pick(HABITATS)], ["many", a, "eat", pick(FOODS)],
                     ["the", a, "run", "across", "the", pick(HABITATS)]])
    if kind == 2:
        country, city = CAPITALS[rng.integers(len(CAPITALS))]
        return pick([[city, "is", "the", "capital", "of", country], ["she", "flew", "to", city, "in", country],
                     ["the", "government", "of", country, "meets", "in", city], [country, "is", "a", "large", "country"],
                     [city, "is", "a", "busy", "city"], ["people", "in", country, "visit", city]])
    if kind == 3:
        job, place = JOBS[rng.integers(len(JOBS))]
        return pick([["the", job, "works", "at", "the", place], ["a", job, "walks", "to", "the", place],
                     ["every", job, "needs", "a", place]])
    if kind == 4:
        present, past = VERBS[rng.integers(len(VERBS))]
        return pick([["today", "we", present], ["yesterday", "we", past], ["tomorrow", "they", "will", present],
                     ["last", "week", "they", past]])
    return ["we", "like", pick(FOODS), "and", pick(FOODS)]


def make_corpus(n: int, seed: int) -> list[list[str]]:
    rng = np.random.default_rng(seed)
    return [sentence(rng) for _ in range(n)]


def analogy_sets() -> dict[str, list[tuple[str, str]]]:
    return {"capital": [(c, k) for c, k in CAPITALS], "plural": [(a, a + "s") for a in ANIMALS],
            "past": VERBS, "workplace": JOBS}


CATEGORIES = {"animal": ANIMALS, "food": FOODS, "country": [c for c, _ in CAPITALS], "city": [k for _, k in CAPITALS],
              "job": [j for j, _ in JOBS], "verb": [v for v, _ in VERBS]}
