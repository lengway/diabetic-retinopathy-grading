"""Model bundle: weights + temperature + threshold + versions, always loaded together."""
import base64
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image

from . import metrics
from .preprocessing import PREPROCESSING_VERSION, Geometry, prepare_image, to_tensor


def create_model(backbone: str, pretrained: bool) -> torch.nn.Module:
    return timm.create_model(backbone, pretrained=pretrained, num_classes=5)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def grad_cam(model: torch.nn.Module, x: torch.Tensor, target: int | None = None):
    """Return logits and a 0..1 map of the regions that raised the score of the selected class."""
    with torch.no_grad():
        features = model.forward_features(x)
    features = features.detach().requires_grad_(True)
    with torch.enable_grad():
        logits = model.forward_head(features)
        cls = int(logits[0].argmax()) if target is None else target
        gradient, = torch.autograd.grad(logits[0, cls], features)
    weights = gradient.mean(dim=(2, 3), keepdim=True)
    cam = torch.relu((weights * features).sum(dim=1))[0].detach()
    cam = cam / cam.max().clamp_min(1e-8)
    return logits[0].detach().cpu().numpy(), cam.cpu().numpy()


def draw_heatmap(image: Image.Image, cam: np.ndarray, g: Geometry, max_side: int = 900) -> Image.Image:
    """Put the map back on the original image: undo the resize, the padding and the crop."""
    square = Image.fromarray((cam * 255).astype(np.uint8)).resize((g.side, g.side), Image.Resampling.BILINEAR)
    region = square.crop((g.pad_x, g.pad_y, g.pad_x + g.right - g.left, g.pad_y + g.bottom - g.top))
    full = Image.new("L", image.size)
    full.paste(region, (g.left, g.top))
    image = image.copy()
    image.thumbnail((max_side, max_side))
    heat = np.asarray(full.resize(image.size), dtype=np.float32) / 255.0
    color = np.stack([np.ones_like(heat), 1 - heat, np.zeros_like(heat)], axis=-1) * 255  # yellow to red
    alpha = (0.6 * heat)[..., None]
    mixed = np.asarray(image, dtype=np.float32) * (1 - alpha) + color * alpha
    return Image.fromarray(mixed.astype(np.uint8))


class Grader:
    def __init__(self, bundle_dir: Path):
        bundle_dir = Path(bundle_dir)
        self.info = json.loads((bundle_dir / "bundle.json").read_text())
        weights = bundle_dir / "weights.pt"
        if file_sha256(weights) != self.info["weights_sha256"]:
            raise ValueError("Weights do not match the bundle checksum")
        if self.info["preprocessing_version"] != PREPROCESSING_VERSION:
            raise ValueError("The bundle was trained with another preprocessing version")
        self.model = create_model(self.info["backbone"], pretrained=False)
        self.model.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
        self.model.eval().requires_grad_(False)

    def predict(self, image: Image.Image) -> dict:
        prepared, geometry = prepare_image(image, self.info["image_size"])
        x = to_tensor(prepared)[None]
        warnings, heatmap = [], None
        try:
            logits, cam = grad_cam(self.model, x)
            buffer = io.BytesIO()
            draw_heatmap(image, cam, geometry).save(buffer, "PNG")
            heatmap = base64.b64encode(buffer.getvalue()).decode()
        except Exception:  # FR-06: a broken map must not break the grade
            with torch.no_grad():
                logits = self.model(x)[0].numpy()
            warnings.append("The heatmap could not be created.")
        probs = metrics.softmax(logits, self.info["temperature"])
        score = float(metrics.referable_score(probs))
        return {
            "grade": int(probs.argmax()),
            "probabilities": [float(p) for p in probs],
            "confidence": float(probs.max()),
            "calibration_status": self.info["calibration_status"],
            "referable_score": score,
            "referable_threshold": self.info["threshold"],
            "referable_flag": score >= self.info["threshold"],
            "model_version": self.info["model_version"],
            "preprocessing_version": self.info["preprocessing_version"],
            "heatmap": heatmap,
            "warnings": warnings,
        }
