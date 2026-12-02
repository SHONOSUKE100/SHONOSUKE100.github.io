"""Toy page version store: count encoded bytes and replay work, not wall-clock I/O.
Run: python3 experiments/lakebase-pageserver/pageserver.py (from any working directory).
Standard library only; --plot requires matplotlib.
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
IMAGES = Path(__file__).resolve().parents[2] / 'public/images/writings/lakebase-storage'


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


def plot(rows: list[dict]) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,
                         'axes.spines.right':False,'figure.facecolor':'white','axes.facecolor':'white'})
    names = ['Image only','Every 16','Every 64','Every 256','Every 1024','Delta only']
    fig, ax = plt.subplots(figsize=(10,4.8), layout='constrained')
    bars = ax.bar(names,[r['stored_bytes']/2**20 for r in rows],color='#35677d')
    ax.set_yscale('log'); ax.set_ylim(.045,65)
    ax.set_ylabel('Retained encoded data (MiB, log scale)')
    ax.set_title('More page images require more storage',loc='left',weight='bold',pad=14)
    ax.grid(axis='y',alpha=.22,which='both'); ax.set_axisbelow(True)
    for bar,r in zip(bars,rows):
        ax.annotate(f"{r['stored_bytes']/2**20:.2f}",(bar.get_x()+bar.get_width()/2,bar.get_height()),
                    xytext=(0,5),textcoords='offset points',ha='center',fontsize=10)
    fig.savefig(IMAGES/'storage-cost.png',dpi=170); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10,4.8), layout='constrained')
    x=range(len(rows))
    ax.bar([v-.18 for v in x],[r['mean_redo'] for r in rows],width=.36,label='Mean',color='#35677d')
    ax.bar([v+.18 for v in x],[r['p99_redo'] for r in rows],width=.36,label='p99',color='#d28c39')
    ax.set_yscale('symlog',linthresh=1); ax.set_ylim(0,7000)
    ax.set_xticks(list(x),names); ax.set_ylabel('Replay records per historical read (symlog)')
    ax.set_title('More page images shorten replay chains',loc='left',weight='bold',pad=14)
    ax.grid(axis='y',alpha=.22); ax.set_axisbelow(True); ax.legend(frameon=False,loc='upper left')
    for i,r in enumerate(rows):
        ax.annotate(str(r['p99_redo']),(i+.18,r['p99_redo']),xytext=(0,5),textcoords='offset points',ha='center',fontsize=9)
    fig.savefig(IMAGES/'replay-cost.png',dpi=170); plt.close(fig)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plot',action='store_true')
    args=parser.parse_args()
    rows=run()
    with (HERE/'results.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print('All historical reads and boundary assertions passed.')
    for r in rows:
        print(r)
    if args.plot:
        plot(rows)

if __name__ == '__main__':
    main()
