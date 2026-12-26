"""Prepare APTOS 2019: cache resized images, find duplicates, make the split.

Run: python -m dr_assistant.data configs/baseline.yaml
"""
import hashlib
import io
import sys
import zipfile
from multiprocessing import Pool
from pathlib import Path

import imagehash
import numpy as np
import pandas as pd
import torch
import yaml
from PIL import Image
from sklearn.model_selection import StratifiedGroupKFold
from torchvision.transforms import v2

from .preprocessing import prepare_image, to_tensor


def _process(job):
    zip_path, name, cache, size = job
    with zipfile.ZipFile(zip_path) as archive:
        data = archive.read(name)
    image_id = Path(name).stem
    try:
        image = Image.open(io.BytesIO(data))
        width, height = image.size
        prepared, _ = prepare_image(image, size)
    except Exception as exc:
        return {"image_id": image_id, "error": type(exc).__name__}
    prepared.save(Path(cache) / f"{image_id}.png")
    return {"image_id": image_id, "sha256": hashlib.sha256(data).hexdigest(), "width": width,
            "height": height, "phash": str(imagehash.phash(prepared, hash_size=16)), "error": ""}


def duplicate_groups(sha: list[str], phash: list[str], max_distance: int) -> np.ndarray:
    """Give one group number to identical files and to images with almost equal perceptual hashes."""
    bits = np.stack([imagehash.hex_to_hash(h).hash.flatten() for h in phash]).astype(np.int32)
    distance = bits @ (1 - bits).T + (1 - bits) @ bits.T
    same = (distance <= max_distance) | (np.array(sha)[:, None] == np.array(sha)[None, :])
    group = np.arange(len(sha))
    for i, j in zip(*np.nonzero(np.triu(same, 1))):  # join the two groups
        group[group == group[j]] = group[i]
    return group


def make_split(labels, groups, seed: int) -> np.ndarray:
    """10 stratified folds that never cut a group: 7 train, 1 tune, 1 calibration, 1 test."""
    split = np.full(len(labels), "train", dtype=object)
    folds = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=seed)
    parts = [index for _, index in folds.split(np.zeros(len(labels)), labels, groups)]
    for name, index in zip(("test", "calibration", "tune"), parts):
        split[index] = name
    return split


class RetinaDataset(torch.utils.data.Dataset):
    def __init__(self, frame: pd.DataFrame, cache: str, augment: bool):
        self.ids, self.labels, self.cache = frame.image_id.tolist(), frame.label.tolist(), Path(cache)
        self.augment = v2.Compose([
            v2.RandomHorizontalFlip(), v2.RandomVerticalFlip(), v2.RandomRotation(180),
            v2.ColorJitter(brightness=0.2, contrast=0.2),
        ]) if augment else None

    def __len__(self):
        return len(self.ids)

    def __getitem__(self, i):
        image = Image.open(self.cache / f"{self.ids[i]}.png").convert("RGB")
        if self.augment:
            image = self.augment(image)
        return to_tensor(image), self.labels[i]


def main(config_path: str):
    cfg = yaml.safe_load(Path(config_path).read_text())
    data = cfg["data"]
    cache = Path(data["cache"])
    cache.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(data["zip"]) as archive:
        labels = pd.read_csv(archive.open("train.csv")).rename(columns={"id_code": "image_id", "diagnosis": "label"})
        names = [n for n in archive.namelist() if n.startswith("train_images/") and n.endswith(".png")]
    jobs = [(data["zip"], n, str(cache), cfg["model"]["image_size"]) for n in names]
    with Pool(8) as pool:
        info = pd.DataFrame(pool.imap_unordered(_process, jobs, chunksize=16))
    frame = labels.merge(info, on="image_id", how="left").sort_values("image_id").reset_index(drop=True)
    failed = frame[frame.sha256.isna()]
    frame = frame[frame.sha256.notna()].reset_index(drop=True)
    frame["group"] = duplicate_groups(frame.sha256.tolist(), frame.phash.tolist(), data["phash_distance"])
    frame["split"] = make_split(frame.label.to_numpy(), frame.group.to_numpy(), cfg["train"]["seed"])
    frame.to_csv(data["manifest"], index=False)
    frame[["image_id", "group", "split"]].to_csv(data["split_file"], index=False)

    sizes = frame.groupby("group").size()
    mixed = frame.groupby("group").label.nunique()
    print(f"labelled {len(labels)}, decoded {len(frame)}, missing or broken {len(failed)}")
    print(f"exact duplicate files: {int(frame.sha256.duplicated().sum())}")
    print(f"groups with more than one image: {int((sizes > 1).sum())}, images in them: {int(sizes[sizes > 1].sum())}, "
          f"largest: {int(sizes.max())}, groups with different labels: {int((mixed > 1).sum())}")
    print(f"width {frame.width.min()}-{frame.width.max()}, height {frame.height.min()}-{frame.height.max()}")
    print(pd.crosstab(frame.split, frame.label, margins=True))


if __name__ == "__main__":
    main(sys.argv[1])
