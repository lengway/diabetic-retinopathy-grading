"""P01: response time of the whole request on CPU. 10 warm-up requests, then 100 measured ones.

Run: PYTHONPATH=src python scripts/benchmark.py runs/bundle image.png
"""
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import torch
from fastapi.testclient import TestClient

from dr_assistant.api import create_app

client = TestClient(create_app(Path(sys.argv[1])))
data = Path(sys.argv[2]).read_bytes()
times, errors = [], 0
for i in range(110):
    start = time.perf_counter()
    response = client.post("/api/v1/predict", files={"image": ("image.png", data)})
    if i >= 10:
        times.append(time.perf_counter() - start)
        errors += response.status_code != 200
print(json.dumps({"requests": len(times), "errors": errors, "p50_s": round(float(np.percentile(times, 50)), 3),
                  "p95_s": round(float(np.percentile(times, 95)), 3), "max_s": round(max(times), 3),
                  "file_bytes": len(data), "device": "cpu", "threads": torch.get_num_threads(),
                  "platform": platform.platform(), "torch": torch.__version__}, indent=2))
