"""Error analysis on the tune part (the test part is not used). Backlog item PB-11.

1. Errors by grade.
2. Can the grade be guessed from the shape of the photo alone (size, format, share of black background)?
3. Does the model change its answer when all photos get the same round mask?

Run: PYTHONPATH=src python scripts/error_analysis.py runs/bundle configs/baseline.yaml
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, roc_auc_score

from dr_assistant import metrics
from dr_assistant.model import Grader
from dr_assistant.preprocessing import to_tensor

grader, cfg = Grader(Path(sys.argv[1])), yaml.safe_load(Path(sys.argv[2]).read_text())
cache = Path(cfg["data"]["cache"])
frame = pd.read_csv(cfg["data"]["manifest"])
T, threshold = grader.info["temperature"], grader.info["threshold"]


def load(image_id):
    return Image.open(cache / f"{image_id}.png").convert("RGB")


def shape(row):
    dark = np.asarray(load(row.image_id).convert("L")) <= 10
    side = dark.shape[0]
    # A round retina touches all four sides. If the photo is cut, the top and bottom rows of the square are empty.
    empty_rows = float((dark.mean(axis=1) > 0.98).mean())
    return row.width, row.height, row.width / row.height, float(dark.mean()), empty_rows, float(dark[: side // 8, : side // 8].mean())


def round_mask(image, share=0.94, cut=0.36):
    """Keep only the middle of the retina: a circle without the top and the bottom. Every photo gets the same outline."""
    a = np.asarray(image).copy()
    side = a.shape[0]
    y, x = np.mgrid[:side, :side] / (side - 1) * 2 - 1
    a[(x ** 2 + y ** 2 > share ** 2) | (np.abs(y) > 2 * cut)] = 0
    return Image.fromarray(a)


@torch.no_grad()
def logits(ids, change=lambda im: im):
    return np.stack([grader.model(to_tensor(change(load(i)))[None])[0].numpy() for i in ids])


def report(y, z):
    p = metrics.softmax(z, T)
    pred, flag = p.argmax(1), metrics.referable_score(p) >= threshold
    recall = {str(g): round(float((pred[y == g] == g).mean()), 3) for g in range(5)}
    return pred, {"qwk": round(metrics.qwk(y, pred), 3), "accuracy": round(float((pred == y).mean()), 3), "recall": recall,
                  "flag_sensitivity": round(float(flag[y >= 2].mean()), 3), "flag_specificity": round(float((~flag[y < 2]).mean()), 3),
                  "confusion": confusion_matrix(y, pred, labels=range(5)).tolist()}


train, tune = frame[frame.split == "train"], frame[frame.split == "tune"]
y = tune.label.to_numpy()
z = logits(tune.image_id)
pred, normal = report(y, z)
pred_masked, masked = report(y, logits(tune.image_id, round_mask))
wrong = pred != y

x_train, x_tune = np.array([shape(r) for r in train.itertuples()]), np.array([shape(r) for r in tune.itertuples()])
forest = RandomForestClassifier(300, min_samples_leaf=5, class_weight="balanced", random_state=42, n_jobs=-1).fit(x_train, train.label)
guess = forest.predict(x_tune)
cut = pd.cut(x_tune[:, 4], [-1, 0.02, 0.15, 1], labels=["full circle", "slightly cut", "cut top and bottom"])
by_shape = pd.DataFrame({"shape": cut, "referable": y >= 2, "grade0": y == 0, "error": wrong}).groupby("shape", observed=True)

# The fair check: only photos with the same (cut) shape, so the shape cannot help.
same = x_tune[:, 4] > 0.15
_, cut_only = report(y[same], z[same])
cut_only["auroc_grade_2_or_higher"] = round(float(roc_auc_score(y[same] >= 2, metrics.referable_score(metrics.softmax(z[same], T)))), 3)
cut_only["shape_only_qwk"] = round(metrics.qwk(y[same], guess[same]), 3)

print(json.dumps({
    "part": "tune", "images": len(y), "model": normal,
    "errors": {"all": int(wrong.sum()), "neighbour_grade": int((np.abs(pred - y)[wrong] == 1).sum())},
    "only_photo_shape": {"qwk": round(metrics.qwk(y, guess), 3), "accuracy": round(float((guess == y).mean()), 3),
                         "features": ["width", "height", "width/height", "dark share", "empty rows", "dark corner"],
                         "importance": forest.feature_importances_.round(3).tolist()},
    "by_photo_shape": {str(k): {"images": len(g), "grade_0": round(float(g.grade0.mean()), 3), "grade_2_or_higher": round(float(g.referable.mean()), 3),
                                "model_errors": round(float(g.error.mean()), 3)} for k, g in by_shape},
    "only_cut_photos": {"images": int(same.sum()), **cut_only},
    "same_mask_for_all": {**masked, "changed_answers": round(float((pred != pred_masked).mean()), 3)},
}, indent=2))
