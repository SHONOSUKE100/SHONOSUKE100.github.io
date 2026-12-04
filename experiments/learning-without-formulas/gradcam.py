"""Grad-CAM on a pretrained ResNet-50: where does the model look when it says "cat" or "dog"?

The photos are public domain or CC0 images from Wikimedia Commons (see README.md). Download
them into one directory with the file names listed in PHOTOS, then run:

    python3 gradcam.py /path/to/photos

It prints the predictions and writes the article's composite figures.
"""
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torchvision.models import ResNet50_Weights, resnet50

IMG = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "photos"
OUT = Path(__file__).resolve().parents[2] / "public/images/writings/learning-without-formulas"
PHOTOS = {
    "tabby": "Brown_tabby_cat_2018_G1.jpg",
    "rug": "Domestic_cat_2011_G02.jpg",
    "siamese": "Siamese_Cat_Andreas_LischkaPixabay.jpg",
    "cafe": "Tabby_Cat_at_a_Cat_Cafe__Taipei_.jpg",
    "pair": "Dog_and_cat__Arco__Madeira.jpg",
}
# The top-1 label the model gave each photo when it was not a cat class.
OTHER = {"tabby": "great grey owl", "rug": "prayer rug", "cafe": "dining table"}

CAT = list(range(281, 286))   # ImageNet: tabby, tiger cat, Persian, Siamese, Egyptian cat
DOG = list(range(151, 269))   # ImageNet dog breeds

weights = ResNet50_Weights.IMAGENET1K_V1
model = resnet50(weights=weights).eval()
labels = weights.meta["categories"]
MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)

feats = {}
model.layer4.register_forward_hook(lambda m, i, o: feats.__setitem__("a", o))


def load(path: Path, short: int = 320) -> tuple[Image.Image, torch.Tensor]:
    img = Image.open(path).convert("RGB")
    scale = short / min(img.size)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.BICUBIC)
    x = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).permute(2, 0, 1)
    return img, ((x - MEAN) / STD).unsqueeze(0)


def gradcam(x: torch.Tensor, classes: list[int]) -> tuple[np.ndarray, torch.Tensor]:
    """Heatmap for the summed logits of `classes`, normalised to [0, 1]."""
    logits = model(x)
    acts = feats["a"]
    grads, = torch.autograd.grad(logits[0, classes].sum(), acts)
    weights_ = grads.mean(dim=(2, 3), keepdim=True)          # one weight per channel
    cam = torch.relu((weights_ * acts).sum(dim=1))[0]
    cam = (cam / (cam.max() + 1e-8)).detach().numpy()
    return cam, logits.detach()


# A dark-to-warm ramp (transparent where the model does not look).
RAMP = np.array([[15, 118, 110], [234, 179, 8], [220, 38, 38]], dtype=np.float32)


def overlay(img: Image.Image, cam: np.ndarray) -> Image.Image:
    heat = np.asarray(Image.fromarray((cam * 255).astype(np.uint8)).resize(img.size, Image.BICUBIC), dtype=np.float32) / 255
    t = np.clip(heat, 0, 1)[..., None]
    color = np.where(t < 0.5, RAMP[0] + (RAMP[1] - RAMP[0]) * (t / 0.5), RAMP[1] + (RAMP[2] - RAMP[1]) * ((t - 0.5) / 0.5))
    alpha = 0.75 * t
    return Image.fromarray(np.clip(np.asarray(img, dtype=np.float32) * (1 - alpha) + color * alpha, 0, 255).astype(np.uint8))


def top(logits: torch.Tensor, k: int = 3) -> str:
    p = logits.softmax(-1)[0]
    v, i = p.topk(k)
    return ", ".join(f"{labels[j]} {float(s):.0%}" for s, j in zip(v, i))


def group(logits: torch.Tensor, classes: list[int]) -> float:
    return float(logits.softmax(-1)[0, classes].sum())


def grid(images: list[Image.Image], cols: int, width: int = 1600, gap: int = 12) -> Image.Image:
    """Lay images out in a grid of equal-width cells, each row as tall as its tallest image."""
    cell = (width - gap * (cols - 1)) // cols
    scaled = [im.resize((cell, round(cell * im.height / im.width)), Image.LANCZOS) for im in images]
    rows = [scaled[i:i + cols] for i in range(0, len(scaled), cols)]
    heights = [max(im.height for im in row) for row in rows]
    sheet = Image.new("RGB", (width, sum(heights) + gap * (len(rows) - 1)), (244, 246, 248))
    y = 0
    for row, h in zip(rows, heights):
        for k, im in enumerate(row):
            sheet.paste(im, (k * (cell + gap), y + (h - im.height) // 2))
        y += h + gap
    return sheet


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cats, wrong, pair = [], [], []
    for key, name in PHOTOS.items():
        img, x = load(IMG / name)
        cat_cam, logits = gradcam(x, CAT)
        print(f"{key:8} P(cat)={group(logits, CAT):.0%}  P(dog)={group(logits, DOG):.0%}  top-3: {top(logits)}")
        if key == "pair":
            dog_cam, _ = gradcam(x, DOG)
            pair = [img, overlay(img, cat_cam), overlay(img, dog_cam)]
            continue
        cats.append(overlay(img, cat_cam))
        if key in OTHER:
            other_cam, _ = gradcam(x, [labels.index(OTHER[key])])
            wrong.append(overlay(img, other_cam))
    grid(cats, 2).save(OUT / "cat-heatmaps.jpg", quality=85)
    grid(pair, 3).save(OUT / "cat-and-dog.jpg", quality=85)
    grid(wrong, 3).save(OUT / "wrong-labels.jpg", quality=85)


if __name__ == "__main__":
    main()
