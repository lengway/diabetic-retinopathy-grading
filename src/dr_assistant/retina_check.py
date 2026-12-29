"""Is this a photo of the retina at all? The grading model gives a grade to any picture, even to a cat.

The check compares the picture with the average retina photo. A network trained on ordinary photos (ImageNet) turns
a picture into 1,280 numbers, and the cosine shows how similar two such lists are. It does not check the quality.
Build the file once: python -m dr_assistant.retina_check data/aptos2019/aptos2019-blindness-detection.zip runs/retina_check.pt
"""
import io
import json
import random
import sys
import zipfile
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image

THRESHOLD = 0.5  # retina photos had 0.68 or more, other pictures 0.39 or less (docs/results/retina_check.json)
MEAN, SD = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)


def features(model, image: Image.Image) -> np.ndarray:
    pixels = (np.asarray(image.convert("RGB").resize((224, 224)), np.float32) / 255 - MEAN) / SD
    with torch.no_grad():
        out = model(torch.from_numpy(pixels.transpose(2, 0, 1))[None])[0].numpy()
    return out / np.linalg.norm(out)


class RetinaCheck:
    def __init__(self, path: Path):
        saved = torch.load(path, map_location="cpu", weights_only=True)
        self.centre = saved["centre"].numpy()
        self.model = timm.create_model("efficientnet_b0", pretrained=False, num_classes=0)
        self.model.load_state_dict(saved["weights"])
        self.model.eval().requires_grad_(False)

    def similarity(self, image: Image.Image) -> float:
        return float(features(self.model, image) @ self.centre)

    def __call__(self, image: Image.Image) -> bool:
        return self.similarity(image) >= THRESHOLD


def build(archive: Path, out: Path, other: list[Path], report: Path) -> None:
    model = timm.create_model("efficientnet_b0", pretrained=True, num_classes=0).eval()
    with zipfile.ZipFile(archive) as z:
        names = random.Random(42).sample(sorted(n for n in z.namelist() if n.endswith(".png")), 1300)
        vectors = np.stack([features(model, Image.open(io.BytesIO(z.read(n)))) for n in names])
    centre = vectors[:300].mean(0)
    centre /= np.linalg.norm(centre)
    torch.save({"weights": model.state_dict(), "centre": torch.from_numpy(centre)}, out)
    check = RetinaCheck(out)
    retina, rest = vectors[300:] @ centre, np.array([check.similarity(Image.open(p)) for p in other])
    result = {"threshold": THRESHOLD, "retina_photos": len(retina), "retina_lowest": round(float(retina.min()), 3),
              "retina_rejected": int((retina < THRESHOLD).sum())}
    if len(rest):
        result |= {"other_pictures": len(rest), "other_highest": round(float(rest.max()), 3),
                   "other_accepted": int((rest >= THRESHOLD).sum())}
    report.write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    # A third argument is a folder with ordinary pictures (PNG) for the test.
    build(Path(sys.argv[1]), Path(sys.argv[2]), sorted(Path(sys.argv[3]).glob("*.png")) if len(sys.argv) > 3 else [],
          Path("docs/results/retina_check.json"))
