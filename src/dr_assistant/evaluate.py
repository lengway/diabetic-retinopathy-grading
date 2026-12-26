"""Fit temperature and threshold on the calibration part, then measure the test part and save the bundle.

Run: python -m dr_assistant.evaluate configs/baseline.yaml
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml

from . import metrics
from .model import create_model, file_sha256
from .preprocessing import PREPROCESSING_VERSION
from .train import pick_device, predict_logits


def main(config_path: str):
    cfg = yaml.safe_load(Path(config_path).read_text())
    out, cache = Path(cfg["output"]), cfg["data"]["cache"]
    frame = pd.read_csv(cfg["data"]["manifest"])
    train, calibration, test = (frame[frame.split == s] for s in ("train", "calibration", "test"))
    device = pick_device()
    model = create_model(cfg["model"]["backbone"], pretrained=False)
    model.load_state_dict(torch.load(out / "weights.pt", weights_only=True))
    model.to(device)

    cal_y, cal_logits = calibration.label.to_numpy(), predict_logits(model, calibration, cache, device)
    temperature = metrics.fit_temperature(cal_y, cal_logits)
    threshold = metrics.choose_threshold(cal_y, metrics.referable_score(metrics.softmax(cal_logits, temperature)))

    y, logits = test.label.to_numpy(), predict_logits(model, test, cache, device)
    result = metrics.evaluate(y, logits, temperature, threshold)
    result["ci95"] = metrics.bootstrap(y, logits, temperature, threshold, test.group)
    repeat = metrics.evaluate(y, predict_logits(model, test, cache, device), temperature, threshold)
    result["repeat_qwk_difference"] = abs(repeat["qwk"] - result["qwk"])

    # Naive baseline: the same answer (training class frequencies) for every image.
    frequency = train.label.value_counts(normalize=True).reindex(metrics.GRADES).to_numpy()
    naive = np.tile(frequency, (len(y), 1))
    result["naive"] = {"frequencies": frequency.tolist(), "accuracy": float((naive.argmax(1) == y).mean()),
                       "qwk": metrics.qwk(y, naive.argmax(1)), "nll": metrics.nll(y, naive)}
    result.update(temperature=temperature, threshold=threshold, backbone=cfg["model"]["backbone"])
    (out / "test_metrics.json").write_text(json.dumps(result, indent=2))
    pd.DataFrame({"image_id": test.image_id, "label": y}).join(
        pd.DataFrame(logits, index=test.index).add_prefix("logit_")).to_csv(out / "test_logits.csv", index=False)

    digest = file_sha256(out / "weights.pt")
    (out / "bundle.json").write_text(json.dumps({
        "model_version": f"{out.name}-{digest[:8]}", "backbone": cfg["model"]["backbone"],
        "image_size": cfg["model"]["image_size"], "preprocessing_version": PREPROCESSING_VERSION,
        "weights_sha256": digest, "temperature": temperature, "threshold": threshold,
        "calibration_status": "calibrated on APTOS 2019"}, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
