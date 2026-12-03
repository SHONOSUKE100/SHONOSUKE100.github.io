"""Generate the article's SVG charts in Japanese and English.

Run: python3 figures.py (standard library only). It reads sin_fit.json and word_arithmetic.json,
so run sin_fit.py and word_arithmetic.py first if you change the experiments.
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(__file__).resolve().parents[2] / "public/images/writings/learning-without-formulas"

BG = "#F4F6F8"
INK = "#26323D"
SUB = "#52606D"
GRID = "#D5DCE3"
TEAL = "#0F766E"
AMBER = "#B45309"
BLUE = "#1D4E89"
TARGET = "#94A3B8"


class Svg:
    def __init__(self, width: int, height: int, title: str, desc: str):
        self.width, self.height = width, height
        self.parts: list[str] = []
        self.head = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">{escape(title)}</title>
  <desc id="desc">{escape(desc)}</desc>
  <defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{AMBER}"/></marker></defs>
  <style>
    text {{ font-family: "Hiragino Sans", "Noto Sans CJK JP", "Noto Sans JP", "Helvetica Neue", Arial, sans-serif; fill: {INK}; }}
    .h {{ font-size: 30px; font-weight: 700; }}
    .m {{ font-size: 26px; }}
    .s {{ font-size: 22px; fill: {SUB}; }}
    .halo {{ paint-order: stroke; stroke: {BG}; stroke-width: 8px; stroke-linejoin: round; }}
  </style>
  <rect width="{width}" height="{height}" fill="{BG}"/>
"""

    def add(self, s: str) -> None:
        self.parts.append("  " + s)

    def text(self, x, y, s, cls="m", anchor="start", color=None, halo=False):
        style = f' style="fill:{color}"' if color else ""
        klass = cls + (" halo" if halo else "")
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" class="{klass}" text-anchor="{anchor}"{style}>{escape(s)}</text>')

    def line(self, x1, y1, x2, y2, color=GRID, width=2, dash=None, arrow=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = ' marker-end="url(#arrow)"' if arrow else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{d}{m}/>')

    def polyline(self, points, color, width=3, dash=None, opacity=1.0):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.add(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" opacity="{opacity}"{d}/>')

    def circle(self, x, y, r, fill, stroke=BG, sw=3):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.head + "\n".join(self.parts) + "\n</svg>\n", encoding="utf-8")


class Panel:
    """Maps data coordinates (x in [-pi, pi], y in [lo, hi]) to a rectangle in the SVG."""

    count = 0

    def __init__(self, svg: Svg, x0, y0, w, h, lo=-1.3, hi=1.3):
        self.svg, self.x0, self.y0, self.w, self.h, self.lo, self.hi = svg, x0, y0, w, h, lo, hi
        Panel.count += 1
        self.clip = f"panel{Panel.count}"
        svg.add(f'<clipPath id="{self.clip}"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="10"/></clipPath>')
        svg.add(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#FFFFFF" stroke="{GRID}" stroke-width="2" rx="10"/>')
        svg.line(x0, self.py(0), x0 + w, self.py(0), GRID, 2)

    def px(self, x):
        return self.x0 + (x + 3.14159265) / (2 * 3.14159265) * self.w

    def py(self, y):
        return self.y0 + (self.hi - y) / (self.hi - self.lo) * self.h

    def curve(self, xs, ys, color, width=3, dash=None, opacity=1.0):
        self.svg.add(f'<g clip-path="url(#{self.clip})">')
        self.svg.polyline([(self.px(x), self.py(y)) for x, y in zip(xs, ys)], color, width, dash, opacity)
        self.svg.add('</g>')

    def bends(self, xs, ys, bends, color=AMBER):
        for b in bends:
            i = min(range(len(xs)), key=lambda k: abs(xs[k] - b))
            self.svg.circle(self.px(xs[i]), self.py(ys[i]), 8, color)


T = {
    "ja": {
        "parts": ("折れ目を1つ足すたびに、線が曲がる", "1本の直線から始めて、ReLU のニューロンを1つ足すごとに折れ目が1つ増える。2つ足すと sin(x) に近い折れ線になる。手で係数を決めた説明用の図。",
                  "直線から始める", "ニューロンを1つ足す", "もう1つ足す", "sin(x)", "ニューロンの出力の和", "新しい折れ目"),
        "widths": ("ニューロンの数を増やすと、折れ線が曲線に近づく", "ニューロンが1個、2個、8個、32個のネットワークで sin(x) を学習した結果。数が増えるほど折れ目が増え、誤差が小さくなる。",
                   "{n} 個", "誤差 {mse}"),
        "training": ("学習が進むと、折れ目が自分で動く", "8個のニューロンのネットワークを学習させたときの途中経過。最初はばらばらだった折れ線が、学習が進むと折れ目の位置を変えながら sin(x) に重なっていく。",
                     "{s} 回目"),
        "pca": ("国と首都の関係は、ほぼ同じ向きの矢印になる", "日本語の単語ベクトルで、国と首都の7組を主成分分析で2次元に写した図。国から首都への矢印が、どの組でもほぼ同じ向きを向く。",
                "国", "首都"),
    },
    "en": {
        "parts": ("Each neuron adds one bend", "Starting from a straight line, every ReLU neuron added puts one more bend in it. With two added, the polyline is close to sin(x). Coefficients chosen by hand for illustration.",
                  "Start with a line", "Add one neuron", "Add another", "sin(x)", "Sum of neuron outputs", "New bend"),
        "widths": ("More neurons, closer to the curve", "Networks with 1, 2, 8, and 32 neurons trained on sin(x). More neurons give more bends and a smaller error.",
                   "{n} neuron{plural}", "error {mse}"),
        "training": ("As training goes on, the bends move by themselves", "Snapshots of an 8-neuron network during training. The polyline starts scattered and moves its bends until it lies on sin(x).",
                     "step {s}"),
        "pca": ("Country-to-capital becomes nearly the same arrow", "English word vectors for seven country and capital pairs, projected to two dimensions with PCA. The arrow from each country to its capital points in nearly the same direction.",
                "Country", "Capital"),
    },
}


def parts_chart(t, data, path):
    """Hand-built illustration: a line, then one ReLU bend added at a time, approaching sin(x)."""
    s = Svg(1600, 560, t[0], t[1])
    xs = data["x"]
    pi = 3.14159265
    relu = lambda v: max(0.0, v)
    # Interpolate sin through (-pi, 0), (-pi/2, -1), (pi/2, 1), (pi, 0).
    stages = [
        [-(2 / pi) * (x + pi) for x in xs],
        [-(2 / pi) * (x + pi) + (4 / pi) * relu(x + pi / 2) for x in xs],
        [-(2 / pi) * (x + pi) + (4 / pi) * relu(x + pi / 2) - (4 / pi) * relu(x - pi / 2) for x in xs],
    ]
    bends = [[], [-pi / 2], [-pi / 2, pi / 2]]
    for k, ys in enumerate(stages):
        p = Panel(s, 30 + k * 520, 80, 500, 380, -1.5, 1.5)
        p.curve(xs, data["target"], TARGET, 3, "8 6")
        if k:
            p.curve(xs, stages[k - 1], TEAL, 3, opacity=0.25)
        p.curve(xs, ys, TEAL, 5)
        if bends[k]:
            b = bends[k][-1]
            i = min(range(len(xs)), key=lambda j: abs(xs[j] - b))
            s.circle(p.px(xs[i]), p.py(ys[i]), 10, AMBER)
        s.text(30 + k * 520 + 250, 56, t[2 + k], "h", "middle")
    ly = 520
    s.line(30, ly - 8, 80, ly - 8, TARGET, 4, "8 6"); s.text(90, ly, t[5], "s")
    s.line(220, ly - 8, 270, ly - 8, TEAL, 5); s.text(280, ly, t[6], "s")
    s.circle(640, ly - 8, 9, AMBER); s.text(658, ly, t[7], "s")
    s.save(path)


def widths_chart(t, data, path):
    s = Svg(1600, 460, t[0], t[1])
    xs = data["x"]
    for k, n in enumerate(["1", "2", "8", "32"]):
        run = data["widths"][n]
        p = Panel(s, 30 + k * 395, 80, 360, 300)
        p.curve(xs, data["target"], TARGET, 3, "8 6")
        p.curve(xs, run["y"], TEAL, 4)
        p.bends(xs, run["y"], run["bends"])
        label = t[2].format(n=n, plural="" if n == "1" else "s")
        s.text(30 + k * 395 + 180, 56, label, "h", "middle")
        s.text(30 + k * 395 + 180, 425, t[3].format(mse=f"{run['mse']:.4f}" if run["mse"] >= 1e-4 else f"{run['mse']:.5f}"), "s", "middle")
    s.save(path)


def training_chart(t, data, path):
    s = Svg(1600, 400, t[0], t[1])
    xs = data["x"]
    for k, snap in enumerate(data["training"]):
        p = Panel(s, 24 + k * 316, 80, 290, 280)
        p.curve(xs, data["target"], TARGET, 3, "8 6")
        p.curve(xs, snap["y"], TEAL, 4)
        p.bends(xs, snap["y"], snap["bends"])
        s.text(24 + k * 316 + 145, 56, t[2].format(s=f"{snap['step']:,}"), "h", "middle")
    s.save(path)


def pca_chart(t, words, path):
    s = Svg(1600, 900, t[0], t[1])
    xy = words["pca"]
    xs = [v[0] for v in xy.values()]
    ys = [v[1] for v in xy.values()]
    pad = 0.12
    x_lo, x_hi, y_lo, y_hi = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad

    def px(x):
        return 120 + (x - x_lo) / (x_hi - x_lo) * 1360

    def py(y):
        return 820 - (y - y_lo) / (y_hi - y_lo) * 720

    s.add(f'<rect x="80" y="70" width="1440" height="790" fill="#FFFFFF" stroke="{GRID}" stroke-width="2" rx="12"/>')
    for country, capital in words["pairs"]:
        (x1, y1), (x2, y2) = xy[country], xy[capital]
        # Stop the arrow short of the capital's dot.
        dx, dy = px(x2) - px(x1), py(y2) - py(y1)
        dist = (dx * dx + dy * dy) ** 0.5
        shrink = 16 / dist
        s.line(px(x1) + dx * shrink, py(y1) + dy * shrink, px(x2) - dx * shrink, py(y2) - dy * shrink, AMBER, 3, arrow=True)
    for country, capital in words["pairs"]:
        down = py(xy[capital][1]) > py(xy[country][1])
        # Put each label on the far side of its dot from the arrow.
        for word, color, below in ((country, BLUE, not down), (capital, TEAL, down)):
            x, y = px(xy[word][0]), py(xy[word][1])
            s.circle(x, y, 9, color)
            s.text(x, y + 38 if below else y - 18, word, "m", "middle", halo=True)
    s.circle(110, 40, 9, BLUE); s.text(128, 48, t[2], "s")
    s.circle(260, 40, 9, TEAL); s.text(278, 48, t[3], "s")
    s.save(path)


def main() -> None:
    sin = json.loads((HERE / "sin_fit.json").read_text(encoding="utf-8"))
    words = json.loads((HERE / "word_arithmetic.json").read_text(encoding="utf-8"))
    for lang in ("ja", "en"):
        t = T[lang]
        out = OUT if lang == "ja" else OUT / "en"
        parts_chart(t["parts"], sin, out / "neuron-parts.svg")
        widths_chart(t["widths"], sin, out / "neuron-count.svg")
        training_chart(t["training"], sin, out / "training.svg")
        pca_chart(t["pca"], words[lang], out / "capitals.svg")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
