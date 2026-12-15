"""Coin experiments for "情報はどこまで小さくできるのか".

Run: python3 experiments/how-small-can-information-become/simulate.py (standard library only).

1. Flip a coin that lands heads with probability 0.9, 1,000 times, and repeat that 10,000 times.
   For every run, compute the ideal code length -log2 Q(sequence) under three models Q
   (heads 0.9, 0.7, 0.5) and divide by the number of flips.
2. Compute exactly (no sampling) how the 2^1000 possible sequences and their probability
   are spread over the number of heads, for the typical-set figure.

Writes results.csv (per-model summary of the simulation) and typical.csv (exact values per
number of heads). The seed is fixed, so every run gives the same numbers.
"""
from __future__ import annotations

import csv
import math
import random
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261215
P_HEADS = 0.9
N_FLIPS = 1000
N_RUNS = 10_000
MODELS = [0.9, 0.7, 0.5]


def entropy(p: float) -> float:
    return -sum(x * math.log2(x) for x in (p, 1 - p) if x > 0)


def cross_entropy(p: float, q: float) -> float:
    return -(p * math.log2(q) + (1 - p) * math.log2(1 - q))


def simulate() -> list[dict]:
    rng = random.Random(SEED)
    heads = [sum(rng.random() < P_HEADS for _ in range(N_FLIPS)) for _ in range(N_RUNS)]
    rows = []
    for q in MODELS:
        # Ideal code length of one run under model q, in bits per flip.
        per_flip = [-(k * math.log2(q) + (N_FLIPS - k) * math.log2(1 - q)) / N_FLIPS for k in heads]
        rows.append({
            "model_q_heads": q,
            "theory_bits_per_flip": round(cross_entropy(P_HEADS, q), 4),
            "mean_bits_per_flip": round(statistics.fmean(per_flip), 4),
            "min_bits_per_flip": round(min(per_flip), 4),
            "max_bits_per_flip": round(max(per_flip), 4),
        })
    band = sum(870 <= k <= 930 for k in heads) / N_RUNS
    rows.append({"model_q_heads": "runs with 870-930 heads", "mean_bits_per_flip": round(band, 4)})
    rows.append({"model_q_heads": "mean heads", "mean_bits_per_flip": round(statistics.fmean(heads), 2)})
    rows.append({"model_q_heads": "min heads", "mean_bits_per_flip": min(heads)})
    rows.append({"model_q_heads": "max heads", "mean_bits_per_flip": max(heads)})
    return rows


def typical() -> list[dict]:
    """For each number of heads k: log2 of how many sequences have k heads, and their total probability."""
    rows = []
    for k in range(N_FLIPS + 1):
        log2_count = (math.lgamma(N_FLIPS + 1) - math.lgamma(k + 1) - math.lgamma(N_FLIPS - k + 1)) / math.log(2)
        log2_each = k * math.log2(P_HEADS) + (N_FLIPS - k) * math.log2(1 - P_HEADS)
        rows.append({"heads": k, "log2_count": log2_count, "log2_prob_each": log2_each, "prob_total": 2 ** (log2_count + log2_each)})
    return rows


def main() -> None:
    sim = simulate()
    with (HERE / "results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["model_q_heads", "theory_bits_per_flip", "mean_bits_per_flip", "min_bits_per_flip", "max_bits_per_flip"])
        w.writeheader()
        w.writerows(sim)
    typ = typical()
    with (HERE / "typical.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["heads", "log2_count", "log2_prob_each", "prob_total"])
        w.writeheader()
        for r in typ:
            w.writerow({"heads": r["heads"], "log2_count": f'{r["log2_count"]:.4f}', "log2_prob_each": f'{r["log2_prob_each"]:.4f}', "prob_total": f'{r["prob_total"]:.6e}'})

    band = [r for r in typ if 870 <= r["heads"] <= 930]
    mass = sum(r["prob_total"] for r in band)
    log2_band_count = math.log2(sum(2 ** (r["log2_count"] - 400) for r in band)) + 400
    print(f"H(0.9) = {entropy(P_HEADS):.4f} bits;  n H = {N_FLIPS * entropy(P_HEADS):.1f}")
    print(f"870-930 heads: probability {mass:.4f}, about 2^{log2_band_count:.1f} sequences out of 2^{N_FLIPS}")
    print(f"all heads: probability 2^{typ[N_FLIPS]['log2_prob_each']:.1f}; a sequence with 900 heads: 2^{typ[900]['log2_prob_each']:.1f}")
    for r in sim:
        print(r)


if __name__ == "__main__":
    main()
