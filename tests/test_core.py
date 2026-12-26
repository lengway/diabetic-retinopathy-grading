import numpy as np
import pytest
from PIL import Image

from dr_assistant import metrics
from dr_assistant.data import duplicate_groups, make_split
from dr_assistant.model import draw_heatmap
from dr_assistant.preprocessing import prepare_image


def test_t04_softmax_and_grade():
    probs = metrics.softmax(np.array([1000.0, 0, -1000, 2, 3]))
    assert np.isfinite(probs).all() and probs.sum() == pytest.approx(1) and probs.argmax() == 0


@pytest.mark.parametrize("score,flag", [(0.39, False), (0.4, True), (0.41, True)])
def test_t05_threshold_is_inclusive(score, flag):
    sens, _ = metrics.sensitivity_specificity(np.array([True, False]), np.array([score, 0.0]), 0.4)
    assert bool(sens) is flag


def test_threshold_keeps_specificity():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 5, 500)
    score = np.clip(y / 5 + rng.normal(0, 0.2, 500), 0, 1)
    threshold = metrics.choose_threshold(y, score)
    assert metrics.sensitivity_specificity(y >= 2, score, threshold)[1] >= 0.90


def test_qwk_punishes_far_errors_more():
    y = np.array([0, 1, 2, 3, 4] * 4)
    near, far = y.copy(), y.copy()
    near[0], far[0] = 1, 4
    assert metrics.qwk(y, y) == 1 and metrics.qwk(y, near) > metrics.qwk(y, far)


def test_temperature_lowers_overconfidence():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 5, 1000)
    logits = np.eye(5)[np.where(rng.random(1000) < 0.7, y, rng.integers(0, 5, 1000))] * 10
    t = metrics.fit_temperature(y, logits)
    before, after = metrics.softmax(logits), metrics.softmax(logits, t)
    assert t > 1 and metrics.nll(y, after) < metrics.nll(y, before)
    assert metrics.ece(y, after) < metrics.ece(y, before)
    assert (before.argmax(1) == after.argmax(1)).all()


def test_duplicates_never_cross_the_split():
    rng = np.random.default_rng(1)
    hashes = [f"{int(v):064x}" for v in rng.integers(0, 2**62, 300)]
    sha = [str(i) for i in range(300)]
    sha[10] = sha[250]
    groups = duplicate_groups(sha, hashes, 0)
    assert groups[10] == groups[250]
    split = make_split(rng.integers(0, 5, 300), groups, 42)
    assert split[10] == split[250]
    assert set(split) == {"train", "tune", "calibration", "test"}


def test_t07_heatmap_goes_back_to_the_right_place():
    image = Image.new("RGB", (600, 400))
    image.paste((200, 100, 50), (200, 100, 500, 300))  # bright area with an off-centre position
    _, geometry = prepare_image(image, 224)
    assert (geometry.left, geometry.top, geometry.right, geometry.bottom) == (200, 100, 500, 300)
    cam = np.zeros((7, 7))
    cam[3, 3] = 1  # centre of the padded square = centre of the bright area (350, 200)
    changed = np.abs(np.asarray(draw_heatmap(image, cam, geometry), float) - np.asarray(image, float)).sum(axis=2)
    row, col = np.unravel_index(changed.argmax(), changed.shape)
    assert abs(col - 350) < 25 and abs(row - 200) < 25
    assert changed[:, :150].sum() == 0
