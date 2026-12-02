"""Generate the article's figures as SVG, in Japanese and English.

Run: python3 experiments/lakebase-pageserver/figures.py (standard library only).
The charts read results.csv, so run pageserver.py first if you change the experiment.
"""
from __future__ import annotations

import csv
import math
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(__file__).resolve().parents[2] / "public/images/writings/lakebase-storage"

BG = "#F4F6F8"
INK = "#26323D"
SUB = "#52606D"
LINE = "#94A3B8"
TEAL, TEAL_BG = "#0F766E", "#E6F2F1"      # compute, images
AMBER, AMBER_BG = "#B45309", "#FEF3C7"    # WAL, deltas, write path
BLUE, BLUE_BG = "#1D4E89", "#E3ECF6"      # storage, read path
FADED = "#CBD5E1"


class Svg:
    def __init__(self, width: int, height: int, title: str, desc: str):
        self.width, self.height = width, height
        self.parts: list[str] = []
        self.head = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">{escape(title)}</title>
  <desc id="desc">{escape(desc)}</desc>
  <defs>
""" + "".join(
            f'    <marker id="arrow-{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{color}"/></marker>\n'
            for name, color in [("ink", INK), ("amber", AMBER), ("blue", BLUE), ("teal", TEAL), ("sub", SUB)]
        ) + f"""  </defs>
  <style>
    text {{ font-family: "Hiragino Sans", "Noto Sans CJK JP", "Noto Sans JP", "Helvetica Neue", Arial, sans-serif; fill: {INK}; }}
    .h {{ font-size: 32px; font-weight: 700; }}
    .b {{ font-size: 30px; font-weight: 700; }}
    .m {{ font-size: 28px; }}
    .s {{ font-size: 24px; fill: {SUB}; }}
    .mono {{ font-family: Menlo, "SFMono-Regular", monospace; font-size: 24px; fill: {SUB}; }}
    .halo {{ paint-order: stroke; stroke: {BG}; stroke-width: 10px; stroke-linejoin: round; }}
  </style>
  <rect width="{width}" height="{height}" fill="{BG}"/>
"""

    def add(self, s: str) -> None:
        self.parts.append("  " + s)

    def text(self, x, y, s, cls="m", anchor="start", color=None, halo=False, weight=None):
        style = f' style="fill:{color}"' if color else ""
        klass = cls + (" halo" if halo else "")
        w = f' font-weight="{weight}"' if weight else ""
        self.add(f'<text x="{x}" y="{y}" class="{klass}" text-anchor="{anchor}"{style}{w}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill, stroke, rx=14, sw=2.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def box(self, x, y, w, h, title, sub=None, color=TEAL, fill=TEAL_BG, faded=False):
        if faded:
            color, fill = FADED, "#FFFFFF"
        self.rect(x, y, w, h, fill, color)
        cx = x + w / 2
        tcolor = "#94A3B8" if faded else None
        if sub:
            self.text(cx, y + h / 2 - 6, title, "b", "middle", tcolor)
            self.text(cx, y + h / 2 + 30, sub, "s", "middle", tcolor)
        else:
            self.text(cx, y + h / 2 + 10, title, "b", "middle", tcolor)

    def arrow(self, x1, y1, x2, y2, color=INK, marker="ink", width=3, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" marker-end="url(#arrow-{marker})"{d}/>')

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.head + "\n".join(self.parts) + "\n</svg>\n", encoding="utf-8")


T = {
    "ja": {
        "replicas": ("Read Replica を増やすときに複製されるもの", "従来の物理レプリケーションでは Replica ごとに 1 TB のデータファイルが必要になる。共有ストレージ型では 3 台の Compute が 1 TB のストレージを共有する。",
                     "従来の物理レプリケーション", "共有ストレージ（Lakebase）", "データファイル", "共有ストレージ", "データ：合計 3 TB", "データ：1 TB を共有"),
        "arch": ("Lakebase の読み書きの経路", "Compute は WAL を Safekeeper に送り、過半数の応答でコミットが完了する。Pageserver は WAL を受け取り、Compute の GetPage 要求にページを返す。Layer はオブジェクトストレージに非同期でアップロードされる。",
                 "SQL の実行・Shared Buffers・LFC", "WAL を複数台で保存", "WAL からページを組み立てる", "オブジェクトストレージ", "変更しない Layer ファイルを長期保存",
                 "① WAL を送る", "② 過半数が応答", "③ WAL を転送", "GetPage@LSN", "8 KB のページ", "非同期で保存", "手元にない Layer を取得", "書き込みの経路", "読み込みの経路"),
        "recon": ("Image を基点に、必要な Delta だけを適用する", "Page A の履歴は LSN 100 の Image、110・130・160 の Delta、140 の Image からなる。LSN 170 のページは、140 の Image に 160 の Delta を適用して組み立てる。",
                  "Page A の履歴", "GetPage(A, LSN 170)", "使わない", "使う", "Image", "Delta", "ページ"),
        "compaction": ("Compaction で Delta Layer をキー範囲ごとに分け直す", "Compaction 前は LSN 範囲ごとのファイルが 3 つあり、どれも Page A を含む。Compaction 後はキー範囲ごとのファイルになり、Page A を探すファイルは 1 つになる。",
                       "Compaction 前：LSN 順のファイル", "Compaction 後：キー範囲ごとのファイル", "Page A を探すファイル：3 つ", "Page A を探すファイル：1 つ", "1 つのファイル"),
        "cache": ("ページが見つかるまでの階層", "Compute の Shared Buffers、LFC、Pageserver の NVMe、オブジェクトストレージの順に探し、見つからなければ次の階層に進む。",
                  [("Shared Buffers", "Compute のメモリ・組み立て済みのページ"), ("Local File Cache（LFC）", "Compute のローカル NVMe・組み立て済みのページ"),
                   ("Pageserver", "NVMe 上の Layer からページを組み立てる"), ("オブジェクトストレージ", "Layer ファイルを長期保存")],
                  "なければ次へ", "速い", "遅い"),
        "labels": ["Image only", "16 更新ごと", "64 更新ごと", "256 更新ごと", "1024 更新ごと", "Delta only"],
        "storage": ("方式ごとの保存量", "Image only は約 32 MiB、64 更新ごとに Image を作ると約 0.59 MiB、Delta only は約 0.09 MiB。横軸は対数。", "保存量（MiB、対数目盛）"),
        "neon": ("Neon で image_creation_threshold を変えた結果", "threshold が 1 と 3 では偏った読み込みでも Delta の適用は平均 0 件だった。10 と 1000 では平均 57 件と 36 件になった。Image の保存量は threshold 1 で 51.8 MiB、3 で 22.8 MiB、10 と 1000 で 3.8 MiB。",
                 "Delta 適用数（平均）", "偏った読み込みでの GetPage 1回あたり", "Image の保存量（MiB）", "Delta は全条件で約 300 MiB", "初期値"),
        "replay": ("読み出し1回あたりの Redo 数", "Image を作る間隔が長いほど、読み出しで適用する Delta が増える。Delta only は平均約 2,077 件、p99 は 4,051 件。横軸は対数。", "Redo 数（対数目盛）", "平均", "p99"),
    },
    "en": {
        "replicas": ("What gets copied when you add read replicas", "With traditional physical replication, each replica needs its own 1 TB of data files. With shared storage, three computes share 1 TB of storage.",
                     "Traditional physical replication", "Shared storage (Lakebase)", "data files", "shared storage", "Data: 3 TB in total", "Data: 1 TB, shared"),
        "arch": ("Lakebase read and write paths", "Compute sends WAL to the Safekeepers and a commit completes once a majority acknowledges it. The Pageserver receives the WAL and returns pages for compute's GetPage requests. Layers are uploaded to object storage asynchronously.",
                 "SQL · Shared Buffers · LFC", "Store WAL on several nodes", "Assemble pages from WAL", "Object storage", "Immutable layer files, long-term",
                 "① Send WAL", "② Majority acks", "③ Stream WAL", "GetPage@LSN", "8 KB page", "Upload async", "Fetch missing layers", "Write path", "Read path"),
        "recon": ("Start from an image and apply only the deltas you need", "Page A's history has an image at LSN 100, deltas at 110, 130, and 160, and an image at 140. The page at LSN 170 is built by applying the delta at 160 to the image at 140.",
                  "History of page A", "GetPage(A, LSN 170)", "Not needed", "Used", "Image", "Delta", "Page"),
        "compaction": ("Compaction splits delta layers by key range", "Before compaction there are three files by LSN range, and every one contains page A. After compaction the files are split by key range, so only one file needs to be searched for page A.",
                       "Before: files in LSN order", "After: files by key range", "Files to search for page A: 3", "Files to search for page A: 1", "one file"),
        "cache": ("Where a page is found", "A read checks compute's Shared Buffers, the LFC, the Pageserver's NVMe, and object storage in that order, moving on when the page isn't found.",
                  [("Shared Buffers", "Compute memory · materialized pages"), ("Local File Cache (LFC)", "Compute local NVMe · materialized pages"),
                   ("Pageserver", "Assembles pages from layers on NVMe"), ("Object storage", "Long-term storage of layer files")],
                  "Miss: go to the next level", "Fast", "Slow"),
        "labels": ["Image only", "Every 16 updates", "Every 64 updates", "Every 256 updates", "Every 1024 updates", "Delta only"],
        "storage": ("Storage by strategy", "Image only needs about 32 MiB, an image every 64 updates about 0.59 MiB, and Delta only about 0.09 MiB. The horizontal axis is logarithmic.", "Storage (MiB, log scale)"),
        "neon": ("Results of changing image_creation_threshold in Neon", "With thresholds 1 and 3, skewed reads applied 0 deltas on average. With 10 and 1000 they applied 57 and 36. Image storage was 51.8 MiB at threshold 1, 22.8 MiB at 3, and 3.8 MiB at 10 and 1000.",
                 "Deltas applied (mean)", "per GetPage, skewed reads", "Image storage (MiB)", "Deltas are about 300 MiB in every case", "default"),
        "replay": ("Redo per read", "The longer the image interval, the more deltas a read must apply. Delta only averages about 2,077 with a p99 of 4,051. The horizontal axis is logarithmic.", "Redo records (log scale)", "Mean", "p99"),
    },
}


def replicas(t, path):
    title, desc, left, right, files, shared, sum_l, sum_r = t
    s = Svg(1600, 700, title, desc)
    for px, heading in [(40, left), (820, right)]:
        s.rect(px, 40, 740, 620, "#FFFFFF", LINE, rx=20, sw=2)
        s.text(px + 370, 104, heading, "h", "middle")
    names = ["Primary", "Replica 1", "Replica 2"]
    for i, name in enumerate(names):
        x = 75 + i * 230
        s.box(x, 160, 210, 100, name)
        s.arrow(x + 105, 262, x + 105, 352)
        s.box(x, 360, 210, 130, "1 TB", files, BLUE, BLUE_BG)
        x2 = 855 + i * 230
        s.box(x2, 160, 210, 100, name)
        s.arrow(x2 + 105, 262, x2 + 105, 352)
    s.box(855, 360, 670, 130, "1 TB", shared, BLUE, BLUE_BG)
    s.text(410, 590, sum_l, "h", "middle", AMBER)
    s.text(1190, 590, sum_r, "h", "middle", TEAL)
    s.save(path)


def architecture(t, path):
    (title, desc, compute_sub, sk_sub, ps_sub, obj, obj_sub, wal, ack, stream, getpage, page, upload, fetch, wpath, rpath) = t
    s = Svg(1600, 900, title, desc)
    s.box(500, 50, 600, 140, "Compute (Postgres)", compute_sub)
    s.box(60, 380, 480, 140, "Safekeepers", sk_sub, AMBER, AMBER_BG)
    s.box(1060, 380, 480, 140, "Pageserver", ps_sub, BLUE, BLUE_BG)
    s.box(500, 690, 600, 140, obj, obj_sub, BLUE, BLUE_BG)
    # write path
    s.arrow(560, 192, 300, 374, AMBER, "amber", 4)
    s.text(395, 268, wal, "m", "end", AMBER, True, 700)
    s.arrow(370, 378, 630, 196, AMBER, "amber", 4, "10 8")
    s.text(530, 318, ack, "m", "start", AMBER, True, 700)
    s.arrow(542, 450, 1054, 450, AMBER, "amber", 4)
    s.text(800, 432, stream, "m", "middle", AMBER, True, 700)
    # read path
    s.arrow(1040, 192, 1300, 374, BLUE, "blue", 4)
    s.text(1205, 268, getpage, "m", "start", BLUE, True, 700)
    s.arrow(1230, 378, 970, 196, BLUE, "blue", 4, "10 8")
    s.text(1070, 318, page, "m", "end", BLUE, True, 700)
    s.arrow(1230, 522, 1010, 684, SUB, "sub", 3, "10 8")
    s.text(1080, 600, upload, "s", "end", None, True)
    s.arrow(1080, 688, 1300, 526, BLUE, "blue", 4)
    s.text(1215, 640, fetch, "m", "start", BLUE, True, 700)
    # legend
    s.add(f'<line x1="60" y1="760" x2="130" y2="760" stroke="{AMBER}" stroke-width="5"/>')
    s.text(145, 769, wpath, "s")
    s.add(f'<line x1="60" y1="810" x2="130" y2="810" stroke="{BLUE}" stroke-width="5"/>')
    s.text(145, 819, rpath, "s")
    s.save(path)


def reconstruction(t, path):
    title, desc, history, getpage, unused, used, image, delta, page = t
    s = Svg(1600, 690, title, desc)
    s.text(60, 80, history, "h")
    events = [(100, image, "1000"), (110, delta, "+500"), (130, delta, "+300"), (140, image, "1800"), (160, delta, "+200")]
    for i, (lsn, kind, value) in enumerate(events):
        x = 60 + i * 300
        faded = i < 3
        color, fill = (TEAL, TEAL_BG) if kind == image else (AMBER, AMBER_BG)
        s.text(x + 120, 140, f"LSN {lsn}", "mono", "middle")
        s.box(x, 160, 240, 120, kind, value, color, fill, faded)
        if i < 4:
            s.arrow(x + 244, 220, x + 296, 220, FADED if i < 2 else LINE, "sub", 2.5)
    # brackets
    for x1, x2, label, color in [(60, 840, unused, "#94A3B8"), (960, 1500, used, TEAL)]:
        s.add(f'<path d="M{x1} 300 V316 H{x2} V300" fill="none" stroke="{color}" stroke-width="3"/>')
        s.text((x1 + x2) / 2, 356, label, "b", "middle", color)
    s.text(60, 460, getpage, "h")
    steps = [(f"{image} @ 140", "1800", TEAL, TEAL_BG), (f"{delta} @ 160", "+200", AMBER, AMBER_BG), (f"{page} @ 170", "2000", BLUE, BLUE_BG)]
    for i, (label, value, color, fill) in enumerate(steps):
        x = 60 + i * 520
        s.box(x, 500, 400, 140, label, value, color, fill)
        if i < 2:
            s.text(x + 460, 590, "+" if i == 0 else "=", "h", "middle")
    s.save(path)


def compaction(t, path):
    title, desc, before, after, n_before, n_after, one_file = t
    s = Svg(1600, 760, title, desc)
    cols = ["Page A", "Page B", "Page C"]
    rows = ["LSN 301–400", "LSN 201–300", "LSN 101–200"]
    for side, ox in enumerate([60, 900]):
        s.text(ox + 320, 70, before if side == 0 else after, "h", "middle")
        for j, name in enumerate(cols):
            s.text(ox + 230 + j * 150 + 65, 140, name, "m", "middle", TEAL if j == 0 else SUB, weight=700 if j == 0 else None)
        for i, label in enumerate(rows):
            y = 170 + i * 130
            s.text(ox + 205, y + 62, label, "mono", "end")
            for j in range(3):
                fill = TEAL_BG if j == 0 else "#FFFFFF"
                stroke = TEAL if j == 0 else FADED
                s.rect(ox + 230 + j * 150, y + 12, 130, 86, fill, stroke, rx=8, sw=2)
        # file outlines
        if side == 0:
            for i in range(3):
                s.rect(ox + 218, 170 + i * 130, 474, 110, "none", AMBER, rx=12, sw=4)
        else:
            for j in range(3):
                s.rect(ox + 222 + j * 150, 170, 146, 370, "none", AMBER, rx=12, sw=4)
        s.text(ox + 455, 620, n_before if side == 0 else n_after, "b", "middle", AMBER)
    s.arrow(770, 365, 880, 365, INK, "ink", 4)
    s.add(f'<rect x="60" y="680" width="44" height="28" rx="6" fill="none" stroke="{AMBER}" stroke-width="4"/>')
    s.text(118, 704, f"= {one_file}", "s")
    s.save(path)


def cache_hierarchy(t, path):
    title, desc, levels, miss, fast, slow = t
    s = Svg(1600, 840, title, desc)
    colors = [(TEAL, TEAL_BG), (TEAL, TEAL_BG), (BLUE, BLUE_BG), (AMBER, AMBER_BG)]
    for i, ((name, sub), (color, fill)) in enumerate(zip(levels, colors)):
        y = 50 + i * 195
        s.box(260, y, 1280, 130, name, sub, color, fill)
        if i < 3:
            s.arrow(900, y + 134, 900, y + 188, SUB, "sub", 3)
            s.text(930, y + 172, miss, "s")
    s.add(f'<defs><linearGradient id="speed" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{TEAL}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient></defs>')
    s.add('<rect x="150" y="60" width="14" height="690" rx="7" fill="url(#speed)"/>')
    s.text(157, 40, fast, "b", "middle", TEAL)
    s.text(157, 800, slow, "b", "middle", AMBER)
    s.save(path)


def log_x(value, lo, hi, x0, x1):
    return x0 + (math.log10(value) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (x1 - x0)


def axis(s, lo, hi, x0, x1, y_top, y_bottom, ticks, fmt, label):
    for tick in ticks:
        x = log_x(tick, lo, hi, x0, x1)
        s.add(f'<line x1="{x:.1f}" y1="{y_top}" x2="{x:.1f}" y2="{y_bottom}" stroke="#DDE3EA" stroke-width="2"/>')
        s.text(round(x, 1), y_bottom + 36, fmt(tick), "s", "middle")
    s.text((x0 + x1) / 2, y_bottom + 80, label, "s", "middle")


def load_rows():
    with (HERE / "results.csv").open() as f:
        return list(csv.DictReader(f))


def storage_chart(t, labels, rows, path):
    title, desc, xlabel = t
    s = Svg(1600, 760, title, desc)
    x0, x1, lo, hi = 420, 1420, 0.05, 50
    axis(s, lo, hi, x0, x1, 40, 620, [0.1, 1, 10], lambda v: f"{v:g}", xlabel)
    for i, (label, row) in enumerate(zip(labels, rows)):
        y = 60 + i * 92
        mib = int(row["stored_bytes"]) / 2**20
        highlight = label in (labels[2],)
        color = TEAL if highlight else BLUE
        s.text(x0 - 24, y + 44, label, "m", "end", weight=700 if highlight else None)
        s.rect(x0, y + 10, log_x(mib, lo, hi, x0, x1) - x0, 52, color, color, rx=4, sw=0)
        s.text(round(log_x(mib, lo, hi, x0, x1) + 14, 1), y + 46, f"{mib:.2f} MiB", "m", weight=700)
    s.save(path)


def replay_chart(t, labels, rows, path):
    title, desc, xlabel, mean_label, p99_label = t
    s = Svg(1600, 820, title, desc)
    x0, x1, lo, hi = 420, 1400, 1, 10000
    axis(s, lo, hi, x0, x1, 90, 680, [1, 10, 100, 1000, 10000], lambda v: f"{v:,}", xlabel)
    for k, (name, color) in enumerate([(mean_label, TEAL), (p99_label, AMBER)]):
        s.rect(x0 + k * 200, 26, 36, 28, color, color, rx=4, sw=0)
        s.text(x0 + 50 + k * 200, 50, name, "m")
    for i, (label, row) in enumerate(zip(labels, rows)):
        y = 110 + i * 92
        s.text(x0 - 24, y + 48, label, "m", "end")
        for k, (key, color) in enumerate([("mean_redo", TEAL), ("p99_redo", AMBER)]):
            v = float(row[key])
            by = y + 12 + k * 36
            if v < lo:
                s.text(x0 + 10, by + 27, "0", "m", weight=700)
                continue
            w = log_x(v, lo, hi, x0, x1) - x0
            s.rect(x0, by, max(w, 4), 30, color, color, rx=3, sw=0)
            s.text(round(x0 + w + 12, 1), by + 27, f"{v:,.0f}" if v >= 10 else f"{v:.1f}", "m", weight=700)
    s.save(path)


def neon_chart(t, path):
    title, desc, left, left_sub, right, right_sub, default = t
    with (HERE.parent / "lakebase-neon/results.csv").open() as f:
        rows = list(csv.DictReader(f))
    thresholds = [r["threshold"] for r in rows if r["read"] == "zipf"]
    deltas = {r["threshold"]: float(r["deltas_mean"]) for r in rows if r["read"] == "zipf"}
    images = {r["threshold"]: float(r["image_mib"]) for r in rows if r["read"] == "zipf"}
    s = Svg(1600, 640, title, desc)
    panels = [(330, 880, left, left_sub, deltas, 60, AMBER, "{:.1f}"), (1010, 1500, right, right_sub, images, 60, TEAL, "{:.1f}")]
    for x0, x1, heading, sub, values, vmax, color, fmt in panels:
        s.text(x0, 60, heading, "b")
        s.text(x0, 100, sub, "s")
        for tick in range(0, vmax + 1, 20):
            x = x0 + tick / vmax * (x1 - x0)
            s.add(f'<line x1="{x:.1f}" y1="130" x2="{x:.1f}" y2="560" stroke="#DDE3EA" stroke-width="2"/>')
            s.text(round(x, 1), 600, str(tick), "s", "middle")
        for i, th in enumerate(thresholds):
            y = 150 + i * 105
            v = values[th]
            w = v / vmax * (x1 - x0)
            if w > 0:
                s.rect(x0, y, w, 64, color, color, rx=4, sw=0)
            s.text(round(x0 + w + 14, 1), y + 44, fmt.format(v), "m", weight=700)
    for i, th in enumerate(thresholds):
        y = 150 + i * 105
        s.text(60, y + 44, f"threshold = {th}", "m", weight=700 if th == "3" else None)
        if th == "3":
            s.text(60, y + 80, f"（{default}）" if "初期値" in default else f"({default})", "s")
    s.save(path)


def main() -> None:
    rows = load_rows()
    for lang, t in T.items():
        out = OUT if lang == "ja" else OUT / "en"
        replicas(t["replicas"], out / "replicas.svg")
        architecture(t["arch"], out / "architecture.svg")
        reconstruction(t["recon"], out / "reconstruction.svg")
        compaction(t["compaction"], out / "compaction.svg")
        cache_hierarchy(t["cache"], out / "cache-hierarchy.svg")
        storage_chart(t["storage"], t["labels"], rows, out / "storage-cost.svg")
        replay_chart(t["replay"], t["labels"], rows, out / "replay-cost.svg")
        neon_chart(t["neon"], out / "neon-threshold.svg")
    print("wrote figures to", OUT)


if __name__ == "__main__":
    main()
