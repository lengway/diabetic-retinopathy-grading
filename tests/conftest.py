import json
import os
import sys
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

# The tests do not depend on files in runs/. The drawn eyes would not pass the real retina check.
os.environ["DR_RETINA_CHECK"] = os.environ["DR_READER"] = "missing"

from dr_assistant.model import create_model, file_sha256  # noqa: E402
from dr_assistant.preprocessing import PREPROCESSING_VERSION  # noqa: E402


@pytest.fixture(scope="session")
def bundle(tmp_path_factory):
    """A bundle with random weights: the tests check the pipeline, not the medical quality."""
    folder = tmp_path_factory.mktemp("bundle")
    torch.manual_seed(0)
    torch.save(create_model("efficientnet_b0", pretrained=False).state_dict(), folder / "weights.pt")
    (folder / "bundle.json").write_text(json.dumps({
        "model_version": "test-random", "backbone": "efficientnet_b0", "image_size": 224,
        "preprocessing_version": PREPROCESSING_VERSION, "weights_sha256": file_sha256(folder / "weights.pt"),
        "temperature": 1.5, "threshold": 0.4, "calibration_status": "uncalibrated test model"}))
    return folder


def local(app) -> TestClient:
    """A browser on the same computer."""
    return TestClient(app, base_url="http://localhost", client=("127.0.0.1", 50000))
