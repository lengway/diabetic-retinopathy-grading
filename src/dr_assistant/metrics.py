"""Metrics, calibration and threshold selection from docs/verification-plan.md (E04, E05)."""
import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.metrics import (average_precision_score, cohen_kappa_score, confusion_matrix,
                             f1_score, roc_auc_score)

GRADES = [0, 1, 2, 3, 4]


def softmax(logits: np.ndarray, temperature: float = 1.0) -> np.ndarray:
    z = np.asarray(logits, dtype=np.float64) / temperature
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


def referable_score(probs: np.ndarray) -> np.ndarray:
    return np.asarray(probs)[..., 2:].sum(axis=-1)


def qwk(y, pred) -> float:
    return float(cohen_kappa_score(y, pred, weights="quadratic", labels=GRADES))


def nll(y, probs) -> float:
    return float(-np.log(np.clip(probs[np.arange(len(y)), y], 1e-12, 1)).mean())


def brier(y, probs) -> float:
    return float(((probs - np.eye(5)[y]) ** 2).sum(axis=1).mean())


def ece(y, probs, bins: int = 15) -> float:
    """Average gap between confidence and accuracy, weighted by bin size."""
    confidence, correct = probs.max(axis=1), probs.argmax(axis=1) == y
    index = np.minimum((confidence * bins).astype(int), bins - 1)
    return float(sum((index == b).mean() * abs(correct[index == b].mean() - confidence[index == b].mean())
                     for b in range(bins) if (index == b).any()))


def fit_temperature(y, logits) -> float:
    """One number T that minimises NLL on the calibration part. It does not change the argmax."""
    result = minimize_scalar(lambda t: nll(y, softmax(logits, np.exp(t))), bounds=(-3, 3), method="bounded")
    return float(np.exp(result.x))


def sensitivity_specificity(truth, score, threshold) -> tuple[float, float]:
    flag = score >= threshold
    return float(flag[truth].mean()), float((~flag[~truth]).mean())


def choose_threshold(y, score, min_specificity: float = 0.90) -> float:
    """Among thresholds with specificity >= 0.90 take the best sensitivity, then the best specificity."""
    truth = np.asarray(y) >= 2
    best = (-1.0, -1.0, 1.0)
    for t in np.unique(score):
        sens, spec = sensitivity_specificity(truth, score, t)
        if spec >= min_specificity:
            best = max(best, (sens, spec, float(t)))
    return best[2]


def evaluate(y, logits, temperature: float, threshold: float) -> dict:
    y = np.asarray(y)
    raw, probs = softmax(logits), softmax(logits, temperature)
    pred, score, truth = probs.argmax(axis=1), referable_score(probs), y >= 2
    sens, spec = sensitivity_specificity(truth, score, threshold)
    return {
        "n": int(len(y)), "qwk": qwk(y, pred), "accuracy": float((pred == y).mean()),
        "macro_f1": float(f1_score(y, pred, average="macro", labels=GRADES, zero_division=0)),
        "confusion": confusion_matrix(y, pred, labels=GRADES).tolist(),
        "auroc": float(roc_auc_score(truth, score)), "auprc": float(average_precision_score(truth, score)),
        "sensitivity": sens, "specificity": spec,
        "nll_before": nll(y, raw), "nll_after": nll(y, probs),
        "brier_before": brier(y, raw), "brier_after": brier(y, probs),
        "ece_before": ece(y, raw), "ece_after": ece(y, probs),
    }


def bootstrap(y, logits, temperature, threshold, groups, n: int = 2000, seed: int = 42) -> dict:
    """95% percentile intervals. Whole duplicate groups are resampled, not single images."""
    rng = np.random.default_rng(seed)
    y, groups = np.asarray(y), np.asarray(groups)
    members = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    probs = softmax(logits, temperature)
    pred, score = probs.argmax(axis=1), referable_score(probs)
    values = {"qwk": [], "auroc": [], "sensitivity": [], "specificity": []}
    skipped = 0
    for _ in range(n):
        idx = np.concatenate([members[i] for i in rng.integers(0, len(members), len(members))])
        truth = y[idx] >= 2
        if truth.all() or not truth.any():
            skipped += 1
            continue
        sens, spec = sensitivity_specificity(truth, score[idx], threshold)
        for key, value in (("qwk", qwk(y[idx], pred[idx])), ("auroc", roc_auc_score(truth, score[idx])),
                           ("sensitivity", sens), ("specificity", spec)):
            values[key].append(value)
    out = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in values.items()}
    out["resamples"], out["skipped"] = n, skipped
    return out
