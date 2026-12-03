"""Feature visualization: what patterns do individual channels of a pretrained GoogLeNet respond to?

Starting from noise, we change the input image so that one channel's mean activation grows
(Olah et al., "Feature Visualization", Distill 2017). Two regularisers keep the result from
becoming high-frequency noise: the image is parameterised in a decorrelated Fourier basis, and it
is randomly shifted, scaled and rotated at every step so that only robust patterns survive.

    python3 feature_vis.py

Writes feature_vis.json (settings, channel ids, final activations) and feature-vis-*.jpg.
"""
import json
import math
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision.models import GoogLeNet_Weights, googlenet

HERE = Path(__file__).resolve().parent
OUT = Path(__file__).resolve().parents[2] / "public/images/writings/learning-without-formulas"
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

SIZE = 224
STEPS = 512
LR = 0.05
# Layers from shallow to deep. Channels are drawn at random (seed 0) so that we do not pick the
# prettiest ones; the same channels are visualised with two different starting images.
LAYERS = ["inception3a", "inception4a", "inception4d", "inception5a"]
PER_LAYER = 4
SEEDS = [0, 1]
CLASSES = {"tabby": 281, "goldfinch": 11, "daisy": 985}

weights = GoogLeNet_Weights.IMAGENET1K_V1
model = googlenet(weights=weights).eval().to(DEVICE)
for p in model.parameters():
    p.requires_grad_(False)
MEAN = torch.tensor([0.485, 0.456, 0.406], device=DEVICE).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225], device=DEVICE).view(1, 3, 1, 1)

acts: dict[str, torch.Tensor] = {}
for name in LAYERS:
    getattr(model, name).register_forward_hook(lambda m, i, o, name=name: acts.__setitem__(name, o))

# Colour decorrelation matrix from Lucid (square root of the ImageNet colour covariance).
COLOR = torch.tensor([[0.26, 0.09, 0.02], [0.27, 0.00, -0.05], [0.27, -0.09, 0.03]], device=DEVICE)
COLOR = COLOR / COLOR.norm(dim=0).max()


class FourierImage(torch.nn.Module):
    """An image stored as Fourier coefficients scaled by 1/frequency, so low frequencies dominate."""

    def __init__(self, size: int, seed: int):
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        fy = torch.fft.fftfreq(size)[:, None]
        fx = torch.fft.rfftfreq(size)[None, :]
        self.scale = (1.0 / torch.maximum(torch.sqrt(fx**2 + fy**2), torch.tensor(1.0 / size))).to(DEVICE)
        shape = (3, size, size // 2 + 1, 2)
        self.spectrum = torch.nn.Parameter((torch.randn(shape, generator=g) * 0.01).to(DEVICE))
        self.size = size

    def forward(self) -> torch.Tensor:
        spec = torch.view_as_complex(self.spectrum) * self.scale
        img = torch.fft.irfft2(spec, s=(self.size, self.size), norm="ortho")
        img = torch.einsum("ij,jhw->ihw", COLOR, img / 4)
        return torch.sigmoid(img).unsqueeze(0)


def jitter(img: torch.Tensor, g: torch.Generator) -> torch.Tensor:
    """Random pad, shift, scale and rotate, as in Lucid's standard transforms."""
    img = F.pad(img, (12, 12, 12, 12), mode="constant", value=0.5)
    dx, dy = (int(v) for v in torch.randint(-8, 9, (2,), generator=g))
    img = torch.roll(img, (dy, dx), dims=(2, 3))
    s = float([0.95, 1.0, 1.05][int(torch.randint(0, 3, (1,), generator=g))])
    a = math.radians(float(torch.randint(-5, 6, (1,), generator=g)))
    theta = torch.tensor([[s * math.cos(a), -s * math.sin(a), 0], [s * math.sin(a), s * math.cos(a), 0]], device=DEVICE)
    grid = F.affine_grid(theta.unsqueeze(0), img.shape, align_corners=False)
    img = F.grid_sample(img, grid, padding_mode="border", align_corners=False)
    return img[:, :, 12:-12, 12:-12]


def visualize(objective, seed: int) -> tuple[Image.Image, float]:
    torch.manual_seed(seed)
    param = FourierImage(SIZE, seed)
    opt = torch.optim.Adam(param.parameters(), lr=LR)
    g = torch.Generator().manual_seed(seed)
    for _ in range(STEPS):
        opt.zero_grad()
        x = jitter(param(), g)
        logits = model((x - MEAN) / STD)
        loss = -objective(logits)
        loss.backward()
        opt.step()
    with torch.no_grad():
        img = param()
        score = float(objective(model((img - MEAN) / STD)))
    arr = (img[0].permute(1, 2, 0).cpu().numpy() * 255).clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr), score


def channel(layer: str, c: int):
    return lambda logits: acts[layer][0, c].mean()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    model(torch.zeros(1, 3, SIZE, SIZE, device=DEVICE))
    picks = {name: sorted(int(c) for c in rng.choice(acts[name].shape[1], PER_LAYER, replace=False)) for name in LAYERS}
    record = {"model": "torchvision googlenet IMAGENET1K_V1", "size": SIZE, "steps": STEPS, "lr": LR, "seeds": SEEDS,
              "channels": picks, "scores": {}}

    # Baseline: the same channels' mean activation on a grey image and on the starting noise.
    with torch.no_grad():
        model((torch.full((1, 3, SIZE, SIZE), 0.5, device=DEVICE) - MEAN) / STD)
        record["grey_scores"] = {n: [float(acts[n][0, c].mean()) for c in cs] for n, cs in picks.items()}

    tiles = {}
    for name, cs in picks.items():
        for c in cs:
            for seed in SEEDS:
                img, score = visualize(channel(name, c), seed)
                tiles[(name, c, seed)] = img
                record["scores"][f"{name}:{c}:{seed}"] = score
                print(f"{name}:{c} seed {seed} activation {score:.2f}")

    cell, gap = SIZE, 8
    classes = Image.new("RGB", (len(CLASSES) * cell + (len(CLASSES) - 1) * gap, cell), (244, 246, 248))
    for k, (label, idx) in enumerate(CLASSES.items()):
        img, score = visualize(lambda logits, idx=idx: logits[0, idx], 0)
        classes.paste(img, (k * (cell + gap), 0))
        record["scores"][f"class:{label}"] = score
        print(f"class {label} logit {score:.2f}")
    classes.save(OUT / "feature-vis-classes.jpg", quality=90)

    # One row per layer, one column per channel (seed 0); a second sheet compares seeds.
    sheet = Image.new("RGB", (PER_LAYER * cell + (PER_LAYER - 1) * gap, len(LAYERS) * cell + (len(LAYERS) - 1) * gap), (244, 246, 248))
    for r, name in enumerate(LAYERS):
        for k, c in enumerate(picks[name]):
            sheet.paste(tiles[(name, c, 0)], (k * (cell + gap), r * (cell + gap)))
    sheet.save(OUT / "feature-vis-layers.jpg", quality=88)

    pairs = [(name, picks[name][0]) for name in LAYERS]
    seeds = Image.new("RGB", (len(pairs) * cell + (len(pairs) - 1) * gap, 2 * cell + gap), (244, 246, 248))
    for k, (name, c) in enumerate(pairs):
        for r, seed in enumerate(SEEDS):
            seeds.paste(tiles[(name, c, seed)], (k * (cell + gap), r * (cell + gap)))
    seeds.save(OUT / "feature-vis-seeds.jpg", quality=88)

    (HERE / "feature_vis.json").write_text(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
