"""How often does the strongest Grad-CAM point fall outside the retina? Uses the tune part, not the test part.

Run: PYTHONPATH=src python scripts/check_heatmaps.py runs/bundle configs/baseline.yaml
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from PIL import Image

from dr_assistant.model import Grader, grad_cam
from dr_assistant.preprocessing import to_tensor

grader, cfg = Grader(Path(sys.argv[1])), yaml.safe_load(Path(sys.argv[2]).read_text())
frame = pd.read_csv(cfg["data"]["manifest"]).query("split == 'tune'")
rows = []
for row in frame.itertuples():
    image = Image.open(Path(cfg["data"]["cache"]) / f"{row.image_id}.png").convert("RGB")
    logits, cam = grad_cam(grader.model, to_tensor(image)[None])
    # Share of dark pixels in each heatmap cell. A cell counts as background if more than half is dark.
    dark = (np.asarray(image.convert("L")) <= 10).astype(np.uint8) * 255
    background = np.asarray(Image.fromarray(dark).resize(cam.shape[::-1], Image.Resampling.BOX)) > 127
    rows.append({"label": row.label, "grade": int(logits.argmax()), "peak_outside": bool(background.flat[cam.argmax()]),
                 "energy_outside": float(cam[background].sum() / max(cam.sum(), 1e-8)), "area_outside": float(background.mean())})
r = pd.DataFrame(rows)
by = r.groupby("grade")[["peak_outside", "energy_outside", "area_outside"]].mean().round(3)
print(json.dumps({"images": len(r), "part": "tune", "peak_outside": round(float(r.peak_outside.mean()), 3),
                  "energy_outside": round(float(r.energy_outside.mean()), 3), "area_outside": round(float(r.area_outside.mean()), 3),
                  "by_predicted_grade": by.assign(images=r.groupby("grade").size()).to_dict("index")}, indent=2))
