"""Diabetes risk from a short form. Logistic regression, so every result can be explained by its factors."""
import json
import math
from pathlib import Path

FEATURES = ("age", "female", "bmi", "waist", "systolic", "diastolic", "bp_medicine", "smoker")
GROUPS = {"Age": ("age",), "Sex": ("female",), "Weight and waist": ("bmi", "waist"),
          "Blood pressure": ("systolic", "diastolic", "bp_medicine"), "Smoking": ("smoker",)}
MIN_AGE, MAX_AGE = 20, 80  # the survey has adults from 20, and 80 means "80 or more"


def to_features(age: int, sex: str, m: dict) -> dict:
    """m has the measurements of one visit: height_cm, weight_kg, waist_cm, systolic, diastolic, bp_medicine, smoker."""
    return {"age": min(age, MAX_AGE), "female": int(sex == "female"),
            "bmi": m["weight_kg"] / (m["height_cm"] / 100) ** 2, "waist": m["waist_cm"],
            "systolic": m["systolic"], "diastolic": m["diastolic"],
            "bp_medicine": int(m["bp_medicine"]), "smoker": int(m["smoker"])}


class RiskModel:
    def __init__(self, path: Path):
        self.info = json.loads(Path(path).read_text())
        if tuple(self.info["features"]) != FEATURES:
            raise ValueError("The risk model was trained with other inputs")

    def predict(self, features: dict) -> dict:
        """Probability and the share of each factor. A factor is compared with the average person of the training data."""
        parts = {name: coef * (features[name] - mean) / sd for name, coef, mean, sd in
                 zip(FEATURES, self.info["coef"], self.info["mean"], self.info["sd"])}
        probability = 1 / (1 + math.exp(-(self.info["intercept"] + sum(parts.values()))))
        factors = [{"name": group, "effect": round(sum(parts[n] for n in names), 4)} for group, names in GROUPS.items()]
        return {"probability": probability, "threshold": self.info["threshold"],
                "high": probability >= self.info["threshold"],
                "factors": sorted(factors, key=lambda f: -abs(f["effect"])), "model_version": self.info["model_version"]}
