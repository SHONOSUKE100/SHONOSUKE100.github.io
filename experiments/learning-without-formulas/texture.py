"""Texture synthesis: can the statistics of learned features re-draw bark, leaves and water?

Following Gatys, Ecker and Bethge (2015), an image is optimised from noise so that the Gram
matrices (channel-by-channel correlations) of its VGG-19 features match those of a photo. We
compare three ways of describing a texture with statistics:

  spectrum      keep the photo's Fourier amplitudes and randomise the phases. This keeps every
                second-order pixel statistic (colour covariance and autocorrelation): a texture
                description that can be written down as a formula.
  gram_random   Gram matching with a VGG-19 whose weights are random (never trained).
  gram_trained  Gram matching with the ImageNet-trained VGG-19.

Each method is run with three seeds. As a check that does not reuse VGG, we measure how far each
result is from the photo in the feature space of a different network (ResNet-50), with the sliced
Wasserstein distance, and compare it with a second crop of the same photo that was never used.

    python3 texture.py /path/to/textures

Writes texture.json and the figures texture-*.jpg.
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision.models import ResNet50_Weights, VGG19_Weights, resnet50, vgg19

IMG = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "textures"
HERE = Path(__file__).resolve().parent
OUT = Path(__file__).resolve().parents[2] / "public/images/writings/learning-without-formulas"
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

TEXTURES = {
    "bark": "Pine_tree_bark_texture.jpg",
    "leaves": "Green_healthy_seamless_vegetation_leaves_foliage_dense_bush_hedge_texture.jpg",
    "water": "Ripples_in_Calm_Water_at_Lake_Mead__e082fea3-1c90-4bf1-b543-00d8348e5c69_.jpg",
    "honeycomb": "Apis_florea_nest_closeup2.jpg",
    "lichen": "Moss_and_lichen_tileable.jpg",
}
SIZE = 256
SHORT = 512                       # the photo is resized to this short side before cropping
LAYERS = [1, 6, 11, 20, 29]       # relu1_1, relu2_1, relu3_1, relu4_1, relu5_1
OUTER, INNER = 25, 20             # L-BFGS: 25 calls of up to 20 iterations
SEEDS = [0, 1, 2]
METHODS = ["spectrum", "gram_random", "gram_trained"]
SNAPSHOTS = [0, 1, 3, 8, 25]      # outer steps kept for the progress figure

MEAN = torch.tensor([0.485, 0.456, 0.406], device=DEVICE).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225], device=DEVICE).view(1, 3, 1, 1)


def vgg(trained: bool) -> torch.nn.Sequential:
    """VGG-19 up to relu5_1, with max pooling replaced by average pooling as in Gatys et al."""
    torch.manual_seed(0)
    net = vgg19(weights=VGG19_Weights.IMAGENET1K_V1 if trained else None).features[: LAYERS[-1] + 1]
    for i, layer in enumerate(net):
        if isinstance(layer, torch.nn.MaxPool2d):
            net[i] = torch.nn.AvgPool2d(2)
    for p in net.parameters():
        p.requires_grad_(False)
    return net.eval().to(DEVICE)


def crops(path: Path) -> tuple[torch.Tensor, torch.Tensor]:
    """Two non-overlapping SIZE x SIZE crops: one to synthesise from, one held out for evaluation."""
    img = Image.open(path).convert("RGB")
    scale = SHORT / min(img.size)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).permute(2, 0, 1)
    h, w = x.shape[1:]
    source = x[:, :SIZE, :SIZE]
    held_out = x[:, h - SIZE:, w - SIZE:]
    return source.unsqueeze(0).to(DEVICE), held_out.unsqueeze(0).to(DEVICE)


def features(net: torch.nn.Sequential, x: torch.Tensor) -> list[torch.Tensor]:
    out, h = [], (x - MEAN) / STD
    for i, layer in enumerate(net):
        h = layer(h)
        if i in LAYERS:
            out.append(h)
    return out


def gram(f: torch.Tensor) -> torch.Tensor:
    b, c, h, w = f.shape
    f = f.view(c, h * w)
    return f @ f.t() / (h * w)


def gram_synthesis(net, target: torch.Tensor, seed: int) -> tuple[torch.Tensor, list[torch.Tensor]]:
    targets = [gram(f) for f in features(net, target)]
    norms = [t.pow(2).sum() for t in targets]
    g = torch.Generator().manual_seed(seed)
    x = torch.rand(target.shape, generator=g).to(DEVICE).requires_grad_(True)
    opt = torch.optim.LBFGS([x], max_iter=INNER, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        fs = features(net, x.clamp(0, 1))
        loss = sum((gram(f) - t).pow(2).sum() / n for f, t, n in zip(fs, targets, norms))
        loss.backward()
        return loss

    snaps = [x.detach().clamp(0, 1).clone()]
    for step in range(1, OUTER + 1):
        opt.step(closure)
        if step in SNAPSHOTS:
            snaps.append(x.detach().clamp(0, 1).clone())
    return x.detach().clamp(0, 1), snaps


def spectrum_synthesis(target: torch.Tensor, seed: int) -> torch.Tensor:
    """Phase randomisation with one shared random phase for all colour channels."""
    g = torch.Generator().manual_seed(seed)
    noise = torch.rand(target.shape[-2:], generator=g).to(DEVICE)
    phase = torch.angle(torch.fft.fft2(noise))
    spec = torch.fft.fft2(target)
    out = torch.fft.ifft2(spec.abs() * torch.exp(1j * (torch.angle(spec) + phase))).real
    return out.clamp(0, 1)


# Evaluation in a network that was not used for synthesis.
judge = resnet50(weights=ResNet50_Weights.IMAGENET1K_V2).eval().to(DEVICE)
for p in judge.parameters():
    p.requires_grad_(False)


def judge_features(x: torch.Tensor) -> list[torch.Tensor]:
    h = (x - MEAN) / STD
    h = judge.maxpool(judge.relu(judge.bn1(judge.conv1(h))))
    out = []
    for block in (judge.layer1, judge.layer2, judge.layer3):
        h = block(h)
        out.append(h[0].flatten(1).t())           # (positions, channels)
    return out


def sliced_wasserstein(a: torch.Tensor, b: torch.Tensor, projections: int = 256) -> float:
    g = torch.Generator().manual_seed(123)
    d = torch.randn(a.shape[1], projections, generator=g).to(DEVICE)
    d = d / d.norm(dim=0, keepdim=True)
    pa, _ = torch.sort(a @ d, dim=0)
    pb, _ = torch.sort(b @ d, dim=0)
    return float((pa - pb).abs().mean())


def distance(x: torch.Tensor, ref: torch.Tensor) -> float:
    """Mean over ResNet-50 stages of the sliced Wasserstein distance, relative to each stage's spread."""
    total = 0.0
    for a, b in zip(judge_features(x), judge_features(ref)):
        total += sliced_wasserstein(a, b) / float(b.std(dim=0).mean())
    return total / 3


def to_image(x: torch.Tensor) -> Image.Image:
    return Image.fromarray((x[0].permute(1, 2, 0).cpu().numpy() * 255).clip(0, 255).astype(np.uint8))


def sheet(rows: list[list[Image.Image]], gap: int = 8) -> Image.Image:
    cols = max(len(r) for r in rows)
    out = Image.new("RGB", (cols * SIZE + (cols - 1) * gap, len(rows) * SIZE + (len(rows) - 1) * gap), (244, 246, 248))
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            out.paste(im, (c * (SIZE + gap), r * (SIZE + gap)))
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    nets = {"gram_random": vgg(trained=False), "gram_trained": vgg(trained=True)}
    record = {"size": SIZE, "short_side": SHORT, "layers": LAYERS, "lbfgs": [OUTER, INNER], "seeds": SEEDS,
              "judge": "torchvision resnet50 IMAGENET1K_V2, layer1-3, sliced Wasserstein", "distance": {}}
    rows, progress = [], None
    for key, name in TEXTURES.items():
        source, held_out = crops(IMG / name)
        d = record["distance"][key] = {"held_out": distance(held_out, source)}
        row = [to_image(source)]
        for method in METHODS:
            scores = []
            for seed in SEEDS:
                if method == "spectrum":
                    x = spectrum_synthesis(source, seed)
                else:
                    x, snaps = gram_synthesis(nets[method], source, seed)
                    if key == "leaves" and method == "gram_trained" and seed == 0:
                        progress = snaps
                scores.append(distance(x, source))
                if seed == 0:
                    row.append(to_image(x))
            d[method] = scores
            print(f"{key:9} {method:12} {np.mean(scores):.3f} ± {np.std(scores):.3f}   held-out crop {d['held_out']:.3f}")
        rows.append(row)
    sheet(rows).save(OUT / "texture-grid.jpg", quality=88)
    sheet([[to_image(s) for s in progress]]).save(OUT / "texture-progress.jpg", quality=88)
    (HERE / "texture.json").write_text(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
