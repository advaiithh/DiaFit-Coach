"""Baseline, XGBoost, probability calibration and the 'not sure' rule."""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from . import config as C


def baseline():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


# Directions known from physiology and earlier studies. They stop noise from making a what-if absurd,
# such as "walk longer to lower your risk".
MONOTONE = {"glucose": -1, "trend": -1, "duration": 1, "iob": 1}


def person_weights(df):
    """Cap each person's total weight, separately for bouts and ordinary moments."""
    n = df.groupby(["patient", "kind"])["low"].transform("size")
    return np.minimum(1, df["kind"].map({"bout": C.CAP_BOUTS, "rest": C.CAP_REST}) / n).to_numpy()


def booster():
    # Small, heavily regularised trees: the dataset has few people, so depth would memorise them.
    return XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.04, subsample=0.8, colsample_bytree=0.8,
                         min_child_weight=8, reg_lambda=8, random_state=C.SEED, n_jobs=2, eval_metric="logloss")


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


class RiskModel:
    """Classifier + Platt calibration + class-conditional conformal sets.

    Calibration uses out-of-fold scores grouped by person, so it only sees people the scoring model did not.
    """

    def __init__(self, estimator, features, alpha=C.ALPHA):
        self.estimator, self.features, self.alpha = estimator, list(features), alpha

    def fit(self, df, weight=None):
        X, y, groups = df[self.features], df["low"].to_numpy(), df["patient"].to_numpy()
        w = person_weights(df) if weight is None else np.asarray(weight, float)
        bout = (df["kind"] == "bout").to_numpy()
        oof = np.full(len(y), np.nan)
        for tr, te in GroupKFold(min(5, len(np.unique(groups)))).split(X, y, groups):
            oof[te] = self._fit(clone(self.estimator), X.iloc[tr], y[tr], w[tr]).predict_proba(X.iloc[te])[:, 1]
        # Ordinary moments help the classifier, but probabilities are calibrated on real activity only.
        yb, wb = y[bout], person_weights(df[bout])
        self.platt = LogisticRegression(C=1e6).fit(logit(oof[bout])[:, None], yb, sample_weight=wb)
        p = self._calibrate(oof[bout])
        keep = pd.Series(np.arange(len(yb))).groupby(groups[bout]).transform(
            lambda s: np.random.default_rng(C.SEED).permutation(len(s)) < C.CAP_BOUTS).to_numpy(bool)
        self.scores = {0: np.sort(p[keep & (yb == 0)]), 1: np.sort(1 - p[keep & (yb == 1)])}
        self.model = self._fit(clone(self.estimator), X, y, w)
        return self

    @staticmethod
    def _fit(est, X, y, w):
        if hasattr(est, "steps"):
            return est.fit(X, y, **{f"{est.steps[-1][0]}__sample_weight": w})
        est.set_params(monotone_constraints={k: v for k, v in MONOTONE.items() if k in X.columns})
        return est.fit(X, y, sample_weight=w)

    def _calibrate(self, p):
        return self.platt.predict_proba(logit(p)[:, None])[:, 1]

    def predict(self, df):
        return self._calibrate(self.model.predict_proba(df[self.features])[:, 1])

    def decide(self, p):
        """'low risk', 'high risk' or 'not sure' (both or neither outcome is plausible)."""
        def pval(cls, s):
            c = self.scores[cls]
            return (1 + len(c) - np.searchsorted(c, s, side="left")) / (len(c) + 1)
        p = np.asarray(p, float)
        no, yes = pval(0, p) > self.alpha, pval(1, 1 - p) > self.alpha
        return np.where(no & ~yes, "low risk", np.where(yes & ~no, "high risk", "not sure"))

    def reasons(self, df):
        """Per-input push on the log-odds: SHAP values for XGBoost, coefficient x scaled value for logistic."""
        X = df[self.features]
        if hasattr(self.model, "steps"):
            c = self.model[0].transform(X) * self.model[-1].coef_[0]
        else:
            import xgboost as xgb
            c = self.model.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[:, :-1]
        return [dict(zip(self.features, map(float, r))) for r in c]
