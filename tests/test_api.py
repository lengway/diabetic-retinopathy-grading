"""Service tests. IDs T01-T10 are from docs/verification-plan.md."""
import base64
import io
import logging
import math

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

import dr_assistant.model as model_module
from dr_assistant.api import create_app


def fundus(mode="RGB", size=(640, 480), fmt="PNG") -> bytes:
    """A drawn orange disc on black, similar in shape to a fundus photo."""
    image = Image.new("RGB", size)
    ImageDraw.Draw(image).ellipse((100, 20, 540, 460), fill=(190, 90, 40))
    buffer = io.BytesIO()
    image.convert(mode).save(buffer, fmt)
    return buffer.getvalue()


@pytest.fixture(scope="module")
def client(bundle):
    return TestClient(create_app(bundle))


def send(client, data, name="eye.png"):
    return client.post("/api/v1/predict", files={"image": (name, data)})


@pytest.fixture
def no_inference(client, monkeypatch):
    """Fail the test if the model is called."""
    def fail(image):
        raise AssertionError("the model was called")
    monkeypatch.setattr(client.app.state.grader, "predict", fail)


@pytest.mark.parametrize("mode,fmt", [("RGB", "PNG"), ("RGB", "JPEG"), ("L", "PNG"), ("RGBA", "PNG")])
def test_t01_valid_image(client, mode, fmt):
    response = send(client, fundus(mode, fmt=fmt))
    body = response.json()
    assert response.status_code == 200
    assert body["grade"] in range(5) and body["grade"] == int(np.argmax(body["probabilities"]))
    assert len(body["probabilities"]) == 5 and math.isclose(sum(body["probabilities"]), 1, abs_tol=1e-5)
    assert body["referable_flag"] == (body["referable_score"] >= body["referable_threshold"])
    for field in ("request_id", "model_version", "preprocessing_version", "calibration_status", "notice"):
        assert body[field]


@pytest.mark.parametrize("data,status", [
    (b"", 422), (b"this is text", 415), (b"GIF89a" + b"0" * 50, 415),
    (fundus()[:2000], 422), (b"\xff\xd8\xff" + b"0" * 100, 422)])
def test_t02_bad_files(client, no_inference, data, status):
    response = send(client, data)
    assert response.status_code == status
    assert response.json()["error"]["code"] and response.json()["request_id"]


@pytest.mark.parametrize("extra,status", [(0, 422), (1, 413)])
def test_t03_byte_limit(client, no_inference, extra, status):
    """20 MiB passes the size check (and then fails as a broken PNG), 20 MiB + 1 byte does not."""
    data = b"\x89PNG\r\n\x1a\n".ljust(20 * 1024 * 1024 + extra, b"0")
    assert send(client, data).status_code == status


def test_t03_pixel_limit(client, no_inference):
    buffer = io.BytesIO()
    Image.new("1", (8001, 5000)).save(buffer, "PNG")
    assert send(client, buffer.getvalue()).status_code == 413


@pytest.mark.parametrize("size", [(223, 640), (640, 223)])
def test_t03_too_small(client, no_inference, size):
    response = send(client, fundus(size=size))
    assert response.status_code == 422 and response.json()["error"]["code"] == "image_too_small"


def test_t03_smallest_allowed_size(client):
    assert send(client, fundus(size=(224, 224))).status_code == 200


def test_t03_file_name_is_not_a_path(client):
    assert send(client, fundus(), "../../etc/passwd.png").status_code == 200


def test_t06_missing_model(tmp_path):
    response = send(TestClient(create_app(tmp_path)), fundus())
    assert response.status_code == 503 and response.json()["request_id"]


def test_t06_internal_error_has_no_details(client, monkeypatch):
    def fail(image):
        raise RuntimeError("/secret/path")
    monkeypatch.setattr(client.app.state.grader, "predict", fail)
    response = send(client, fundus())
    assert response.status_code == 500 and response.json()["request_id"]
    assert "secret" not in response.text


def test_t06_changed_weights_are_rejected(bundle, tmp_path):
    (tmp_path / "bundle.json").write_text((bundle / "bundle.json").read_text())
    (tmp_path / "weights.pt").write_bytes((bundle / "weights.pt").read_bytes() + b"0")
    assert send(TestClient(create_app(tmp_path)), fundus()).status_code == 503


def test_t07_heatmap_keeps_image_shape(client):
    picture = Image.open(io.BytesIO(base64.b64decode(send(client, fundus()).json()["heatmap"])))
    assert picture.size == (640, 480)


def test_t07_heatmap_failure_keeps_grade(client, monkeypatch):
    normal = send(client, fundus()).json()
    def fail(*args):
        raise RuntimeError
    monkeypatch.setattr(model_module, "draw_heatmap", fail)
    body = send(client, fundus()).json()
    assert body["heatmap"] is None and body["warnings"]
    assert body["grade"] == normal["grade"]
    assert np.allclose(body["probabilities"], normal["probabilities"], atol=1e-5)


def test_t08_research_notice(client):
    for text in (client.get("/").text, send(client, fundus()).json()["notice"]):
        assert "AI model" in text and "not a medical device" in text and "not a diagnosis" in text


def test_t10_no_file_name_in_logs(client, caplog):
    with caplog.at_level(logging.INFO, logger="dr_assistant"):
        send(client, fundus(), "patient_ivanov.png")
    assert "request_id=" in caplog.text and "ivanov" not in caplog.text
