"""Train and test the diabetes risk model. The rules are in docs/risk-protocol.md.

Run: python -m dr_assistant.risk_train data/nhanes runs/risk
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .risk import FEATURES

TRAIN = {"files": "P_{}", "weight": "WTMECPRP"}
TEST = {"files": "{}_L", "weight": "WTPH2YR"}


def load(folder: Path, cycle: dict) -> tuple[pd.DataFrame, dict]:
    frame = None
    for name in ("DEMO", "BPXO", "BMX", "BPQ", "DIQ", "GHB", "SMQ"):
        part = pd.read_sas(folder / (cycle["files"].format(name) + ".xpt"), format="xport", encoding="infer")
        frame = part if frame is None else frame.merge(part, on="SEQN", how="left")
    steps = {"all": len(frame)}
    frame = frame[(frame.RIDAGEYR >= 20) & (frame.RIDEXPRG != 1)]
    steps["adults, not pregnant"] = len(frame)
    frame = frame[frame.DIQ010.isin([2, 3])]
    steps["no diagnosed diabetes"] = len(frame)
    frame = frame[frame.LBXGH.notna()]
    steps["HbA1c measured"] = len(frame)

    # The survey asks about medicine only after "yes" to high pressure, and about smoking now only after "ever smoked".
    if "BPQ150" in frame:  # 2021-2023
        medicine = frame.BPQ150.map({1: 1, 2: 0})
    else:  # 2017-2020
        medicine = frame.BPQ050A.map({1: 1, 2: 0}).mask(frame.BPQ040A == 2, 0)
    out = pd.DataFrame({
        "age": frame.RIDAGEYR, "female": (frame.RIAGENDR == 2).astype(int), "bmi": frame.BMXBMI, "waist": frame.BMXWAIST,
        "systolic": frame[["BPXOSY1", "BPXOSY2", "BPXOSY3"]].mean(axis=1),
        "diastolic": frame[["BPXODI1", "BPXODI2", "BPXODI3"]].mean(axis=1),
        "bp_medicine": medicine.mask(frame.BPQ020 == 2, 0),
        "smoker": frame.SMQ040.map({1: 1, 2: 1, 3: 0}).mask(frame.SMQ020 == 2, 0),
        "hba1c": frame.LBXGH.round(1), "asian": frame.RIDRETH3 == 6, "weight": frame[cycle["weight"]]})
    out = out.dropna(subset=list(FEATURES)).reset_index(drop=True)
    steps["all inputs known"] = len(out)
    return out, steps


def highest_threshold(y, p, sensitivity: float) -> float:
    """The highest threshold that still finds the needed share of positive people."""
    positive = np.sort(p[y])
    return float(positive[int(np.floor((1 - sensitivity) * len(positive)))])


def quality(y, p, threshold) -> dict:
    flag = p >= threshold
    return {"n": int(len(y)), "positive": round(float(y.mean()), 3), "auroc": round(float(roc_auc_score(y, p)), 3),
            "sensitivity": round(float(flag[y].mean()), 3), "specificity": round(float((~flag[~y]).mean()), 3),
            "sent_to_blood_test": round(float(flag.mean()), 3)}


def main(folder: str, out: str):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    train, train_steps = load(Path(folder), TRAIN)
    x, y = train[list(FEATURES)].to_numpy(float), (train.hba1c >= 5.7).to_numpy()

    folds = StratifiedKFold(5, shuffle=True, random_state=42)
    models = {"logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
              "boosting": HistGradientBoostingClassifier(random_state=42),
              "age_only": make_pipeline(StandardScaler(), LogisticRegression())}
    inputs = {"logistic": x, "boosting": x, "age_only": x[:, :1]}
    cv = {k: cross_val_predict(m, inputs[k], y, cv=folds, method="predict_proba")[:, 1] for k, m in models.items()}
    cv_auroc = {k: round(float(roc_auc_score(y, p)), 4) for k, p in cv.items()}
    print("cross-validation", cv_auroc)
    if cv_auroc["boosting"] - cv_auroc["logistic"] > 0.02:
        raise SystemExit("Boosting is better by more than 0.02. The protocol says to use it, the export must be changed.")
    threshold = highest_threshold(y, cv["logistic"], 0.80)
    for k in ("logistic", "age_only"):
        models[k].fit(inputs[k], y)

    scaler, regression = models["logistic"][0], models["logistic"][1]
    info = {"features": list(FEATURES), "coef": regression.coef_[0].tolist(), "intercept": float(regression.intercept_[0]),
            "mean": scaler.mean_.tolist(), "sd": scaler.scale_.tolist(), "threshold": threshold}
    info["model_version"] = "risk-lr-" + hashlib.sha256(json.dumps(info).encode()).hexdigest()[:8]
    (out / "risk.json").write_text(json.dumps(info, indent=2))

    # The test part is opened only here.
    test, test_steps = load(Path(folder), TEST)
    xt, yt = test[list(FEATURES)].to_numpy(float), (test.hba1c >= 5.7).to_numpy()
    p, p_age = models["logistic"].predict_proba(xt)[:, 1], models["age_only"].predict_proba(xt[:, :1])[:, 1]
    rng, boot = np.random.default_rng(42), []
    for _ in range(2000):
        i = rng.integers(0, len(yt), len(yt))
        a, flag = roc_auc_score(yt[i], p[i]), p[i] >= threshold
        boot.append((a, a - roc_auc_score(yt[i], p_age[i]), flag[yt[i]].mean(), (~flag[~yt[i]]).mean()))
    low, high = np.percentile(np.array(boot), [2.5, 97.5], axis=0).round(3)
    order = np.array_split(np.argsort(p), 10)
    groups = {"women": test.female == 1, "men": test.female == 0, "age 20-39": test.age < 40,
              "age 40-59": test.age.between(40, 59), "age 60+": test.age >= 60, "asian": test.asian}
    known = test.weight.notna() & (test.weight > 0)
    result = {
        "model_version": info["model_version"], "train_people": train_steps, "test_people": test_steps,
        "cv_auroc": cv_auroc, "threshold": round(threshold, 4), "test": quality(yt, p, threshold),
        "ci95": {k: [float(low[j]), float(high[j])] for j, k in
                 enumerate(("auroc", "auroc_minus_age_only", "sensitivity", "specificity"))},
        "age_only_auroc": round(float(roc_auc_score(yt, p_age)), 3),
        "brier": round(float(brier_score_loss(yt, p)), 3), "brier_constant": round(float(brier_score_loss(yt, np.full(len(yt), y.mean()))), 3),
        "calibration": [{"predicted": round(float(p[i].mean()), 3), "real": round(float(yt[i].mean()), 3)} for i in order],
        "weighted_auroc": round(float(roc_auc_score(yt[known], p[known], sample_weight=test.weight[known])), 3),
        "hba1c_6_5": quality((test.hba1c >= 6.5).to_numpy(), p, threshold),
        "groups": {k: quality(yt[g.to_numpy()], p[g.to_numpy()], threshold) for k, g in groups.items()},
        "effect_of_one_sd": dict(zip(FEATURES, np.round(info["coef"], 3).tolist()))}
    (out / "risk_metrics.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:3])
