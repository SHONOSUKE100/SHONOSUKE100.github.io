"""Toy page version store: count encoded bytes and replay work, not wall-clock I/O.
Run: python3 experiments/lakebase-pageserver/pageserver.py (from any working directory).
Standard library only. Figures are drawn by figures.py from results.csv.
"""
from __future__ import annotations
import argparse
import csv
import random
import struct
from bisect import bisect_right
from pathlib import Path
from statistics import mean

PAGE_SIZE = 8192
N_UPDATES = 4096
N_READS = 1024
SEED = 20261202
PATCH = struct.Struct('>QI8s')  # synthetic LSN, offset, 8 replacement bytes
IMAGE_HEADER = struct.Struct('>Q')
HERE = Path(__file__).resolve().parent


def redo(page: bytearray, record: bytes) -> None:
    _, offset, value = PATCH.unpack(record)
    page[offset:offset + len(value)] = value


class VersionStore:
    """One page. Immutable byte strings; retained history, no garbage collection."""
    def __init__(self, interval: int | None, full_images_only: bool = False):
        self.interval = interval
        self.full_images_only = full_images_only
        self.current = bytearray(PAGE_SIZE)
        self.images = [IMAGE_HEADER.pack(0) + bytes(self.current)]
        self.image_lsns = [0]
        self.deltas: list[bytes] = []
        self.latest = 0

    def write(self, lsn: int, offset: int, value: bytes) -> None:
        assert lsn == self.latest + 1
        assert 0 <= offset <= PAGE_SIZE - 8 and len(value) == 8
        record = PATCH.pack(lsn, offset, value)
        redo(self.current, record)
        self.latest = lsn
        if not self.full_images_only:
            self.deltas.append(record)
        if self.full_images_only or (self.interval and lsn % self.interval == 0):
            self.images.append(IMAGE_HEADER.pack(lsn) + bytes(self.current))
            self.image_lsns.append(lsn)

    def get_page(self, lsn: int) -> tuple[bytes, int, int]:
        assert 0 <= lsn <= self.latest
        i = bisect_right(self.image_lsns, lsn) - 1
        base = self.image_lsns[i]
        page = bytearray(self.images[i][IMAGE_HEADER.size:])
        # LSNs in this toy are contiguous integers, unlike PostgreSQL byte offsets.
        records = [] if self.full_images_only else self.deltas[base:lsn]
        for record in records:
            redo(page, record)
        return bytes(page), len(records), len(self.images[i]) + sum(map(len, records))

    @property
    def stored_bytes(self) -> int:
        return sum(map(len, self.images)) + sum(map(len, self.deltas))


def percentile(values: list[int], p: float) -> int:
    import math
    return sorted(values)[math.ceil(len(values) * p) - 1]


def run() -> list[dict]:
    rng = random.Random(SEED)
    updates = [(lsn, rng.randrange(PAGE_SIZE // 8)*8, rng.getrandbits(64).to_bytes(8, 'big'))
               for lsn in range(1, N_UPDATES + 1)]
    targets = [rng.randrange(N_UPDATES + 1) for _ in range(N_READS)]
    # Oracle holds all versions, built by direct patching without using VersionStore.redo.
    current = bytearray(PAGE_SIZE)
    expected = [bytes(current)]
    for _, offset, value in updates:
        current[offset:offset+8] = value
        expected.append(bytes(current))
    rows = []
    configs = [('Image only', 1, True), ('Image + Delta / 16', 16, False),
               ('Image + Delta / 64', 64, False), ('Image + Delta / 256', 256, False),
               ('Image + Delta / 1024', 1024, False), ('Delta only', None, False)]
    for name, interval, full in configs:
        store = VersionStore(interval, full)
        for update in updates:
            store.write(*update)
        replay, read_bytes = [], []
        for t in targets:
            page, count, size = store.get_page(t)
            assert page == expected[t], (name, t)
            replay.append(count)
            read_bytes.append(size)
        # Boundary correctness, including the latest and initial versions.
        for t in {0, 1, N_UPDATES-1, N_UPDATES, *store.image_lsns}:
            assert store.get_page(t)[0] == expected[t]
        rows.append(dict(strategy=name, interval=interval or 0, images=len(store.images),
                         deltas=len(store.deltas), stored_bytes=store.stored_bytes,
                         mean_redo=round(mean(replay), 3), p99_redo=percentile(replay,.99),
                         max_redo=max(replay), mean_read_bytes=round(mean(read_bytes), 2)))
    return rows


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    rows=run()
    with (HERE/'results.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print('All historical reads and boundary assertions passed.')
    for r in rows:
        print(r)

if __name__ == '__main__':
    main()
