"""Experiment 6: train Sender and Receiver together, only on whether the Receiver picks the right object.

Run: python run.py   (writes results/06_emergent_communication.json)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.style import seed_everything, write_json  # noqa: E402

from analysis import position_attribute_mi, topographic_similarity  # noqa: E402
from game import OBJECTS, Receiver, Sender, one_hot, sample_round, split  # noqa: E402

SEEDS = [0, 1, 2, 3, 4]
SETTINGS = {"v8_l3": (8, 3), "v4_l2": (4, 2), "v8_l1": (8, 1), "v48_l1": (48, 1)}
CONFIG = {"steps": 15000, "batch": 128, "candidates": 5, "lr": 1e-3, "tau": 1.0, "held_out_objects": 8}


def messages_for(sender: Sender, objs: np.ndarray) -> np.ndarray:
    sender.eval()
    with torch.no_grad():
        m = sender(one_hot(objs)).argmax(-1).numpy()
    sender.train()
    return m


def accuracy(sender, receiver, targets, distractors, rng, rounds: int = 20) -> float:
    sender.eval()
    receiver.eval()
    hits = total = 0
    with torch.no_grad():
        for _ in range(rounds):
            x, cands, ans = sample_round(targets, distractors, 200, CONFIG["candidates"], rng)
            hits += (receiver(sender(x), cands).argmax(1) == ans).sum().item()
            total += len(ans)
    sender.train()
    receiver.train()
    return hits / total


def train_pair(vocab: int, length: int, seed: int, record: bool = False):
    seed_everything(seed)
    rng = np.random.default_rng(seed)
    train_ids, test_ids = split(seed, CONFIG["held_out_objects"])
    all_ids = np.arange(len(OBJECTS))
    objs = np.array(OBJECTS)
    sender, receiver = Sender(vocab, length), Receiver(vocab, length)
    opt = torch.optim.Adam(list(sender.parameters()) + list(receiver.parameters()), lr=CONFIG["lr"])
    log = {"before": accuracy(sender, receiver, train_ids, train_ids, rng), "curve": [], "message_snapshots": []}
    for step in range(CONFIG["steps"] + 1):
        if record and step in (0, 250, 500, 1000, 2000, 4000, 8000, 15000):
            log["message_snapshots"].append({"step": step, "messages": messages_for(sender, objs).tolist()})
        if step % 500 == 0:
            log["curve"].append([step, accuracy(sender, receiver, train_ids, train_ids, rng, 5)])
        if step == CONFIG["steps"]:
            break
        x, cands, ans = sample_round(train_ids, train_ids, CONFIG["batch"], CONFIG["candidates"], rng)
        loss = nn.functional.cross_entropy(receiver(sender(x, CONFIG["tau"]), cands), ans)
        opt.zero_grad()
        loss.backward()
        opt.step()
    msgs = messages_for(sender, objs)
    return {
        "before": log["before"],
        "train_acc": accuracy(sender, receiver, train_ids, train_ids, rng),
        "held_out_acc": accuracy(sender, receiver, test_ids, all_ids, rng),  # never-seen objects as targets
        "unique_messages": len({tuple(m) for m in msgs}),
        "topsim": topographic_similarity(msgs, objs),
        "mi": position_attribute_mi(msgs, objs).round(3).tolist(),
        "messages": msgs.tolist(),
        "held_out": test_ids.tolist(),
        "curve": log["curve"],
        "snapshots": log["message_snapshots"],
    }


def main() -> None:
    torch.set_num_threads(4)
    result = {"config": CONFIG, "settings": SETTINGS, "seeds": SEEDS, "runs": {}}
    for name, (vocab, length) in SETTINGS.items():
        runs = []
        for seed in SEEDS:
            r = train_pair(vocab, length, seed, record=(name == "v8_l3"))
            if name != "v8_l3" or seed != 0:
                r.pop("snapshots")
            runs.append(r)
            print(f"{name} seed {seed}: before {r['before']:.2f} train {r['train_acc']:.3f} held-out {r['held_out_acc']:.3f} "
                  f"unique {r['unique_messages']} topsim {r['topsim']:.2f}", flush=True)
        result["runs"][name] = runs
    write_json("06_emergent_communication.json", result)


if __name__ == "__main__":
    main()
