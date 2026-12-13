"""Generate the figures for "The Art of Finding Information" as SVG, in Japanese and English.

Run: python3 experiments/the-art-of-finding-information/figures.py (standard library only).

Every figure is a schematic, not a measurement. Where a figure shows the result of an
algorithm (which Voronoi cell a point falls in, where a greedy HNSW search ends), the
script computes it instead of placing it by hand, and asserts the property the caption
relies on.
"""
from __future__ import annotations

import math
import random
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "public/images/writings/the-art-of-finding-information"

BG = "#F4F6F8"
INK = "#26323D"
SUB = "#52606D"
LINE = "#94A3B8"
FADED = "#CBD5E1"
WHITE = "#FFFFFF"
TEAL, TEAL_BG = "#0F766E", "#E6F2F1"
AMBER, AMBER_BG = "#B45309", "#FEF3C7"
BLUE, BLUE_BG = "#1D4E89", "#E3ECF6"

FONT = '"Hiragino Sans", "Noto Sans CJK JP", "Noto Sans JP", "Helvetica Neue", Arial, sans-serif'


class Svg:
    def __init__(self, width: int, height: int, title: str, desc: str):
        self.width, self.height = width, height
        self.parts: list[str] = []
        markers = "".join(
            f'    <marker id="arrow-{name}" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="16" markerHeight="16" '
            f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{color}"/></marker>\n'
            for name, color in [("ink", INK), ("amber", AMBER), ("blue", BLUE), ("teal", TEAL), ("sub", SUB)]
        )
        self.head = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">{escape(title)}</title>
  <desc id="desc">{escape(desc)}</desc>
  <defs>
{markers}  </defs>
  <style>
    text {{ font-family: {FONT}; fill: {INK}; }}
    .h {{ font-size: 34px; font-weight: 700; }}
    .b {{ font-size: 30px; font-weight: 700; }}
    .m {{ font-size: 28px; }}
    .c {{ font-size: 26px; }}
    .bm {{ font-size: 28px; font-weight: 700; }}
    .s {{ font-size: 25px; fill: {SUB}; }}
    .mono {{ font-family: Menlo, "SFMono-Regular", Consolas, monospace; font-size: 25px; }}
    .monob {{ font-family: Menlo, "SFMono-Regular", Consolas, monospace; font-size: 27px; font-weight: 700; }}
    .halo {{ paint-order: stroke; stroke: {BG}; stroke-width: 9px; stroke-linejoin: round; }}
    .haloW {{ paint-order: stroke; stroke: {WHITE}; stroke-width: 9px; stroke-linejoin: round; }}
  </style>
  <rect width="{width}" height="{height}" fill="{BG}"/>
"""

    def add(self, s: str) -> None:
        self.parts.append("  " + s)

    def text(self, x, y, s, cls="m", anchor="start", color=None, halo=None):
        style = f' style="fill:{color}"' if color else ""
        klass = cls + (f" {halo}" if halo else "")
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" class="{klass}" text-anchor="{anchor}"{style}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill=WHITE, stroke=INK, rx=12, sw=2.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, color=INK, width=2.5, dash=None, end=None, start=None, cap="butt"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = (f' marker-end="url(#arrow-{end})"' if end else "") + (f' marker-start="url(#arrow-{start})"' if start else "")
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}" stroke-linecap="{cap}"{d}{m}/>')

    def path(self, d, color=INK, width=2.5, dash=None, end=None, fill="none"):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-end="url(#arrow-{end})"' if end else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"{da}{m}/>')

    def circle(self, cx, cy, r, fill=WHITE, stroke=INK, sw=2.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def polygon(self, pts, fill=WHITE, stroke=INK, sw=2.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        self.add(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"{d}/>')

    def star(self, cx, cy, r, fill=AMBER, stroke=INK):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.polygon(pts, fill, stroke, 1.5)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.head + "\n".join(self.parts) + "\n</svg>\n", encoding="utf-8")


def text_width(s: str, size: float, mono: bool = False) -> float:
    return sum(size * (1.0 if ord(c) > 0x2E80 else (0.6 if mono else 0.58)) for c in s)


# --------------------------------------------------------------------------- figure 1

def access_paths(t, path):
    s = Svg(1080, 700, t["title"], t["desc"])
    # The shared collection in the middle.
    s.rect(330, 240, 420, 230, WHITE, LINE, rx=16, sw=2)
    s.text(540, 284, t["collection"], "b", "middle")
    heights = [130, 112, 140, 120, 136, 104, 126]
    palette = [(TEAL, TEAL_BG), (BLUE, BLUE_BG), (AMBER, AMBER_BG)]
    for i, h in enumerate(heights):
        x = 372 + i * 50
        stroke, fill = palette[i % 3]
        s.rect(x, 445 - h, 36, h, fill, stroke, rx=4, sw=2)
        s.line(x + 8, 445 - h + 18, x + 28, 445 - h + 18, stroke, 2)
    boxes = [
        (40, 40, (190, 150), (420, 240)),
        (390, 40, (540, 150), (540, 240)),
        (740, 40, (890, 150), (660, 240)),
        (130, 560, (280, 560), (430, 470)),
        (650, 560, (800, 560), (650, 470)),
    ]
    for (x, y, a, b), (name, sub) in zip(boxes, t["paths"]):
        s.rect(x, y, 300, 110, TEAL_BG, TEAL)
        s.text(x + 150, y + 46, name, "b", "middle")
        s.text(x + 150, y + 84, sub, "s", "middle")
        s.line(*a, *b, INK, 2.5, end="ink")
    s.save(path)


# --------------------------------------------------------------------------- figure 2

def index_and_buffer_pool(t, path):
    s = Svg(1080, 720, t["title"], t["desc"])
    s.rect(40, 60, 180, 100, WHITE, INK)
    s.text(130, 120, t["query"], "b", "middle")
    s.line(220, 110, 296, 110, INK, 3, end="ink")
    s.rect(300, 60, 320, 100, TEAL_BG, TEAL)
    s.text(460, 102, "Index", "b", "middle")
    s.text(460, 138, t["index_sub"], "s", "middle")
    s.line(620, 110, 696, 110, INK, 3, end="ink")
    s.rect(700, 60, 340, 100, BLUE_BG, BLUE, dash="10 6")
    s.text(870, 102, "Page ID 42", "b", "middle")
    s.text(870, 138, t["pid_sub"], "s", "middle")

    s.rect(40, 280, 1000, 200, WHITE, INK, rx=16)
    s.text(70, 334, "Buffer Pool", "b")
    s.text(70, 372, t["bp_sub"], "s")
    frames = [("index", "p.3"), ("index", "p.8"), ("data", "p.42"), ("data", "p.17"), ("free", ""), ("data", "p.5")]
    for i, (kind, label) in enumerate(frames):
        x = 330 + i * 116
        if kind == "index":
            s.rect(x, 330, 100, 100, TEAL_BG, TEAL, rx=8)
        elif kind == "data":
            s.rect(x, 330, 100, 100, BLUE_BG, BLUE, rx=8, dash="10 6")
        else:
            s.rect(x, 330, 100, 100, WHITE, FADED, rx=8)
        s.text(x + 50, 370, t["kinds"][kind], "s", "middle")
        if label:
            s.text(x + 50, 408, label, "mono", "middle")
        if label == "p.42":
            s.rect(x - 6, 324, 112, 112, "none", AMBER, rx=10, sw=4)

    s.line(460, 160, 460, 276, TEAL, 3, dash="9 7", end="teal")
    for i, line in enumerate(t["index_reads"]):
        s.text(440, 208 + i * 34, line, "s", "end")
    s.line(870, 160, 870, 276, INK, 3, end="ink")
    for i, line in enumerate(t["lookup"]):
        s.text(850, 208 + i * 34, line, "s", "end")

    s.line(540, 480, 540, 576, AMBER, 3, dash="9 7", end="amber")
    s.text(560, 536, t["miss"], "s")
    s.rect(330, 580, 420, 100, WHITE, LINE, rx=14, sw=2)
    s.text(540, 624, t["storage"], "b", "middle")
    s.text(540, 660, "SSD / HDD", "s", "middle")
    s.save(path)


# --------------------------------------------------------------------------- figure 3

def hash_index(t, path):
    s = Svg(1080, 620, t["title"], t["desc"])
    s.text(40, 60, t["keys"], "b")
    s.text(1040, 60, t["buckets"], "b", "end")
    slot_y = lambda i: 90 + 56 * i  # noqa: E731
    contents = {1: "…0154", 5: "…0021", 6: "…0379"}
    for i in range(8):
        fill = AMBER_BG if i == 6 else WHITE
        s.rect(760, slot_y(i), 280, 56, fill, LINE if i not in contents else INK, rx=0, sw=2)
        s.text(782, slot_y(i) + 37, str(i), "mono", "start", SUB)
        s.text(920, slot_y(i) + 37, contents.get(i, "—"), "mono", "middle", None if i in contents else FADED)
    keys = [("978-…-0021", 185, 5, 386), ("978-…-0154", 315, 1, 174), ("978-…-0379", 445, 5, 410)]
    for label, y, h, ty in keys:
        s.rect(40, y - 35, 320, 70, BLUE_BG, BLUE)
        s.text(200, y + 9, label, "mono", "middle")
    # Arrows from each key to the slot its hash points at; values are illustrative.
    s.line(360, 185, 756, 386, INK, 2.5, end="ink")
    s.line(360, 315, 756, 174, INK, 2.5, end="ink")
    s.line(360, 445, 756, 410, AMBER, 3, end="amber")
    for x, y, label in [(600, 306, "h = 5"), (600, 230, "h = 1")]:
        s.rect(x - 50, y - 22, 100, 36, BG, BG, rx=6, sw=0)
        s.text(x, y + 6, label, "mono", "middle")
    s.text(560, 478, t["collision"], "s", "middle", AMBER)
    s.path("M1040 398 C 1074 398, 1074 454, 1044 454", AMBER, 3, end="amber")
    s.text(40, 590, t["note"], "s")
    s.save(path)


# --------------------------------------------------------------------------- figure 4

def bplus_tree(t, path):
    s = Svg(1080, 690, t["title"], t["desc"])
    leaves = [[3, 5, 8], [12, 15], [20, 24], [31, 36, 38], [40, 45], [52, 60]]
    leaf_x = [25 + i * 176 for i in range(6)]
    LY, CW = 470, 50

    def node(x, y, keys, cap, cw, fill=WHITE, stroke=INK):
        for j in range(cap):
            s.rect(x + j * cw, y, cw, 56, fill, stroke, rx=0, sw=2)
            if j < len(keys):
                s.text(x + j * cw + cw / 2, y + 37, str(keys[j]), "mono", "middle")

    # Separator keys must agree with the leaves: child i holds keys in [sep[i-1], sep[i]).
    internals = [(196, [12, 20], leaves[0:3]), (724, [40, 52], leaves[3:6])]
    for _, seps, kids in internals:
        for i, sep in enumerate(seps):
            assert max(kids[i]) < sep <= min(kids[i + 1])
    assert max(leaves[2]) < 31 <= min(leaves[3])

    # Root and pointers to the internal nodes.
    node(460, 110, [31], 2, 80)
    root_ptrs = [(460, (276, 290)), (540, (804, 290))]
    for x, (tx, ty) in root_ptrs:
        s.line(x, 166, tx, ty, SUB, 2)
    for ix, seps, _ in internals:
        node(ix, 290, seps, 2, 80, BLUE_BG, BLUE)
        for c in range(3):
            target = leaf_x[(0 if ix == 196 else 3) + c] + 75
            s.line(ix + c * 80, 346, target, LY, SUB, 2)
    for i, keys in enumerate(leaves):
        node(leaf_x[i], LY, keys, 3, CW)
    for i in range(5):
        s.line(leaf_x[i] + 152, LY + 28, leaf_x[i + 1] - 2, LY + 28, SUB, 2, end="sub", start="sub")

    # Point lookup for key = 20: root (20 < 31 → left), internal (20 ≥ 20 → third child), leaf.
    s.line(460, 166, 276, 290, AMBER, 6, cap="round")
    s.line(356, 346, 452, LY, AMBER, 6, cap="round")
    s.rect(leaf_x[2], LY, CW, 56, "none", AMBER, rx=0, sw=5)
    # Range scan 20 ≤ key < 40 follows the leaf links to the right and stops at 40.
    sx, ex = leaf_x[2] + 25, leaf_x[4] + 25
    s.path(f"M{sx} {LY + 60} L{sx} {LY + 86} L{ex} {LY + 86} L{ex} {LY + 62}", BLUE, 4, dash="12 8", end="blue")
    s.text((sx + ex) / 2, LY + 126, t["range"], "s", "middle", BLUE)

    s.text(25, 146, "Root", "b")
    s.text(25, 326, "Internal", "b")
    s.text(25, 456, "Leaf", "b")
    s.text(898, 326, t["separator"], "s")
    s.line(700, 52, 760, 52, AMBER, 6, cap="round")
    s.text(775, 61, t["lookup"], "s")
    s.line(700, 96, 760, 96, BLUE, 4, dash="12 8")
    s.text(775, 105, t["scan"], "s")
    s.text(25, 660, t["note"], "s")
    s.save(path)


# --------------------------------------------------------------------------- figure 5

def skip_list(t, path):
    s = Svg(1080, 480, t["title"], t["desc"])
    keys = [3, 8, 12, 20, 24, 31, 36]
    height = {3: 1, 8: 2, 12: 1, 20: 3, 24: 1, 31: 2, 36: 1}
    levels_y = {2: 80, 1: 180, 0: 280}
    xs = {k: 170 + i * 115 for i, k in enumerate(keys)}
    HEAD, END, W, H = 40, 980, 80, 56

    for lv, y in levels_y.items():
        s.rect(HEAD, y, W, H, INK, INK, rx=6)
        s.text(HEAD + W / 2, y + 37, f"L{lv}", "mono", "middle", WHITE)
        s.rect(END, y, W, H, WHITE, LINE, rx=6, sw=2)
        s.text(END + W / 2, y + 38, "∞", "b", "middle", SUB)
        row = [k for k in keys if height[k] > lv]
        prev = HEAD + W
        for k in row:
            s.line(prev, y + H / 2, xs[k] - 4, y + H / 2, INK, 2, end="ink")
            prev = xs[k] + W
        s.line(prev, y + H / 2, END - 4, y + H / 2, INK, 2, end="ink")
    for k in keys:
        for lv in range(height[k]):
            y = levels_y[lv]
            fill = AMBER_BG if k == 24 else WHITE
            s.rect(xs[k], y, W, H, fill, INK, rx=6, sw=2)
            s.text(xs[k] + W / 2, y + 37, str(k), "mono", "middle")
        for lv in range(height[k] - 1):
            s.line(xs[k] + W / 2, levels_y[lv + 1] + H, xs[k] + W / 2, levels_y[lv], LINE, 2)

    # Search for 24: L2 head → 20, next is ∞ → down; L1 next is 31 > 24 → down; L0 next is 24.
    x20 = xs[20]
    s.line(HEAD + W, 108, x20 - 6, 108, AMBER, 5, end="amber")
    s.line(x20 + W / 2, 136, x20 + W / 2, 174, AMBER, 5, end="amber")
    s.line(x20 + W / 2, 236, x20 + W / 2, 274, AMBER, 5, end="amber")
    s.line(x20 + W, 308, xs[24] - 6, 308, AMBER, 5, end="amber")
    s.rect(xs[24], 280, W, H, "none", AMBER, rx=6, sw=4)
    s.text(40, 400, t["line1"], "s")
    s.text(40, 440, t["line2"], "s")
    s.save(path)


# --------------------------------------------------------------------------- figure 6

def radix_tree(t, path):
    s = Svg(1080, 640, t["title"], t["desc"])
    s.text(40, 70, "Trie", "h")
    s.circle(90, 170, 10, INK, INK)
    chain = [(170, "d"), (250, "a"), (330, "t"), (410, "a")]
    px = 90
    for x, ch in chain:
        s.line(px + (10 if px == 90 else 24), 170, x - 24, 170, SUB, 2)
        px = x
    for x, ch in chain:
        s.circle(x, 170, 24, TEAL_BG, TEAL)
        s.text(x, 179, ch, "monob", "middle")
    for y, ch in [(100, "b"), (170, "e"), (240, "s")]:
        s.line(432, 170 + (y - 170) * 0.2, 498, y, SUB, 2)
        s.circle(520, y, 24, BLUE_BG, BLUE)
        s.text(520, y + 9, ch, "monob", "middle")
        s.line(544, y, 576, y, SUB, 2)
        s.text(588, y + 9, "…", "mono", "start", SUB)
    s.text(650, 158, t["trie1"], "s")
    s.text(650, 194, t["trie2"], "s")

    s.line(40, 300, 1040, 300, LINE, 2, dash="8 8")

    s.text(40, 360, "Radix Tree", "h")
    s.circle(90, 470, 10, INK, INK)
    s.line(100, 470, 316, 470, TEAL, 5)
    s.text(208, 455, "data", "monob", "middle", halo="halo")
    s.text(208, 512, t["compress"], "s", "middle")
    s.circle(330, 470, 14, TEAL_BG, TEAL)
    for y, suffix, full in [(390, "base", "database"), (470, "engineering", "data engineering"), (550, "science", "data science")]:
        s.line(344, 470, 516, y, SUB, 2)
        s.rect(520, y - 28, 230, 56, BLUE_BG, BLUE, rx=8)
        s.text(635, y + 9, suffix, "mono", "middle")
        s.text(770, y + 9, "→ " + full, "mono", "start", SUB)
    s.text(40, 618, t["note"], "s")
    s.save(path)


# --------------------------------------------------------------------------- figure 7

def chip(s, x, y, label, fill=WHITE, stroke=INK):
    w = text_width(label, 22, mono=True) + 26
    s.rect(x, y - 22, w, 44, fill, stroke, rx=22, sw=2)
    s.add(f'<text x="{x + w / 2:.1f}" y="{y + 8:.1f}" class="mono" style="font-size:22px" text-anchor="middle">{escape(label)}</text>')
    return w


def inverted_index(t, path):
    s = Svg(1080, 700, t["title"], t["desc"])
    books = {"A": ["database", "memory"], "B": ["database", "machine learning"], "C": ["machine learning", "statistics"]}
    s.text(40, 60, t["forward"], "b")
    for i, (b, terms) in enumerate(books.items()):
        y = 125 + i * 72
        s.rect(40, y - 26, 110, 52, BLUE_BG, BLUE, rx=6)
        s.add(f'<text x="95" y="{y + 8}" class="mono" style="font-size:22px" text-anchor="middle">Book {b}</text>')
        x = 162
        for term in terms:
            x += chip(s, x, y, term) + 10
    s.line(556, 197, 612, 197, AMBER, 4, end="amber")
    s.text(584, 178, t["invert"], "s", "middle", AMBER)

    # Invert the mapping in code so the figure cannot disagree with the left side.
    postings: dict[str, list[str]] = {}
    for b, terms in books.items():
        for term in terms:
            postings.setdefault(term, []).append(b)
    s.text(1040, 60, t["inverted"], "b", "end")
    for i, term in enumerate(["database", "memory", "machine learning", "statistics"]):
        y = 118 + i * 60
        s.add(f'<text x="850" y="{y + 8}" class="mono" style="font-size:22px" text-anchor="end">{escape(term)}</text>')
        s.line(858, y, 896, y, SUB, 2, end="sub")
        for j, b in enumerate(postings[term]):
            s.rect(904 + j * 60, y - 22, 50, 44, BLUE_BG, BLUE, rx=6, sw=2)
            s.text(929 + j * 60, y + 9, b, "mono", "middle")

    s.line(40, 370, 1040, 370, LINE, 2, dash="8 8")
    s.text(40, 420, "database AND machine learning", "monob")
    cols = {"A": 330, "B": 400, "C": 470}
    rows = [("database", 480), ("machine learning", 545)]
    result = sorted(set(postings["database"]) & set(postings["machine learning"]))
    assert result == ["B"]
    s.rect(cols["B"] - 8, 450, 72, 124, AMBER_BG, AMBER, rx=8, sw=2.5)
    for term, y in rows:
        s.add(f'<text x="310" y="{y + 8}" class="mono" style="font-size:22px" text-anchor="end">{escape(term)}</text>')
        for b in postings[term]:
            s.rect(cols[b], y - 22, 56, 44, BLUE_BG, BLUE, rx=6, sw=2)
            s.text(cols[b] + 28, y + 9, b, "mono", "middle")
    s.text(310, 638, t["result"], "s", "end")
    s.line(cols["B"] + 28, 576, cols["B"] + 28, 604, AMBER, 3, end="amber")
    s.rect(cols["B"], 612, 56, 44, AMBER, AMBER, rx=6, sw=2)
    s.text(cols["B"] + 28, 643, "B", "mono", "middle", WHITE)

    s.rect(620, 400, 420, 260, WHITE, LINE, rx=10, sw=2)
    s.text(645, 446, t["book_index"], "b")
    for i, line in enumerate(["database ....... 12, 48", "memory ........... 30", "statistics ... 77, 102"]):
        s.add(f'<text x="645" y="{500 + i * 46}" class="mono" style="font-size:23px">{escape(line)}</text>')
    s.text(645, 636, t["book_index_sub"], "s")
    s.save(path)


# --------------------------------------------------------------------------- figure 8

def clip(poly, a, b, c):
    """Keep the part of a polygon where a*x + b*y <= c (Sutherland–Hodgman, one half-plane)."""
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if fp <= 0:
            out.append(p)
        if fp * fq < 0:
            r = fp / (fp - fq)
            out.append((p[0] + r * (q[0] - p[0]), p[1] + r * (q[1] - p[1])))
    return out


def voronoi_cell(i, centroids, box):
    x0, y0, x1, y1 = box
    poly = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    ci = centroids[i]
    for j, cj in enumerate(centroids):
        if j == i:
            continue
        # |p - ci|^2 <= |p - cj|^2  ⇔  2(cj - ci)·p <= |cj|^2 - |ci|^2
        a, b = 2 * (cj[0] - ci[0]), 2 * (cj[1] - ci[1])
        c = cj[0] ** 2 + cj[1] ** 2 - ci[0] ** 2 - ci[1] ** 2
        poly = clip(poly, a, b, c)
    return poly


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def vector_search(t, path):
    s = Svg(1080, 1290, t["title"], t["desc"])

    # ---- IVF
    s.text(40, 56, "IVF", "h")
    s.text(130, 56, t["ivf_sub"], "s")
    box = (40, 90, 1040, 500)
    centroids = [(230, 210), (520, 190), (850, 240), (330, 420), (740, 430)]
    query = (590, 350)
    probes = 2
    rng = random.Random(7)
    points = []
    for c in centroids:
        offset = rng.uniform(0, math.tau)
        for j in range(6):
            a = offset + j * math.tau / 6 + rng.uniform(-0.25, 0.25)
            r = 32 + (j % 3) * 6
            points.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    missed = (490, 385)
    points.append(missed)

    nearest_centroid = lambda p: min(range(len(centroids)), key=lambda i: dist(p, centroids[i]))  # noqa: E731
    probed = sorted(range(len(centroids)), key=lambda i: dist(query, centroids[i]))[:probes]
    exact = min(points, key=lambda p: dist(p, query))
    # The point of the panel: the true nearest neighbour sits in a cell that is not probed.
    assert exact == missed and nearest_centroid(missed) not in probed
    assert nearest_centroid(query) in probed

    for i in range(len(centroids)):
        cell = voronoi_cell(i, centroids, box)
        s.polygon(cell, BLUE_BG if i in probed else WHITE, LINE, 2)
    s.rect(box[0], box[1], box[2] - box[0], box[3] - box[1], "none", LINE, rx=0, sw=2)
    for p in points:
        if nearest_centroid(p) in probed:
            s.circle(*p, 8, BLUE, BLUE, 1.5)
        else:
            s.circle(*p, 8, WHITE, SUB, 2.5)
    for c in centroids:
        s.rect(c[0] - 10, c[1] - 10, 20, 20, INK, INK, rx=2, sw=1)
    s.circle(*missed, 20, "none", AMBER, 3, dash="6 5")
    lw = text_width(t["missed"], 25)
    left = max(44, missed[0] - 24 - lw - 8)
    s.rect(left, missed[1] - 60, missed[0] - 16 - left, 36, WHITE, WHITE, rx=6, sw=0)
    s.text(missed[0] - 24, missed[1] - 33, t["missed"], "s", "end", AMBER)
    s.star(*query, 18)

    ly = 540
    s.rect(40, ly - 10, 20, 20, INK, INK, rx=2, sw=1)
    s.text(72, ly + 9, t["centroid"], "s")
    s.star(330, ly, 16)
    s.text(356, ly + 9, t["query"], "s")
    s.circle(50, ly + 44, 8, BLUE, BLUE, 1.5)
    s.text(72, ly + 53, t["scanned"].format(probes=probes), "s")
    s.circle(620, ly + 44, 8, WHITE, SUB)
    s.text(642, ly + 53, t["skipped"], "s")

    s.line(40, 640, 1040, 640, LINE, 2, dash="8 8")

    # ---- HNSW
    s.text(40, 700, "HNSW", "h")
    s.text(170, 700, t["hnsw_sub"], "s")
    nodes = [
        (0.04, 0.55), (0.12, 0.15), (0.18, 0.80), (0.27, 0.40), (0.33, 0.05), (0.38, 0.70),
        (0.46, 0.30), (0.52, 0.90), (0.57, 0.55), (0.63, 0.12), (0.70, 0.80), (0.74, 0.38),
        (0.80, 0.62), (0.86, 0.15), (0.90, 0.88), (0.95, 0.45), (0.22, 0.98), (0.48, 0.02),
    ]
    q = (0.835, 0.50)
    layer_of = {0: list(range(len(nodes))), 1: [0, 3, 5, 8, 9, 11, 14], 2: [0, 8, 14]}
    m = {0: 3, 1: 2, 2: 2}

    def edges(layer):
        ids = layer_of[layer]
        out = set()
        for a in ids:
            near = sorted((b for b in ids if b != a), key=lambda b: dist(nodes[a], nodes[b]))[: m[layer]]
            for b in near:
                out.add(tuple(sorted((a, b))))
        return out

    graph = {lv: edges(lv) for lv in layer_of}
    nbrs = {lv: {} for lv in layer_of}
    for lv, es in graph.items():
        for a, b in es:
            nbrs[lv].setdefault(a, set()).add(b)
            nbrs[lv].setdefault(b, set()).add(a)

    entry = 0
    cur, hops = entry, {}
    for lv in (2, 1, 0):
        path_lv = [cur]
        while True:
            best = min(nbrs[lv][cur], key=lambda b: dist(nodes[b], q))
            if dist(nodes[best], q) >= dist(nodes[cur], q):
                break
            cur = best
            path_lv.append(cur)
        hops[lv] = path_lv
    exact_nn = min(range(len(nodes)), key=lambda i: dist(nodes[i], q))
    assert cur == exact_nn, (cur, exact_nn)
    assert sum(len(p) - 1 for p in hops.values()) < len(nodes) - 1

    band_y = {2: 740, 1: 920, 0: 1100}
    BX, BW, BH = 210, 820, 155

    def pos(i, lv):
        u, v = nodes[i]
        return BX + 30 + u * (BW - 60), band_y[lv] + 18 + v * (BH - 36)

    def qpos(lv):
        return BX + 30 + q[0] * (BW - 60), band_y[lv] + 18 + q[1] * (BH - 36)

    for lv in (2, 1, 0):
        y = band_y[lv]
        s.rect(BX, y, BW, BH, WHITE, LINE, rx=10, sw=2)
        s.text(40, y + 58, f"Layer {lv}", "b")
        s.text(40, y + 94, t["layer_sub"][lv], "s")
        for a, b in graph[lv]:
            s.line(*pos(a, lv), *pos(b, lv), LINE, 2)
    for lv in (2, 1):
        a = hops[lv][-1]
        x1, y1 = pos(a, lv)
        x2, y2 = pos(a, lv - 1)
        s.line(x1, y1 + 10, x2, y2 - 14, AMBER, 3, dash="7 6", end="amber")
    for lv in (2, 1, 0):
        p = hops[lv]
        for a, b in zip(p, p[1:]):
            (x1, y1), (x2, y2) = pos(a, lv), pos(b, lv)
            d = math.hypot(x2 - x1, y2 - y1)
            s.line(x1, y1, x2 - (x2 - x1) * 14 / d, y2 - (y2 - y1) * 14 / d, AMBER, 5, end="amber")
        for i in layer_of[lv]:
            on_path = i in p
            s.circle(*pos(i, lv), 9, AMBER if on_path else INK, INK, 1.5)
        s.star(*qpos(lv), 15)
    ex, ey = pos(entry, 2)
    s.text(ex + 4, ey - 22, t["entry"], "s", "start", halo="haloW")
    nx, ny = pos(exact_nn, 0)
    s.circle(nx, ny, 19, "none", AMBER, 3)
    s.save(path)
    return hops


# --------------------------------------------------------------------------- figure 9

def fit(lines, size, width):
    for line in lines:
        assert text_width(line, size) <= width, (line, text_width(line, size), width)


def layers(t, path):
    W, CW, STEP, X0 = 1300, 218, 226, 372
    rows = t["rows"]
    s = Svg(W, 84 + len(rows) * 128 + 56, t["title"], t["desc"])
    for c, head in enumerate(t["cols"]):
        s.text(X0 + c * STEP + CW / 2, 60, head, "s", "middle")
    for r, ((name, sub), cells) in enumerate(rows):
        y = 84 + r * 128
        lib = r == len(rows) - 1
        access = r == len(rows) - 2
        if lib:
            s.line(40, y - 14, W - 40, y - 14, LINE, 2, dash="8 8")
        fill, stroke = (BLUE_BG, BLUE) if lib else (AMBER_BG, AMBER) if access else (TEAL_BG, TEAL)
        s.rect(40, y, 314, 100, fill, stroke)
        fit([name], 28, 270)
        fit([sub], 25, 270)
        s.text(60, y + 44, name, "bm")
        s.text(60, y + 80, sub, "s")
        for c, lines in enumerate(cells):
            x = X0 + c * STEP
            s.rect(x, y, CW, 100, WHITE, stroke if (lib or access) else LINE, sw=2.5 if (lib or access) else 2, dash="8 6" if lib else None)
            fit(lines, 26, CW - 14)
            y0 = y + 50 + 9 - (len(lines) - 1) * 16
            for j, line in enumerate(lines):
                s.text(x + CW / 2, y0 + j * 32, line, "c", "middle")
        if r < len(rows) - 2:
            s.line(192, y + 100, 192, y + 124, INK, 2.5, end="ink")
    s.text(40, s.height - 24, t["note"], "s")
    s.save(path)


def library_tradeoff(t, path):
    CW, STEP, X0 = 226, 246, 320
    s = Svg(1080, 700, t["title"], t["desc"])
    for c, (name, lib, db) in enumerate(t["cols"]):
        x = X0 + c * STEP
        s.rect(x, 30, CW, 150, BLUE_BG, BLUE)
        fit([name], 28, CW - 12)
        fit([lib, db], 25, CW - 12)
        s.text(x + CW / 2, 76, name, "bm", "middle")
        s.text(x + CW / 2, 116, lib, "s", "middle")
        s.text(x + CW / 2, 156, db, "s", "middle", BLUE)
    for r, ((axis, sub), cells) in enumerate(zip(t["axes"], t["cells"])):
        y = 210 + r * 130
        s.text(40, y + 50, axis, "h")
        fit([sub], 25, 270)
        s.text(40, y + 88, sub, "s")
        for c, (level, word) in enumerate(cells):
            x = X0 + c * STEP
            s.rect(x, y, CW, 110, WHITE, LINE, sw=2)
            for k in range(3):
                on = k < level
                s.rect(x + 24 + k * 62, y + 22, 54, 22, AMBER if on else WHITE, AMBER if on else FADED, rx=4, sw=2)
            fit([word], 25, CW - 12)
            s.text(x + CW / 2, y + 86, word, "s", "middle", INK)
    s.text(40, 640, t["note1"], "s")
    s.text(40, 676, t["note2"], "s")
    s.save(path)


# --------------------------------------------------------------------------- figure 10

def selection(t, path):
    s = Svg(1080, 760, t["title"], t["desc"])
    s.text(40, 62, t["stage1"], "b")
    s.text(1040, 62, t["stage2"], "b", "end")
    for i, (need, cand) in enumerate(t["rows"]):
        y = 100 + i * 96
        s.rect(40, y, 270, 72, BLUE_BG, BLUE, rx=10)
        s.text(175, y + 45, need, "m", "middle")
        s.line(310, y + 36, 352, y + 36, INK, 2.5, end="ink")
        s.rect(356, y, 334, 72, WHITE, INK, rx=10, sw=2)
        s.text(523, y + 45, cand, "s", "middle", INK)
        s.line(690, y + 36, 726, y + 36, SUB, 2, end="sub")
    s.rect(730, 100, 310, 470, TEAL_BG, TEAL, rx=12)
    y = 144
    for label, lines in t["criteria"]:
        s.text(756, y, label, "b")
        for j, line in enumerate(lines):
            s.text(756, y + 34 + j * 30, line, "s")
        y += 34 + 30 * len(lines) + 22
    s.line(885, 570, 885, 600, INK, 3, end="ink")
    s.rect(730, 604, 310, 100, AMBER_BG, AMBER, rx=12)
    s.text(885, 646, t["out"], "b", "middle")
    s.text(885, 682, t["out_sub"], "s", "middle")
    s.text(40, 640, t["note1"], "s")
    s.text(40, 676, t["note2"], "s")
    s.save(path)


# --------------------------------------------------------------------------- figure 11

def row_index_vs_summary(t, path):
    s = Svg(1080, 850, t["title"], t["desc"])
    PX = lambda i: 40 + i * 84  # noqa: E731
    hit_pages = {5, 6}          # days 3/6 and 3/7
    s.text(1040, 62, t["query"], "monob", "end", AMBER)

    s.text(40, 62, t["btree"], "h")
    s.text(40, 100, t["btree_sub"], "s")
    for k in range(48):
        x = 40 + k * (1000 / 48)
        hit = k // 4 in hit_pages
        s.rect(x + 2, 130, 1000 / 48 - 4, 44, AMBER_BG if hit else WHITE, AMBER if hit else LINE, rx=2, sw=2)
    for pg in sorted(hit_pages):
        cx = 40 + (pg * 4 + 2) * (1000 / 48)
        s.line(cx, 176, PX(pg) + 38, 296, AMBER, 3, end="amber")

    s.text(40, 284, t["pages"], "s")
    for i in range(12):
        hit = i in hit_pages
        s.rect(PX(i), 300, 76, 80, AMBER_BG if hit else WHITE, AMBER if hit else INK, rx=6, sw=2.5 if hit else 2)
        s.text(PX(i) + 38, 348, f"3/{i + 1}", "mono", "middle")

    # Range summary (min/max per 4 pages): a range is read when [min, max] overlaps the query.
    q_lo, q_hi = 6, 7
    ranges = [(1 + 4 * j, 4 + 4 * j) for j in range(3)]
    matched = [j for j, (lo, hi) in enumerate(ranges) if lo <= q_hi and q_lo <= hi]
    assert matched == [1]
    gx0, gx1 = PX(4) - 6, PX(7) + 82
    s.rect(gx0, 292, gx1 - gx0, 96, "none", BLUE, rx=10, sw=3.5, dash="12 8")
    s.text((gx0 + gx1) / 2, 424, t["brin_reads"], "s", "middle", BLUE)

    s.text(40, 490, t["summary"], "h")
    s.text(40, 528, t["brin_sub"], "s")
    for j, (lo, hi) in enumerate(ranges):
        x = PX(4 * j)
        m = j in matched
        s.rect(x, 552, 328, 60, AMBER_BG if m else WHITE, AMBER if m else INK, rx=8, sw=2.5)
        s.text(x + 164, 591, f"3/{lo} – 3/{hi}", "mono", "middle")

    s.line(40, 652, 1040, 652, LINE, 2, dash="8 8")
    s.text(40, 704, t["nocorr"], "b")
    for j in range(3):
        x = PX(4 * j)
        s.rect(x, 726, 328, 56, AMBER_BG, AMBER, rx=8, sw=2.5)
        s.text(x + 164, 763, "3/1 – 3/12", "mono", "middle")
    s.text(40, 824, t["nocorr_sub"], "s")
    s.save(path)



# --------------------------------------------------------------------------- recall@k

def recall_at_k(t, path):
    s = Svg(1080, 640, t["title"], t["desc"])
    # The definition, written as a fraction instead of set notation.
    s.text(400, 156, "Recall@k  =", "h", "end")
    s.text(700, 118, t["numerator"], "m", "middle")
    s.line(450, 140, 950, 140, INK, 3)
    s.text(700, 192, "k", "h", "middle")

    s.line(40, 240, 1040, 240, LINE, 2, dash="8 8")
    s.text(40, 292, t["example"], "b")

    exact = ["d3", "d7", "d1", "d9", "d4"]
    approx = ["d3", "d9", "d7", "d4", "d2"]
    k = len(exact)
    both = set(exact) & set(approx)
    assert len(both) == 4
    X = lambda i: 364 + i * 136  # noqa: E731
    rows = [(exact, 330, t["exact"], t["exact_sub"]), (approx, 470, t["approx"], t["approx_sub"])]
    for items, y, label, sub in rows:
        s.text(40, y + 26, label, "b")
        s.text(40, y + 58, sub, "s")
    for i, d in enumerate(exact):
        if d in both:
            j = approx.index(d)
            s.line(X(i) + 55, 386, X(j) + 55, 470, AMBER, 3)
    for items, y, _, _ in rows:
        for i, d in enumerate(items):
            if d in both:
                s.rect(X(i), y, 110, 56, AMBER_BG, AMBER, rx=8, sw=2.5)
                s.text(X(i) + 55, y + 37, d, "mono", "middle")
            else:
                s.rect(X(i), y, 110, 56, WHITE, LINE, rx=8, sw=2.5, dash="8 6")
                s.text(X(i) + 55, y + 37, d, "mono", "middle", SUB)
    s.text(540, 600, f"Recall@{k} = {len(both)} / {k} = {len(both) / k:.1f}", "monob", "middle", AMBER)
    s.save(path)


T = {
    "ja": {
        "tradeoff": {
            "title": "図書館の3つのやり方と、探す・更新する・置いておくコスト",
            "desc": "整理しない図書館では、探すたびにすべての棚を見るが、本が増えても手間はなく、目録の置き場所もいらない。1冊ずつ目録カードを作ると、探すときは目当ての本だけを見ればよいが、本が増えるたびにカードを書き、本の数だけカードを置く。棚ごとに出版年の範囲だけを書く要約では、条件に重なる棚を全部見るが、本が増えても範囲を広げる程度で、書くのは棚の数だけで済む。",
            "cols": [("整理しない", "全部の棚を見る", "DB：全件走査"), ("1冊ずつ目録", "1冊に1枚のカード", "DB：行ごとの索引"), ("棚ごとの要約", "棚に年の範囲だけ", "DB：範囲の要約")],
            "axes": [("Read", "探すときに見る量"), ("Update", "本が増えたときの手間"), ("Memory", "目録の置き場所")],
            "cells": [
                [(3, "すべての棚"), (1, "目当ての本だけ"), (2, "重なる棚を全部")],
                [(0, "なし"), (2, "1冊ごとにカード"), (1, "範囲を広げる程度")],
                [(0, "なし"), (3, "本の数だけ"), (1, "棚の数だけ")],
            ],
            "note1": "棒の長さは大小の目安で、測定した値ではない。",
            "note2": "どれか1つを減らそうとすると、ほかのどれかが増える。",
        },
        "recall": {
            "title": "Recall@k の定義と例",
            "desc": "Recall@k は、厳密な上位 k 件と近似検索の上位 k 件の両方に入った件数を k で割ったもの。例では k = 5 で、厳密な上位は d3、d7、d1、d9、d4、近似検索の上位は d3、d9、d7、d4、d2。共通する d3、d7、d9、d4 の4件なので、Recall@5 = 4 / 5 = 0.8。",
            "numerator": "両方の上位 k 件に入った件数",
            "example": "例：k = 5",
            "exact": "厳密な上位 5 件", "exact_sub": "全件と距離を計算",
            "approx": "近似検索の上位 5 件", "approx_sub": "インデックスで探索",
        },
        "select": {
            "title": "インデックス選択の2段階",
            "desc": "第一段階では、完全一致、範囲・順序、前方一致、語・包含、類似という検索要求から候補を絞る。完全一致は Hash か B+Tree、範囲・順序は B+Tree か範囲の要約、前方一致は B+Tree か Radix Tree、語・包含は転置インデックス、類似は HNSW、IVF、厳密な探索。第二段階では、Read・Update・Memory、近似の精度、データの件数・分布・物理的な並び、検索頻度・更新頻度・選択率をもとに、作らないことも含めて決める。",
            "stage1": "① 検索要求で候補を絞る", "stage2": "② 制約で選ぶ",
            "rows": [("完全一致", "Hash / B+Tree"), ("範囲・順序", "B+Tree / 範囲の要約"), ("前方一致", "B+Tree / Radix Tree"),
                     ("語・包含", "転置インデックス"), ("類似", "HNSW / IVF / 厳密")],
            "criteria": [("RUM", ["Read / Update /", "Memory"]), ("精度", ["近似検索の Recall"]),
                         ("データ", ["件数・分布・並び"]), ("ワークロード", ["検索頻度・更新頻度", "選択率"])],
            "out": "決める", "out_sub": "作らないことも含めて",
            "note1": "① を満たさない方式は、② で比べる対象にならない。",
            "note2": "② に RUM だけで答えが出るわけでもない。",
        },
        "brin": {
            "title": "行ごとの索引と、範囲の要約が持つ情報の違い",
            "desc": "12ページのテーブルに、3月1日から12日の貸出記録が日付順に入っている。3/6〜3/7 を探すと、行ごとの索引（B+Tree）は該当する2ページだけを指す。範囲の要約は4ページごとの最小値と最大値だけを持ち、3/5〜3/8 の範囲が条件に重なるので4ページを読んで行を再検査する。並びと日付の相関がないと、どの範囲も 3/1〜3/12 になり、すべてのページを読むことになる。",
            "query": "検索：3/6 〜 3/7",
            "btree": "行ごとの索引（B+Tree）",
            "btree_sub": "1行ごとに「キー → 行の位置」を持つ",
            "pages": "テーブルのページ（追記順。各ページにその日の記録）",
            "brin_reads": "要約ではこの4ページを読み、行を再検査する",
            "summary": "範囲の要約",
            "brin_sub": "4ページごとに、最小値〜最大値だけを持つ",
            "nocorr": "並びと値の相関がないと",
            "nocorr_sub": "どの範囲も条件に重なり、結局すべてのページを読む",
        },
        "access": {
            "title": "同じ資料群への、5つの探し方",
            "desc": "中央に同じ本の集まりがあり、ISBN、著者、主題、キーワード、類似という5つのアクセス経路が、それぞれ矢印で本の集まりにつながっている。",
            "collection": "同じ資料群",
            "paths": [("ISBN", "1冊を特定する"), ("著者", "五十音順にたどる"), ("主題", "データベースの本"), ("キーワード", "本文に「索引」を含む"), ("類似", "この本に近い本")],
        },
        "bp": {
            "title": "Index と Buffer Pool の関係",
            "desc": "クエリは Index をたどって目的の行がある Page ID 42 を得る。Buffer Pool には Index のページとデータのページが両方置かれていて、Index の探索自体も Buffer Pool を経由する。page 42 がメモリになければストレージから読む。",
            "query": "クエリ", "index_sub": "どのページを読むか", "pid_sub": "目的の行があるページ",
            "bp_sub": "メモリ上のページ",
            "kinds": {"index": "Index", "data": "Data", "free": "空き"},
            "index_reads": ["Index のページも", "Buffer Pool から読む"],
            "lookup": ["page 42 は", "メモリにある？"],
            "miss": "ミスのときだけ読む", "storage": "ストレージ",
        },
        "hash": {
            "title": "Hash Index：キーから置き場所を計算する",
            "desc": "3つの ISBN をハッシュ関数で 8 個の slot に割り当てる。0021 は slot 5、0154 は slot 1 に入る。0379 も slot 5 に当たって衝突し、隣の slot 6 に入る。キーの大小と slot の並びは一致しない。",
            "keys": "キー（ISBN）", "buckets": "slot", "collision": "h = 5 → 衝突、次の slot へ",
            "note": "キーの大小と slot の並びは無関係。だから範囲検索には使えない",
        },
        "bpt": {
            "title": "B+Tree：区切りキーで範囲を狭め、葉を順にたどる",
            "desc": "根に区切りキー 31、内部ノードに 12 と 20、40 と 52 があり、6つの葉にキーが昇順に並ぶ。key = 20 の探索は、根で 31 より小さいので左、内部ノードで 20 以上なので3番目の子に進み、葉に着く。範囲検索 20 ≤ key < 40 は、そこから葉のリンクを右へたどり、40 で止まる。",
            "range": "20 ≤ key < 40：葉のリンクを右へたどる",
            "separator": "← 区切りキー", "lookup": "key = 20 を探す", "scan": "範囲検索",
            "note": "図では1ノード最大3キー。実際は1ノードが1ページで、子は数百になる",
        },
        "skip": {
            "title": "Skip List：上の層で飛ばし、下の層で絞る",
            "desc": "最下層 L0 には 3 から 36 までの全キーが並び、L1 には 8・20・31、L2 には 20 だけがある。24 を探すときは、L2 で 20 まで進み、次が ∞ なので L1 へ、次の 31 は 24 より大きいので L0 へ下り、隣の 24 に着く。",
            "line1": "key = 24 を探す：上の層で大きく進み、行き過ぎる手前で下の層へ下りる",
            "line2": "各キーがどの層まで載るかは、挿入時にランダムに決まる",
        },
        "radix": {
            "title": "Trie と Radix Tree：共通の接頭辞を共有する",
            "desc": "上の Trie では d・a・t・a の4つの節点を3つのキーが共有し、その先で b・e・s に分かれる。下の Radix Tree では分岐のない d・a・t・a を1本の辺 data にまとめ、その先で base、engineering、science に分かれて database、data engineering、data science になる。",
            "trie1": "1文字が1つの節点。", "trie2": "d-a-t-a を3つのキーが共有する",
            "compress": "分岐のない経路をまとめる",
            "note": "探索の手間は、キーの数ではなくキーの長さで決まる",
        },
        "inv": {
            "title": "対応を逆にする：転置インデックス",
            "desc": "左は本から語への対応で、Book A は database と memory、Book B は database と machine learning、Book C は machine learning と statistics を含む。右はそれを転置した語から本への対応。下では database と machine learning の Posting List の積集合をとり、Book B が残る。右下は本の巻末索引で、同じく語からページへの対応になっている。",
            "forward": "本 → 語", "invert": "転置", "inverted": "語 → 本（Posting List）",
            "result": "両方を含む本", "book_index": "本の巻末索引", "book_index_sub": "これも「語 → 場所」の対応",
        },
        "vec": {
            "title": "ベクトル空間を探す2つの方法：IVF と HNSW",
            "desc": "模式図であり、実際の埋め込みではない。上の IVF では、空間を5つのセントロイドのセルに分け、クエリに近い2つのセルの点だけを調べる。最も近い点が調べないセルにあると見落とす。下の HNSW では、疎な Layer 2 の入口から貪欲に近づき、Layer 1、Layer 0 と下りながらクエリの最近傍に着く。",
            "ivf_sub": "空間をセルに分け、クエリに近いセルだけを調べる",
            "centroid": "セントロイド", "query": "クエリ",
            "scanned": "調べる{probes}つのセルの点", "skipped": "調べない点",
            "missed": "最も近いが、調べないセルにある",
            "hnsw_sub": "疎な上の層で大まかに近づき、密な下の層で絞り込む",
            "layer_sub": {2: "疎", 1: "", 0: "全ノード"}, "entry": "入口",
        },
        "layers": {
            "title": "情報へのアクセスの4つの層と、図書館での対応",
            "desc": "列は4つの探し方。ISBN で1冊を特定するなら、表現は ISBN、基準は完全一致、方式は Hash か B+Tree で、図書館では目録で1冊を引く。2020〜2025年の本なら、出版年、範囲条件、B+Tree で、図書館では年順の目録や書架。database を含む本なら、本文の語、語の積集合、転置インデックスで、図書館では件名索引や巻末索引。この本に似た本なら、Embedding、cosine による k-NN、HNSW か IVF で、図書館では分類の棚や参考文献をたどることに近い。",
            "cols": ["1冊を特定", "範囲で絞る", "語で探す", "似たものを探す"],
            "rows": [
                (("Information Need", "何を探したいか"), [["この ISBN", "の本"], ["2020〜2025年", "の本"], ["database を", "含む本"], ["この本に", "似た本"]]),
                (("Representation", "何で表すか"), [["ISBN"], ["出版年"], ["本文の語"], ["Embedding"]]),
                (("Retrieval Model", "何を一致とみなすか"), [["完全一致"], ["範囲条件"], ["語の積集合"], ["k-NN", "（cosine）"]]),
                (("Access Method", "どう速く探すか"), [["Hash /", "B+Tree"], ["B+Tree"], ["転置", "インデックス"], ["HNSW / IVF"]]),
                (("図書館では", "同じ役割の道具"), [["目録で", "1冊を引く"], ["年順の", "目録・書架"], ["件名索引・", "巻末索引"], ["分類の棚・", "参考文献"]]),
            ],
            "note": "この記事のための整理で、標準的な分類ではない。図書館の行は、役割が近いものを並べた",
        },
    },
    "en": {
        "tradeoff": {
            "title": "Three ways to run a library, and what each costs to search, update, and store",
            "desc": "A library with no catalog checks every shelf on each search, but adding a book costs nothing and the catalog takes no space. A card per book means a search only looks at the target, but every new book needs a card and there are as many cards as books. A summary per shelf that records only the range of years means a search checks every overlapping shelf in full, but a new book at most widens a range, and there is one note per shelf.",
            "cols": [("No catalog", "every shelf", "DB: full scan"), ("Card catalog", "card per book", "DB: row index"), ("Summaries", "range of years", "DB: summary")],
            "axes": [("Read", "what you check"), ("Update", "work per new book"), ("Memory", "catalog space")],
            "cells": [
                [(3, "every shelf"), (1, "the one book"), (2, "whole shelves")],
                [(0, "none"), (2, "a new card"), (1, "widen a range")],
                [(0, "none"), (3, "one per book"), (1, "one per shelf")],
            ],
            "note1": "Bar lengths are rough comparisons, not measurements.",
            "note2": "Push one cost down and another goes up.",
        },
        "recall": {
            "title": "Recall@k, defined and worked out",
            "desc": "Recall@k is the number of items that appear in both the exact top k and the approximate top k, divided by k. In the example, k = 5: the exact top five are d3, d7, d1, d9, d4 and the approximate top five are d3, d9, d7, d4, d2. They share d3, d7, d9, and d4, so Recall@5 = 4 / 5 = 0.8.",
            "numerator": "items in both top-k lists",
            "example": "Example: k = 5",
            "exact": "Exact top 5", "exact_sub": "distance to every item",
            "approx": "Approx. top 5", "approx_sub": "searched via an index",
        },
        "select": {
            "title": "Choosing an index in two stages",
            "desc": "Stage one narrows the candidates by query type: exact match points to hash or B+Tree, range or order to B+Tree or a range summary, prefix to B+Tree or radix tree, keywords and containment to an inverted index, and similarity to HNSW, IVF, or exact search. Stage two decides, including the option of no index, by read, update, and memory costs, approximate-search accuracy, data size, distribution, and physical order, and search frequency, update frequency, and selectivity.",
            "stage1": "① Narrow by query type", "stage2": "② Choose by workload",
            "rows": [("Exact match", "Hash / B+Tree"), ("Range / order", "B+Tree / summary"), ("Prefix", "B+Tree / radix tree"),
                     ("Keywords", "inverted index"), ("Similarity", "HNSW / IVF / exact")],
            "criteria": [("RUM", ["Read / Update /", "Memory"]), ("Accuracy", ["recall of ANN search"]),
                         ("Data", ["size, distribution,", "physical order"]), ("Workload", ["read & write rates,", "selectivity"])],
            "out": "Decide", "out_sub": "including no index",
            "note1": "A method that fails ① never reaches ②.",
            "note2": "And RUM alone doesn't settle ②.",
        },
        "brin": {
            "title": "What a per-row index and a range summary keep",
            "desc": "A 12-page table holds loan records for March 1 to 12 in date order. Searching for 3/6 to 3/7, a per-row index (B+Tree) points to just the two matching pages. A range summary keeps only the minimum and maximum for every four pages; the 3/5 to 3/8 range overlaps the query, so it reads four pages and rechecks the rows. Without correlation between order and date, every range spans 3/1 to 3/12 and every page is read.",
            "query": "Query: 3/6 – 3/7",
            "btree": "Per-row index (B+Tree)",
            "btree_sub": "One entry per row: key → row location",
            "pages": "Table pages (append order, one day per page)",
            "brin_reads": "The summary reads these four pages and rechecks rows",
            "summary": "Range summary",
            "brin_sub": "Only the min and max for every four pages",
            "nocorr": "Without correlation",
            "nocorr_sub": "Every range overlaps the query, so every page is read",
        },
        "access": {
            "title": "Five ways into the same collection",
            "desc": "A collection of books sits in the middle. Five access paths, ISBN, author, subject, keywords, and similarity, each point to the same collection.",
            "collection": "One collection",
            "paths": [("ISBN", "one specific book"), ("Author", "browse A to Z"), ("Subject", "books on databases"), ("Keywords", "text mentions “index”"), ("Similarity", "books like this one")],
        },
        "bp": {
            "title": "How an index and the buffer pool relate",
            "desc": "A query walks the index to get page ID 42, the page holding the row it wants. The buffer pool holds both index pages and data pages, so walking the index also goes through the buffer pool. If page 42 is not in memory, it is read from storage.",
            "query": "Query", "index_sub": "which pages to read", "pid_sub": "page holding the row",
            "bp_sub": "pages in memory",
            "kinds": {"index": "Index", "data": "Data", "free": "free"},
            "index_reads": ["Index pages are read", "through the buffer pool too"],
            "lookup": ["Is page 42", "in memory?"],
            "miss": "read only on a miss", "storage": "Storage",
        },
        "hash": {
            "title": "Hash index: compute where a key lives",
            "desc": "Three ISBNs are hashed into eight slots. 0021 goes to slot 5 and 0154 to slot 1. 0379 also hashes to slot 5, collides, and lands in slot 6. The order of the keys does not match the order of the slots.",
            "keys": "Keys (ISBN)", "buckets": "Slots", "collision": "h = 5 → collision, next slot",
            "note": "Slot order has nothing to do with key order, so no range scans",
        },
        "bpt": {
            "title": "B+Tree: narrow the range with separator keys, then walk the leaves",
            "desc": "The root holds separator 31, the internal nodes hold 12 and 20, and 40 and 52, and six leaves hold the keys in ascending order. A lookup for key 20 goes left at the root because 20 is less than 31, takes the third child because 20 is at least 20, and reaches a leaf. A range scan for 20 ≤ key < 40 then follows the leaf links to the right and stops at 40.",
            "range": "20 ≤ key < 40: follow the leaf links",
            "separator": "← separators", "lookup": "look up key = 20", "scan": "range scan",
            "note": "Real nodes are whole pages with hundreds of children",
        },
        "skip": {
            "title": "Skip list: skip ahead on upper levels, narrow down below",
            "desc": "The bottom level L0 holds every key from 3 to 36, L1 holds 8, 20, and 31, and L2 holds only 20. To find 24, the search moves to 20 on L2, drops to L1 because the next node is ∞, drops to L0 because the next key 31 is larger than 24, and then reaches 24.",
            "line1": "Find key = 24: move far on upper levels, drop down before overshooting",
            "line2": "How many levels a key reaches is decided at random when it is inserted",
        },
        "radix": {
            "title": "Trie and radix tree: share common prefixes",
            "desc": "In the trie at the top, three keys share the four nodes d, a, t, a, and then branch into b, e, and s. The radix tree below merges the non-branching d-a-t-a into one edge labeled data, then branches into base, engineering, and science, giving database, data engineering, and data science.",
            "trie1": "One character per node.", "trie2": "Three keys share d-a-t-a",
            "compress": "merge non-branching paths",
            "note": "Lookup work depends on key length, not on the number of keys",
        },
        "inv": {
            "title": "Turning the mapping around: the inverted index",
            "desc": "On the left, books map to terms: Book A has database and memory, Book B has database and machine learning, Book C has machine learning and statistics. On the right, the inverted mapping goes from terms to books. Below, intersecting the posting lists for database and machine learning leaves Book B. At the bottom right, a back-of-book index also maps terms to locations.",
            "forward": "Book → terms", "invert": "invert", "inverted": "Term → books (posting list)",
            "result": "has both terms", "book_index": "Back-of-book index", "book_index_sub": "also maps terms to locations",
        },
        "vec": {
            "title": "Two ways to search a vector space: IVF and HNSW",
            "desc": "A schematic, not real embeddings. In IVF at the top, space is split into the cells of five centroids, and only the points in the two cells closest to the query are scanned; if the closest point lies in another cell, it is missed. In HNSW below, the search starts at an entry point on the sparse Layer 2, moves greedily toward the query, and drops through Layer 1 to Layer 0, where it reaches the nearest neighbor.",
            "ivf_sub": "Split space into cells; scan only cells near the query",
            "centroid": "centroid", "query": "query",
            "scanned": "points in the {probes} scanned cells", "skipped": "skipped points",
            "missed": "closest, but in a skipped cell",
            "hnsw_sub": "Get close on sparse upper layers, refine on the dense bottom",
            "layer_sub": {2: "sparse", 1: "", 0: "all nodes"}, "entry": "entry",
        },
        "layers": {
            "title": "Four layers of information access, and their library counterparts",
            "desc": "The columns are four kinds of search. To identify one book by ISBN, the representation is the ISBN, the retrieval model is exact match, and the access method is hash or B+Tree; in a library, you look it up in the catalog. For books from 2020 to 2025, it is the publication year, a range condition, and a B+Tree; in a library, shelves in year order. For books containing database, it is the terms in the text, an intersection of terms, and an inverted index; in a library, a subject index or a back-of-book index. For books like this one, it is an embedding, k-NN by cosine, and HNSW or IVF; in a library, it is close to browsing a subject shelf.",
            "cols": ["Identify one", "Narrow by range", "Search by term", "Find similar"],
            "rows": [
                (("Information Need", "what am I after?"), [["the book with", "this ISBN"], ["books from", "2020–2025"], ["books with", "“database”"], ["books like", "this one"]]),
                (("Representation", "how is it written?"), [["ISBN"], ["pub. year"], ["terms in text"], ["embedding"]]),
                (("Retrieval Model", "what is a match?"), [["exact match"], ["range"], ["intersect", "terms"], ["k-NN", "(cosine)"]]),
                (("Access Method", "how to go fast?"), [["hash /", "B+Tree"], ["B+Tree"], ["inverted", "index"], ["HNSW / IVF"]]),
                (("In a library", "same role"), [["look it up in", "the catalog"], ["year-ordered", "shelves"], ["subject or", "book index"], ["browse a", "subject shelf"]]),
            ],
            "note": "A framing for this article, not a standard taxonomy. The library row pairs tools with similar roles",
        },
    },
}


def main() -> None:
    for lang, t in T.items():
        out = OUT if lang == "ja" else OUT / "en"
        access_paths(t["access"], out / "access-paths.svg")
        index_and_buffer_pool(t["bp"], out / "index-and-buffer-pool.svg")
        hash_index(t["hash"], out / "hash-index.svg")
        bplus_tree(t["bpt"], out / "bplus-tree.svg")
        skip_list(t["skip"], out / "skip-list.svg")
        radix_tree(t["radix"], out / "radix-tree.svg")
        inverted_index(t["inv"], out / "inverted-index.svg")
        hops = vector_search(t["vec"], out / "vector-search.svg")
        layers(t["layers"], out / "layers.svg")
        selection(t["select"], out / "index-selection.svg")
        row_index_vs_summary(t["brin"], out / "row-index-vs-summary.svg")
        library_tradeoff(t["tradeoff"], out / "library-tradeoff.svg")
        recall_at_k(t["recall"], out / "recall-at-k.svg")
    print("HNSW hops per layer:", hops)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
