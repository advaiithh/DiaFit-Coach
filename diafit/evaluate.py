"""Evaluation on people the model has never seen, tested on real activity bouts only."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from . import config as C
from .model import RiskModel, baseline, booster, person_weights

# name: (estimator, inputs, also train on ordinary moments)
MODELS = {
    "3-input logistic (baseline)": (baseline, C.BASE, False),
    "2-input logistic (shipped)": (baseline, C.SHIPPED, False),
    "3-input logistic + rest": (baseline, C.BASE, True),
    "XGBoost, app inputs, bouts only": (booster, C.APP, False),
    "XGBoost, 3 inputs + rest": (booster, C.BASE, True),
    "XGBoost, app inputs + rest": (booster, C.APP, True),
    "XGBoost, all inputs + rest": (booster, C.FULL, True),
}


def out_of_person(df, make, features, rest=True, folds=10):
    """Predictions for every bout, in the order of df[df.kind == 'bout']."""
    b = df[df["kind"] == "bout"]
    p, d = np.full(len(b), np.nan), np.empty(len(b), dtype=object)
    for _, te in GroupKFold(min(folds, b["patient"].nunique())).split(b, b["low"], b["patient"]):
        train = df[~df["patient"].isin(set(b["patient"].iloc[te]))]
        m = RiskModel(make(), features).fit(train if rest else train[train["kind"] == "bout"])
        p[te] = m.predict(b.iloc[te])
        d[te] = m.decide(p[te])
    return p, d


def bootstrap(b, fn, n=1000):
    """95% interval, resampling whole people because one person's bouts are not independent."""
    rng, y = np.random.default_rng(C.SEED), b["low"].to_numpy()
    unit = b["patient"] if b["patient"].nunique() > 1 else b["block"]      # one person: resample blocks of bouts
    idx = [np.flatnonzero(unit == q) for q in unit.unique()]
    vals = []
    for _ in range(n):
        s = np.concatenate([idx[j] for j in rng.integers(len(idx), size=len(idx))])
        if 0 < y[s].sum() < len(s):
            vals.append(fn(s))
    return [float(v) for v in np.percentile(vals, [2.5, 97.5])]


def summarise(b, p, d):
    """All figures are person-weighted, so the longest record cannot decide the result."""
    y, w = b["low"].to_numpy(), person_weights(b)
    lo, hi = d == "low risk", d == "high risk"
    rate = np.average(y, weights=w)
    r = lambda m, v: float(np.average(v[m], weights=w[m])) if m.any() else None
    short = b.groupby("patient")["low"].transform("size").to_numpy() < 60
    return {
        "roc_auc": float(roc_auc_score(y, p, sample_weight=w)),
        "roc_auc_ci": bootstrap(b, lambda s: roc_auc_score(y[s], p[s], sample_weight=w[s])),
        "roc_auc_unweighted": float(roc_auc_score(y, p)),
        "roc_auc_short_records_only": float(roc_auc_score(y[short], p[short])) if 0 < y[short].sum() < short.sum() else None,
        "pr_auc": float(average_precision_score(y, p, sample_weight=w)), "base_rate": float(rate),
        "brier": float(brier_score_loss(y, p, sample_weight=w)), "brier_base_rate": float(rate * (1 - rate)),
        "answered": r(np.ones(len(y), bool), (lo | hi).astype(float)),
        "lows_called_low_risk": r(y == 1, lo.astype(float)), "lows_called_high_risk": r(y == 1, hi.astype(float)),
        "low_rate_when_low_risk": r(lo, y), "low_rate_when_high_risk": r(hi, y), "low_rate_when_not_sure": r(~lo & ~hi, y),
    }


def compare(df):
    b = df[df["kind"] == "bout"]
    y, w, res, preds = b["low"].to_numpy(), person_weights(b), {}, {}
    for name, (make, feats, rest) in MODELS.items():
        preds[name] = out_of_person(df, make, feats, rest)
        res[name] = summarise(b, *preds[name])
        base = preds["3-input logistic (baseline)"][0]
        q = preds[name][0]
        res[name]["auc_gain_vs_baseline_ci"] = bootstrap(
            b, lambda s: roc_auc_score(y[s], q[s], sample_weight=w[s]) - roc_auc_score(y[s], base[s], sample_weight=w[s]))
    return res, preds


def personalisation(df, make, features, days, own_weight=3, only=None):
    """Add a person's first k days to training; always test on the same later bouts (from day max(days))."""
    cut, rows = max(days), []
    for pid in [only] if only else df["patient"].unique():
        me, others = df[df["patient"] == pid], df[df["patient"] != pid]
        test = me[(me["day"] >= cut) & (me["kind"] == "bout")]
        if test.empty:
            continue
        for k in days:
            own = me[me["elapsed"] + C.HORIZON_MIN / 1440 <= k]      # labels must be known by day k
            w = np.r_[person_weights(others), np.full(len(own), float(own_weight))]
            p = RiskModel(make(), features).fit(pd.concat([others, own]), w).predict(test)
            rows.append(pd.DataFrame({"patient": pid, "days": k, "low": test["low"].to_numpy(), "p": p, "block": test["day"].to_numpy() // 7}))
    return pd.concat(rows, ignore_index=True)


def personalisation_table(r):
    zero, out = r[r["days"] == r["days"].min()].reset_index(drop=True), []
    w = person_weights(zero.assign(kind="bout"))
    y, p0 = zero["low"].to_numpy(), zero["p"].to_numpy()
    for k, s in r.groupby("days"):
        p = s["p"].to_numpy()
        out.append({"days": int(k), "people": int(s["patient"].nunique()), "test_bouts": len(s), "test_lows": int(y.sum()),
                    "roc_auc": float(roc_auc_score(y, p, sample_weight=w)), "brier": float(brier_score_loss(y, p, sample_weight=w)),
                    "brier_change_ci": bootstrap(zero, lambda i: np.average((p[i] - y[i]) ** 2 - (p0[i] - y[i]) ** 2, weights=w[i]))})
    return out
