"""Train one model on the train part and keep the epoch with the best QWK on the tune part.

Run: python -m dr_assistant.train configs/baseline.yaml
"""
import json
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import timm
import torch
import yaml
from torch.utils.data import DataLoader

from .data import RetinaDataset
from .metrics import qwk
from .model import create_model


def pick_device() -> str:
    return "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"


@torch.no_grad()
def predict_logits(model, frame, cache, device, batch_size=32) -> np.ndarray:
    model.eval()
    loader = DataLoader(RetinaDataset(frame, cache, augment=False), batch_size=batch_size)
    return np.concatenate([model(x.to(device)).float().cpu().numpy() for x, _ in loader])


def main(config_path: str):
    cfg = yaml.safe_load(Path(config_path).read_text())
    t, cache = cfg["train"], cfg["data"]["cache"]
    random.seed(t["seed"]); np.random.seed(t["seed"]); torch.manual_seed(t["seed"])
    device, out = pick_device(), Path(cfg["output"])
    out.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(cfg["data"]["manifest"])
    train, tune = frame[frame.split == "train"], frame[frame.split == "tune"]

    model = create_model(cfg["model"]["backbone"], pretrained=True).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=t["lr"], weight_decay=t["weight_decay"])
    loss_fn = torch.nn.CrossEntropyLoss()
    loader = DataLoader(RetinaDataset(train, cache, augment=True), batch_size=t["batch_size"], shuffle=True,
                        num_workers=6, persistent_workers=True, drop_last=True)
    history, best, start = [], -1.0, time.time()
    for epoch in range(1, t["epochs"] + 1):
        model.train()
        total = 0.0
        for x, y in loader:
            optimizer.zero_grad()
            loss = loss_fn(model(x.to(device)), y.to(device))
            loss.backward()
            optimizer.step()
            total += loss.item()
        score = qwk(tune.label, predict_logits(model, tune, cache, device).argmax(axis=1))
        history.append({"epoch": epoch, "train_loss": total / len(loader), "tune_qwk": score,
                        "minutes": (time.time() - start) / 60})
        print(json.dumps(history[-1]), flush=True)
        if score > best:
            best, best_epoch = score, epoch
            torch.save({k: v.cpu() for k, v in model.state_dict().items()}, out / "weights.pt")
        elif epoch - best_epoch >= t["patience"]:
            break
    (out / "train.json").write_text(json.dumps({
        "config": cfg, "best_epoch": best_epoch, "best_tune_qwk": best, "history": history, "device": device,
        "platform": platform.platform(), "python": platform.python_version(),
        "torch": torch.__version__, "timm": timm.__version__}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
