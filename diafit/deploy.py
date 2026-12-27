"""Export the shipped logistic model as readable JSON, so the app needs no pickle and no scikit-learn."""
import json
from pathlib import Path
import numpy as np
from . import config as C


def export(model, path, metrics):
    scale, lr = model.model[0], model.model[-1]
    Path(path).write_text(json.dumps({
        "features": model.features, "mean": scale.mean_.tolist(), "scale": scale.scale_.tolist(),
        "coef": lr.coef_[0].tolist(), "intercept": float(lr.intercept_[0]),
        "platt": [float(model.platt.coef_[0, 0]), float(model.platt.intercept_[0])],
        "alpha": model.alpha, "scores": {str(k): v.round(5).tolist() for k, v in model.scores.items()},
        "metrics": metrics}, indent=1))


class Deployed:
    def __init__(self, path):
        self.m = json.loads(Path(path).read_text())

    def predict(self, **inputs):
        m = self.m
        z = [(inputs[f] - a) / s * c for f, a, s, c in zip(m["features"], m["mean"], m["scale"], m["coef"])]
        x = m["platt"][0] * (sum(z) + m["intercept"]) + m["platt"][1]
        return float(1 / (1 + np.exp(-x))), dict(zip(m["features"], z))

    def decide(self, p):
        def plausible(cls, s):
            c = self.m["scores"][cls]
            return (1 + sum(v >= s for v in c)) / (len(c) + 1) > self.m["alpha"]
        no, yes = plausible("0", p), plausible("1", 1 - p)
        return "low risk" if no and not yes else "high risk" if yes and not no else "not sure"


def assess(model, glucose, trend):
    """Fixed safety rules first; the model only speaks inside the range it was trained on."""
    if glucose < C.LOW:
        return {"decision": "already low", "p": None, "reasons": {}}
    if glucose > 300:
        return {"decision": "out of range", "p": None, "reasons": {}}
    p, why = model.predict(glucose=glucose, trend=trend)
    return {"decision": model.decide(p), "p": p, "reasons": why}
