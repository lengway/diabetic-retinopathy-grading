"""Image preprocessing. The same function is used for training and in the service."""
from dataclasses import dataclass

import numpy as np
import torch
from PIL import Image

PREPROCESSING_VERSION = "crop-pad-resize-1"
MEAN = (0.485, 0.456, 0.406)  # ImageNet statistics, because the backbone is pretrained on ImageNet
STD = (0.229, 0.224, 0.225)


@dataclass(frozen=True)
class Geometry:
    """Where the cropped retina was in the original image. Needed to draw the heatmap back."""

    left: int
    top: int
    right: int
    bottom: int
    side: int  # side of the padded square before resizing
    pad_x: int
    pad_y: int


def find_retina(image: Image.Image, dark: int = 10, min_share: float = 0.02) -> tuple[int, int, int, int]:
    """Bounding box without the black border: keep rows and columns with enough bright pixels."""
    bright = np.asarray(image.convert("L")) > dark
    rows = np.flatnonzero(bright.mean(axis=1) > min_share)
    cols = np.flatnonzero(bright.mean(axis=0) > min_share)
    if len(rows) == 0 or len(cols) == 0:
        return 0, 0, image.width, image.height
    return int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1


def prepare_image(image: Image.Image, size: int) -> tuple[Image.Image, Geometry]:
    """Crop the border, pad to a square (so the eye is not stretched) and resize."""
    image = image.convert("RGB")
    left, top, right, bottom = find_retina(image)
    width, height = right - left, bottom - top
    side = max(width, height)
    pad_x, pad_y = (side - width) // 2, (side - height) // 2
    square = Image.new("RGB", (side, side))
    square.paste(image.crop((left, top, right, bottom)), (pad_x, pad_y))
    resized = square.resize((size, size), Image.Resampling.BILINEAR)
    return resized, Geometry(left, top, right, bottom, side, pad_x, pad_y)


def to_tensor(image: Image.Image) -> torch.Tensor:
    array = np.asarray(image, dtype=np.float32) / 255.0
    array = (array - np.array(MEAN, dtype=np.float32)) / np.array(STD, dtype=np.float32)
    return torch.from_numpy(array).permute(2, 0, 1)
