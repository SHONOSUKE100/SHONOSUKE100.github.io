"""Generate the figures for "情報はどこまで小さくできるのか" (Japanese, and English under en/) as SVG.

Run: python3 experiments/how-small-can-information-become/figures.py (standard library only).
Run simulate.py first; the typical-set figure reads typical.csv, and the Shannon figure reads
shannon1951_table1.csv (values transcribed from Shannon 1951, Table I and Section 6).

Curves are computed from their formulas, and the numbers printed on each figure are computed
here too, with asserts for the values the article quotes.
"""
from __future__ import annotations

import csv
import math
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "public/images/writings/how-small-can-information-become"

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
MONO = 'Menlo, "SFMono-Regular", Consolas, monospace'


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
    .s {{ font-size: 25px; fill: {SUB}; }}
    .t {{ font-size: 23px; fill: {SUB}; }}
    .mono {{ font-family: {MONO}; font-size: 26px; }}
    .monob {{ font-family: {MONO}; font-size: 28px; font-weight: 700; }}
  </style>
  <rect width="{width}" height="{height}" fill="{BG}"/>
"""

    def add(self, s: str) -> None:
        self.parts.append("  " + s)

    def text(self, x, y, s, cls="m", anchor="start", color=None):
        style = f' style="fill:{color}"' if color else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{style}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill=WHITE, stroke=INK, rx=10, sw=2.5, dash=None, opacity=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' fill-opacity="{opacity}"' if opacity is not None else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{o} stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, color=INK, width=2.5, dash=None, end=None, start=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = (f' marker-end="url(#arrow-{end})"' if end else "") + (f' marker-start="url(#arrow-{start})"' if start else "")
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{d}{m}/>')

    def path(self, d, color=INK, width=3, fill="none", dash=None, opacity=None):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' fill-opacity="{opacity}"' if opacity is not None else ""
        self.add(f'<path d="{d}" fill="{fill}"{o} stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"{da}/>')

    def circle(self, cx, cy, r, fill=WHITE, stroke=INK, sw=2.5):
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def save(self, name: str) -> None:
        out = OUT if LANG == "ja" else OUT / "en"
        out.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(self.head + "\n".join(self.parts) + "\n</svg>\n", encoding="utf-8")


class Plot:
    """A rectangle of the SVG mapped to data coordinates, with axes and ticks."""

    def __init__(self, s: Svg, box, xr, yr):
        self.s, (self.x0, self.y0, self.x1, self.y1), self.xr, self.yr = s, box, xr, yr

    def X(self, x):
        return self.x0 + (x - self.xr[0]) / (self.xr[1] - self.xr[0]) * (self.x1 - self.x0)

    def Y(self, y):
        return self.y1 - (y - self.yr[0]) / (self.yr[1] - self.yr[0]) * (self.y1 - self.y0)

    def axes(self, xticks, yticks, xlabel, ylabel, xfmt=str, yfmt=str):
        s = self.s
        for v in yticks:
            s.line(self.x0, self.Y(v), self.x1, self.Y(v), FADED, 1.5)
            s.text(self.x0 - 12, self.Y(v) + 8, yfmt(v), "t", "end")
        for v in xticks:
            s.line(self.X(v), self.y1, self.X(v), self.y1 + 8, SUB, 2)
            s.text(self.X(v), self.y1 + 36, xfmt(v), "t", "middle")
        s.line(self.x0, self.y1, self.x1, self.y1, INK, 2.5)
        s.line(self.x0, self.y0, self.x0, self.y1, INK, 2.5)
        s.text((self.x0 + self.x1) / 2, self.y1 + 74, xlabel, "s", "middle")
        s.text(self.x0, self.y0 - 22, ylabel, "s")

    def curve(self, f, a, b, n=400, color=INK, width=3.5, dash=None):
        pts = [(a + (b - a) * i / n) for i in range(n + 1)]
        d = "M" + " L".join(f"{self.X(x):.1f},{self.Y(f(x)):.1f}" for x in pts)
        self.s.path(d, color, width, dash=dash)

    def dot(self, x, y, color=AMBER, r=8):
        self.s.circle(self.X(x), self.Y(y), r, color, WHITE, 2.5)


def H2(p: float) -> float:
    return -sum(x * math.log2(x) for x in (p, 1 - p) if x > 0)


def cross(p: float, q: float) -> float:
    return -(p * math.log2(q) + (1 - p) * math.log2(1 - q))


LANG = "ja"


def tr(ja, en):
    """Pick the Japanese or English version of a label for the figure being drawn."""
    return ja if LANG == "ja" else en


def text_width(s: str, size: float) -> float:
    return sum(size * (1.0 if ord(c) > 0x2E80 else 0.6) for c in s)


# --------------------------------------------------------------------------- figure 1

def regularity():
    a = "01" * 16
    b = "10110010001101011001110010100110"
    assert len(a) == len(b) == 32
    s = Svg(1080, 520, tr("規則性のあるビット列と、規則が見つかりにくいビット列", "A bit string with a pattern, and one without an obvious pattern"),
            tr("どちらも32ビット。上の 0101…01 は「01 を16回」という短い説明で書き直せる。下の 1011…0110 には、同じような短い規則がすぐには見つからない。", "Both are 32 bits. The top string, 0101…01, can be rewritten as the short description “01, 16 times.” The bottom string, 1011…0110, has no equally short rule that is easy to spot."))
    W = 30
    for r, (bits, label, note, short) in enumerate([(a, "A", tr("01 を16回くり返す", "repeat 01 sixteen times"), "01 × 16"), (b, "B", tr("短い規則がすぐには見つからない", "no short rule is easy to spot"), "?")]):
        y = 70 + r * 220
        s.text(40, y + 34, label, "h")
        for i, c in enumerate(bits):
            x = 90 + i * W
            s.rect(x, y, W - 4, 48, TEAL_BG if c == "1" else WHITE, TEAL if c == "1" else LINE, rx=4, sw=2)
            s.text(x + (W - 4) / 2, y + 34, c, "mono", "middle")
        s.line(90 + 32 * W / 2, y + 62, 90 + 32 * W / 2, y + 104, SUB, 2.5, end="sub")
        s.rect(90 + 32 * W / 2 - 110, y + 110, 220, 56, AMBER_BG if r == 0 else WHITE, AMBER if r == 0 else LINE, sw=2.5, dash=None if r == 0 else "8 6")
        s.text(90 + 32 * W / 2, y + 148, short, "monob", "middle", AMBER if r == 0 else SUB)
        s.text(90 + 32 * W / 2 + 130, y + 147, note, "s")
    s.text(40, 500, tr("どちらも同じ32ビット。短く書き直せるかどうかは、規則性で決まる", "Same 32 bits. Whether they can be rewritten shorter depends on regularity"), "s")
    s.save("regularity.svg")


# --------------------------------------------------------------------------- figure 2

def self_information():
    s = Svg(1080, 700, tr("確率と自己情報量", "Probability and self-information"),
            tr("横軸が事象の確率 p、縦軸が自己情報量 −log₂ p（ビット）。p = 1 で 0、p = 0.9 で約 0.15、p = 0.5 で 1、p = 0.25 で 2、p = 0.1 で約 3.32。確率が小さいほど急に大きくなる。", "The horizontal axis is the probability p of an event, the vertical axis its self-information −log₂ p in bits. It is 0 at p = 1, about 0.15 at p = 0.9, 1 at p = 0.5, 2 at p = 0.25, and about 3.32 at p = 0.1. The smaller the probability, the faster it grows."))
    pl = Plot(s, (130, 80, 1020, 560), (0, 1), (0, 5))
    pl.axes([0, 0.25, 0.5, 0.75, 1], [0, 1, 2, 3, 4, 5], tr("事象の確率 p", "probability of the event, p"), tr("自己情報量 −log₂ p（ビット）", "self-information −log₂ p (bits)"),
            xfmt=lambda v: f"{v:g}")
    pl.curve(lambda p: -math.log2(p), 1 / 32, 1)
    marks = [(1.0, tr("必ず表：0", "certain: 0"), -8, -24, "end"), (0.9, tr("表 90% の表：0.15", "heads on a 90% coin: 0.15"), 89, -96, "end"), (0.5, tr("公平なコイン：1", "fair coin: 1"), -16, 40, "end"),
             (0.25, tr("確率 1/4：2", "probability 1/4: 2"), 16, -14, "start"), (0.1, tr("表 90% の裏：3.32", "tails on a 90% coin: 3.32"), 18, -10, "start")]
    for p, label, dx, dy, anc in marks:
        v = -math.log2(p)
        pl.dot(p, v)
        s.text(pl.X(p) + dx, pl.Y(v) + dy, label, "s", anc, INK)
    s.line(pl.X(0.9) + 3, pl.Y(-math.log2(0.9)) - 12, pl.X(0.9) + 20, pl.Y(-math.log2(0.9)) - 84, SUB, 1.5)
    assert abs(-math.log2(0.1) - 3.3219) < 1e-4 and abs(-math.log2(0.9) - 0.1520) < 1e-4
    s.save("self-information.svg")


# --------------------------------------------------------------------------- figure 3

def binary_entropy():
    s = Svg(1080, 700, tr("二値エントロピー", "Binary entropy"),
            tr("横軸が表の出る確率 p、縦軸がエントロピー H(p)（ビット）。p = 0.5 で最大値 1、p = 0.75 で 0.811、p = 0.9 で 0.469、p = 0.99 で 0.081、p = 0 と 1 で 0。", "The horizontal axis is the probability p of heads, the vertical axis the entropy H(p) in bits. It peaks at 1 when p = 0.5, and is 0.811 at p = 0.75, 0.469 at p = 0.9, 0.081 at p = 0.99, and 0 at p = 0 and 1."))
    pl = Plot(s, (130, 80, 1020, 560), (0, 1), (0, 1.1))
    pl.axes([0, 0.25, 0.5, 0.75, 1], [0, 0.25, 0.5, 0.75, 1], tr("表が出る確率 p", "probability of heads, p"), tr("エントロピー H(p)（ビット）", "entropy H(p) (bits)"),
            xfmt=lambda v: f"{v:g}", yfmt=lambda v: f"{v:g}")
    pl.curve(H2, 0.0005, 0.9995)
    table = {0.5: 1.000, 0.75: 0.811, 0.9: 0.469, 0.99: 0.081, 1.0: 0.0}
    offsets = {0.5: (0, -24, "middle"), 0.75: (16, -12, "start"), 0.9: (16, -10, "start"), 0.99: (-14, -8, "end"), 1.0: (-14, -12, "end")}
    for p, v in table.items():
        assert abs(H2(p) - v) < 5e-4, (p, H2(p))
        pl.dot(p, v)
        dx, dy, anc = offsets[p]
        s.text(pl.X(p) + dx, pl.Y(v) + dy, f"{v:.3f}", "s", anc, INK)
    s.save("binary-entropy.svg")


# --------------------------------------------------------------------------- figure 4

def prefix_code():
    rows = [("A", 0.5, "00", "0"), ("B", 0.25, "01", "10"), ("C", 0.125, "10", "110"), ("D", 0.125, "11", "111")]
    fixed = sum(p * len(f) for _, p, f, _ in rows)
    var = sum(p * len(v) for _, p, _, v in rows)
    ent = -sum(p * math.log2(p) for _, p, _, _ in rows)
    assert fixed == 2 and var == 1.75 and ent == 1.75
    s = Svg(1080, 720, tr("固定長符号と可変長符号", "Fixed-length and variable-length codes"),
            tr("A、B、C、D の確率は 1/2、1/4、1/8、1/8。固定長では1文字2ビット。可変長符号 0、10、110、111 では平均1.75ビットで、エントロピーと一致する。右は可変長符号の二分木で、文字は葉にしかないので、どの符号もほかの符号の先頭部分にならない。", "A, B, C, and D have probabilities 1/2, 1/4, 1/8, and 1/8. A fixed-length code uses 2 bits per letter. The variable-length code 0, 10, 110, 111 averages 1.75 bits, equal to the entropy. On the right is the binary tree of the variable-length code. Letters sit only at leaves, so no codeword is the start of another."))
    cols = [70, 190, 340, 520]
    heads = tr(["文字", "確率", "固定長", "可変長"], ["Letter", "Prob.", "Fixed", "Variable"])
    for x, h in zip(cols, heads):
        s.text(x, 70, h, "s", "middle" if x > 70 else "start")
    for i, (c, p, f, v) in enumerate(rows):
        y = 100 + i * 78
        s.rect(40, y, 560, 64, WHITE, LINE, rx=8, sw=2)
        s.text(70, y + 43, c, "b")
        s.text(190, y + 43, f"{p:g}", "m", "middle")
        s.text(340, y + 43, f, "mono", "middle", SUB)
        s.text(520, y + 43, v, "monob", "middle", AMBER)
    s.text(40, 470, tr("平均符号長", "Average length"), "s")
    s.text(340, 470, tr(f"{fixed:g} ビット", f"{fixed:g} bits"), "m", "middle", SUB)
    s.text(520, 470, tr(f"{var:g} ビット", f"{var:g} bits"), "b", "middle", AMBER)
    s.text(40, 640, tr("可変長の平均 = 0.5×1 + 0.25×2 + 0.125×3 + 0.125×3 = 1.75 ビット", "Variable average = 0.5×1 + 0.25×2 + 0.125×3 + 0.125×3 = 1.75 bits"), "s")
    s.text(40, 682, tr("エントロピー H も 1.75 ビットで、平均符号長と一致する", "The entropy H is also 1.75 bits, equal to the average length"), "s")

    # binary tree: left edge = 0, right edge = 1
    nodes = {"": (820, 110), "1": (900, 220), "11": (960, 330)}
    leaves = {"0": (740, 220, "A"), "10": (840, 330, "B"), "110": (900, 440, "C"), "111": (1020, 440, "D")}
    edges = [("", "0"), ("", "1"), ("1", "10"), ("1", "11"), ("11", "110"), ("11", "111")]
    pos = {**{k: v for k, v in nodes.items()}, **{k: (x, y) for k, (x, y, _) in leaves.items()}}
    for a, b in edges:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        s.line(x1, y1, x2, y2, SUB, 2.5)
        s.text((x1 + x2) / 2 + (-22 if b[-1] == "0" else 14), (y1 + y2) / 2 - 4, b[-1], "mono", "middle", SUB)
    for x, y in nodes.values():
        s.circle(x, y, 12, WHITE, INK, 2.5)
    for code, (x, y, c) in leaves.items():
        s.rect(x - 30, y - 28, 60, 56, AMBER_BG, AMBER, rx=8)
        s.text(x, y + 10, c, "b", "middle")
    s.text(880, 516, tr("文字は葉にだけ置く", "Letters sit only at leaves"), "s", "middle")
    s.text(880, 552, tr("→ どの符号も、別の符号の", "→ no codeword is the"), "s", "middle")
    s.text(880, 586, tr("先頭部分にならない", "start of another"), "s", "middle")
    s.save("prefix-code.svg")


# --------------------------------------------------------------------------- figure 5

def typical_set():
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader((HERE / "typical.csv").open())]
    band = [r for r in rows if 870 <= r["heads"] <= 930]
    mass = sum(r["prob_total"] for r in band)
    log2_count = math.log2(sum(2 ** (r["log2_count"] - 500) for r in band)) + 500
    assert 0.998 < mass < 0.999 and 552 < log2_count < 554
    s = Svg(1080, 1060, tr("表が90%のコインを1,000回投げたときの系列の数と確率", "Number and probability of sequences for 1,000 flips of a 90% heads coin"),
            tr("横軸は1,000回のうち表が出た回数。上は、その回数になる系列の数を log₂ で表したもので、500回で最大の約995になる。下は、その回数になる確率の合計で、900回の付近に集中する。900回ちょうどの系列は約2の464乗通り。表が870〜930回の範囲には確率の99.87%が入るが、系列の数は約2の553乗で、全体の2の1000乗のごく一部にすぎない。", "The horizontal axis is the number of heads in 1,000 flips. The top panel shows, on a log₂ scale, how many sequences have that many heads; it peaks at about 2^995 at 500 heads. The bottom panel shows the total probability of that many heads, which is concentrated near 900. There are about 2^464 sequences with exactly 900 heads. The range of 870 to 930 heads holds 99.87% of the probability but only about 2^553 sequences, a tiny fraction of all 2^1000."))
    top = Plot(s, (130, 90, 1020, 400), (0, 1000), (0, 1000))
    top.axes([0, 200, 400, 600, 800, 1000], [0, 250, 500, 750, 1000], "", tr("その回数になる系列の数", "number of sequences with that many heads"), yfmt=lambda v: f"2^{v}")
    s.rect(top.X(870), top.y0, top.X(930) - top.X(870), top.y1 - top.y0, AMBER_BG, AMBER_BG, rx=0, sw=0, opacity=0.9)
    top.curve(lambda k: max(0.0, (math.lgamma(1001) - math.lgamma(k + 1) - math.lgamma(1001 - k)) / math.log(2)), 0, 1000, 1000)
    s.text(top.X(500), top.Y(995) + 44, tr("500回：約 2^995 通り", "500 heads: about 2^995"), "s", "middle", INK)
    c900 = math.log2(math.comb(1000, 900))
    s.circle(top.X(900), top.Y(c900), 7, AMBER, WHITE, 2)
    s.text(top.X(900) - 18, top.Y(c900) - 6, tr(f"900回：約 2^{c900:.0f} 通り", f"900 heads: about 2^{c900:.0f}"), "s", "end", INK)

    bot = Plot(s, (130, 520, 1020, 800), (0, 1000), (0, 0.05))
    bot.axes([0, 200, 400, 600, 800, 1000], [0, 0.025, 0.05], tr("1,000回のうち表が出た回数", "number of heads in 1,000 flips"), tr("その回数になる確率の合計", "total probability of that many heads"), yfmt=lambda v: f"{v:g}")
    s.rect(bot.X(870), bot.y0, bot.X(930) - bot.X(870), bot.y1 - bot.y0, AMBER_BG, AMBER_BG, rx=0, sw=0, opacity=0.9)
    d = "M" + " L".join(f"{bot.X(r['heads']):.1f},{bot.Y(r['prob_total']):.1f}" for r in rows if r["heads"] >= 800)
    s.path(f"M{bot.X(0):.1f},{bot.Y(0):.1f} L{bot.X(800):.1f},{bot.Y(0):.1f} " + d[1:].replace("M", "L"), INK, 3.5)
    s.text(bot.X(860) - 10, bot.Y(0.03), tr("870〜930回に確率の 99.87%", "99.87% of probability in 870–930"), "s", "end", AMBER)
    s.text(40, 940, tr(f"870〜930回の系列は約 2^{log2_count:.0f} 通りで、全体 2^1000 通りの 2^−{1000 - log2_count:.0f} にすぎない", f"About 2^{log2_count:.0f} sequences have 870–930 heads, just 2^−{1000 - log2_count:.0f} of all 2^1000"), "s")
    s.text(40, 980, tr("1つの系列として最も起こりやすいのは、すべて表（確率 2^−152）。", "The single most likely sequence is all heads (probability 2^−152)."), "s")
    s.text(40, 1020, tr("しかし、そういう系列は1つしかないので、全体の確率にはほとんど効かない", "But there is only one such sequence, so it barely affects the total"), "s")
    s.save("typical-set.svg")


# --------------------------------------------------------------------------- figure 6

def shannon_prediction():
    rows = [r for r in csv.reader((HERE / "shannon1951_table1.csv").open()) if r and not r[0].startswith("#")][1:]
    data = [(int(c), float(v)) for c, v, _, _ in rows]
    s = Svg(1080, 1060, tr("シャノンの予測実験と、文脈の長さによる初回正解の変化", "Shannon’s prediction experiment, and first-guess success by context length"),
            tr("上は実験の流れ。それまでの文字を見て次の文字を推測し、外れたら正解するまで推測を続け、何回目で当たったかを記録する。下は Shannon 1951 の Table I の1行目で、100個のサンプルのうち1回目の推測で正解した数。見えている文字数が0のとき18.2、1のとき29.2、2のとき36、14のとき60、99のとき80。", "Top: the procedure. Seeing the text so far, the subject guesses the next letter, keeps guessing until right, and the number of the successful guess is recorded. Bottom: row 1 of Table I in Shannon 1951, the number of first-guess successes out of 100 samples. It is 18.2 with 0 letters known, 29.2 with 1, 36 with 2, 60 with 14, and 80 with about 100."))
    steps = tr([("それまでの文字", "…IN THE EAS"), ("次の1文字を推測", "T？"), ("当たるまで続ける", "外れたら次の候補"), ("何回目かを記録", "1, 1, 3, 1, …")], [("Text so far", "…IN THE EAS"), ("Guess next", "T?"), ("Until right", "else guess again"), ("Record the try", "1, 1, 3, 1, …")])
    for i, (h, sub) in enumerate(steps):
        x = 40 + i * 255
        w = 235
        s.rect(x, 60, w, 120, BLUE_BG if i else WHITE, BLUE if i else LINE, sw=2.5)
        s.text(x + w / 2, 106, h, "m", "middle")
        s.text(x + w / 2, 152, sub, "mono" if i == 0 else "t", "middle", INK if i == 0 else SUB)
        if i < 3:
            s.line(x + w + 2, 120, x + 255 - 2, 120, INK, 2.5, end="ink")
    s.text(40, 226, tr("例文は説明用に作ったもので、論文中の文章ではない。論文では空白を含む27種類の記号を使った", "Sample text made up for illustration. The paper used 27 symbols, incl. space"), "t")

    pl = Plot(s, (130, 330, 1020, 780), (0, 17), (0, 100))
    X = lambda c: c if c <= 15 else 16.5  # noqa: E731  (column 100 shown after a gap)
    s.line(pl.X(15.6), pl.y1 - 12, pl.X(15.9), pl.y1 + 12, INK, 2.5)
    for v in [0, 25, 50, 75, 100]:
        s.line(pl.x0, pl.Y(v), pl.x1, pl.Y(v), FADED, 1.5)
        s.text(pl.x0 - 12, pl.Y(v) + 8, f"{v}", "t", "end")
    for c in [1, 3, 5, 7, 9, 11, 13, 15, 100]:
        s.line(pl.X(X(c)), pl.y1, pl.X(X(c)), pl.y1 + 8, SUB, 2)
        s.text(pl.X(X(c)), pl.y1 + 36, str(c - 1), "t", "middle")
    s.line(pl.x0, pl.y1, pl.x1, pl.y1, INK, 2.5)
    s.line(pl.x0, pl.y0, pl.x0, pl.y1, INK, 2.5)
    s.text((pl.x0 + pl.x1) / 2, pl.y1 + 74, tr("被験者に見えていた直前の文字数", "number of preceding letters the subject could see"), "s", "middle")
    s.text(pl.x0, pl.y0 - 22, tr("1回目の推測で当たった数（100サンプル中）", "correct on the first guess (out of 100 samples)"), "s")
    pts = [(X(c), v) for c, v in data if c <= 15]
    s.path("M" + " L".join(f"{pl.X(x):.1f},{pl.Y(y):.1f}" for x, y in pts), INK, 3)
    for c, v in data:
        measured = c >= 3
        s.circle(pl.X(X(c)), pl.Y(v), 8, AMBER if measured else WHITE, AMBER if measured else INK, 2.5)
    s.text(pl.X(X(100)), pl.Y(80) - 20, "80", "s", "middle", INK)
    s.text(pl.X(1) + 16, pl.Y(18.2) + 8, "18.2", "t", "start", INK)
    s.circle(150, 920, 8, WHITE, INK, 2.5)
    s.text(170, 928, tr("文字と2文字の組の頻度表から計算した値（実験ではない）", "calculated from letter and digram tables (not measured)"), "t")
    s.circle(150, 960, 8, AMBER, AMBER, 2.5)
    s.text(170, 968, tr("被験者1人による実験の値", "measured, with one subject"), "t")
    s.text(40, 1030, tr("出典：Shannon (1951), Table I の1行目。99 は Table I の列 100（直前の約100文字）", "Source: Shannon (1951), Table I, row 1. 99 = column 100 (~100 letters known)"), "t")
    s.save("shannon-prediction.svg")


# --------------------------------------------------------------------------- figure 7

def cross_entropy():
    P = 0.9
    s = Svg(1080, 760, tr("真の分布を固定したときのクロスエントロピー", "Cross-entropy with the true distribution fixed"),
            tr("真の分布は表 0.9。横軸はモデルが見積もる表の確率 q、縦軸は1回あたりの平均符号長（ビット）。曲線がクロスエントロピー H(P,Q)、破線がエントロピー H(P) = 0.469。両者の差が KL ダイバージェンスで、q = 0.9 で 0 になる。q = 0.7 で 0.637、q = 0.5 で 1.000。", "The true distribution is heads 0.9. The horizontal axis is the model’s estimate q of heads, the vertical axis the average code length per flip in bits. The curve is the cross-entropy H(P,Q); the dashed line is the entropy H(P) = 0.469. The gap between them is the KL divergence, which is 0 at q = 0.9. The cross-entropy is 0.637 at q = 0.7 and 1.000 at q = 0.5."))
    pl = Plot(s, (130, 80, 1020, 580), (0, 1), (0, 2.5))
    pl.axes([0, 0.25, 0.5, 0.75, 1], [0, 0.5, 1, 1.5, 2, 2.5], tr("モデルが見積もる表の確率 q", "model’s estimate of heads, q"), tr("1回あたりの平均符号長（ビット）", "average code length per flip (bits)"),
            xfmt=lambda v: f"{v:g}", yfmt=lambda v: f"{v:g}")
    lo, hi = 0.15, 0.995
    n = 300
    qs = [lo + (hi - lo) * i / n for i in range(n + 1)]
    upper = " L".join(f"{pl.X(q):.1f},{pl.Y(min(cross(P, q), 2.5)):.1f}" for q in qs)
    lower = " L".join(f"{pl.X(q):.1f},{pl.Y(H2(P)):.1f}" for q in reversed(qs))
    s.path(f"M{upper} L{lower} Z", AMBER_BG, 0, fill=AMBER_BG)
    s.line(pl.X(0), pl.Y(H2(P)), pl.X(1), pl.Y(H2(P)), TEAL, 3, dash="10 8")
    pl.curve(lambda q: min(cross(P, q), 2.5), lo, hi)
    for q, v in [(0.9, 0.469), (0.7, 0.637), (0.5, 1.000)]:
        assert abs(cross(P, q) - v) < 5e-4
        pl.dot(q, cross(P, q))
    s.text(pl.X(0.9) - 10, pl.Y(0.469) + 46, tr("q = 0.9：0.469", "q = 0.9: 0.469"), "s", "middle", INK)
    s.text(pl.X(0.7) + 14, pl.Y(0.637) - 18, tr("q = 0.7：0.637", "q = 0.7: 0.637"), "s", "start", INK)
    s.text(pl.X(0.5) + 16, pl.Y(1.0) - 14, tr("q = 0.5：1.000", "q = 0.5: 1.000"), "s", "start", INK)
    s.line(pl.X(0.5), pl.Y(H2(P)) - 4, pl.X(0.5), pl.Y(1.0) + 12, AMBER, 2.5, start="amber", end="amber")
    s.text(pl.X(0.5) - 14, pl.Y(0.75) + 8, "KL = 0.531", "s", "end", AMBER)
    s.text(pl.X(0.02), pl.Y(H2(P)) + 34, tr("エントロピー H(P) = 0.469（下限）", "entropy H(P) = 0.469 (lower bound)"), "s", "start", TEAL)
    s.text(40, 700, tr("曲線とエントロピーの差（色の部分）が KL ダイバージェンス", "The gap between the curve and the entropy (shaded) is the KL divergence"), "s")
    s.text(40, 740, tr("q = 0.9、つまりモデルが真の分布と一致するときだけ 0 になる", "It is 0 only at q = 0.9, when the model matches the true distribution"), "s")
    s.save("cross-entropy.svg")


# --------------------------------------------------------------------------- figure 8

def arithmetic_coding():
    probs = [("A", 0.5), ("B", 0.3), ("C", 0.2)]
    s = Svg(1080, 760, tr("算術符号化：文字列を区間で表す", "Arithmetic coding: a string as an interval"),
            tr("1段目で区間 [0, 1) を A [0, 0.5)、B [0.5, 0.8)、C [0.8, 1) に分ける。2段目で A の区間を同じ比率で分けると、AB は [0.25, 0.4)。3段目で AB をさらに分けると、ABC は [0.37, 0.4)。区間の幅は文字列の確率と同じで、AB は 0.15、ABC は 0.03。", "First, [0, 1) is split into A [0, 0.5), B [0.5, 0.8), and C [0.8, 1). Splitting A’s interval in the same proportions gives AB = [0.25, 0.4). Splitting that again gives ABC = [0.37, 0.4). An interval’s width equals the string’s probability: 0.15 for AB, 0.03 for ABC."))
    X0, X1 = 80, 1000
    levels = [("", 0.0, 1.0), ("A", 0.0, 0.5), ("AB", 0.25, 0.4)]
    ys = [90, 310, 530]
    for li, ((prefix, lo, hi), y) in enumerate(zip(levels, ys)):
        width = hi - lo
        s.text(40, y - 22, (tr("区間 [0, 1)", "The interval [0, 1)") if li == 0 else tr(f"「{prefix}」の区間 [{lo:g}, {hi:g}) を拡大", f"Zoom into {prefix}: [{lo:g}, {hi:g})")), "s")
        cur = lo
        for c, p in probs:
            a, b = cur, cur + width * p
            xa, xb = X0 + (a - lo) / width * (X1 - X0), X0 + (b - lo) / width * (X1 - X0)
            chosen = li < 2 and prefix + c == levels[li + 1][0]
            final = li == 2 and c == "C"
            hl = chosen or final
            s.rect(xa, y, xb - xa, 80, AMBER_BG if hl else WHITE, AMBER if hl else INK, rx=0, sw=3 if hl else 2)
            s.text((xa + xb) / 2, y + 50, prefix + c, "b" if hl else "m", "middle")
            s.text(xa, y + 112, f"{a:.4g}", "t", "middle")
            if c == "C":
                s.text(xb, y + 112, f"{b:.4g}", "t", "middle")
            if chosen:
                s.line(xa, y + 124, X0, ys[li + 1] - 44, AMBER, 2, dash="6 6")
                s.line(xb, y + 124, X1, ys[li + 1] - 44, AMBER, 2, dash="6 6")
            cur = b
    assert abs(0.5 * 0.3 - 0.15) < 1e-12 and abs(0.25 + 0.15 * 0.8 - 0.37) < 1e-12
    s.text(40, 690, tr("区間の幅 = 文字列の確率。AB は 0.5 × 0.3 = 0.15、ABC は 0.5 × 0.3 × 0.2 = 0.03", "Width = probability. AB: 0.5 × 0.3 = 0.15; ABC: 0.5 × 0.3 × 0.2 = 0.03"), "s")
    s.text(40, 730, tr(f"幅 w の区間を指すのに必要なのは、およそ −log₂ w ビット（ABC なら約 {-math.log2(0.03):.2f} ビット）", f"Pointing into an interval of width w takes about −log₂ w bits ({-math.log2(0.03):.2f} for ABC)"), "s")
    s.save("arithmetic-coding.svg")


def main() -> None:
    global LANG
    for LANG in ("ja", "en"):
        regularity()
        self_information()
        binary_entropy()
        prefix_code()
        typical_set()
        shannon_prediction()
        cross_entropy()
        arithmetic_coding()
    print("wrote", OUT, "and", OUT / "en")


if __name__ == "__main__":
    main()
