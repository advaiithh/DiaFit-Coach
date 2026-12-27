"""Build the dataset, evaluate, run the personalisation study and save the app model.

python train.py --data data/HUPA-UCM
"""
import argparse
import json
from pathlib import Path
from diafit import config as C
from diafit.data import load_all
from diafit.deploy import export
from diafit.evaluate import MODELS, compare, personalisation, personalisation_table
from diafit.features import build_samples
from diafit.model import RiskModel, booster

SHIP = "2-input logistic (shipped)"

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--data", required=True)
    a.add_argument("--out", default=".")
    a = a.parse_args()
    out = Path(a.out)
    df = build_samples(load_all(a.data))
    b = df[df["kind"] == "bout"]
    per = b.groupby("patient")["low"].agg(["size", "sum"])
    counts = {"people": len(per), "bouts": len(b), "lows": int(b["low"].sum()), "low_rate": float(b["low"].mean()),
              "people_with_a_low": int((per["sum"] > 0).sum()), "largest_person_share": float(per["size"].max() / len(b)),
              "lows_starting_after_activity": float(b.loc[b["low"] == 1, "low_after_end"].mean()),
              "rest_moments": int((df["kind"] == "rest").sum()), "bouts_dropped": df.attrs["dropped"],
              "per_person": per.to_dict("index")}
    print({k: v for k, v in counts.items() if k != "per_person"})
    res, preds = compare(df)
    for k, v in res.items():
        print(f"{k:32s} AUC {v['roc_auc']:.3f} {[round(x, 2) for x in v['roc_auc_ci']]} short {v['roc_auc_short_records_only'] or 0:.3f} "
              f"gain {[round(x, 3) for x in v['auc_gain_vs_baseline_ci']]} PR {v['pr_auc']:.3f} Brier {v['brier']:.4f}/{v['brier_base_rate']:.4f} "
              f"answered {v['answered']:.0%}")
    pers = {"everyone": personalisation_table(personalisation(df, booster, C.APP, (0, 3, 7)))}
    longest = df.groupby("patient")["day"].max()
    for q in longest[longest > 80].index:            # the few people with months of data, one at a time
        pers[q] = personalisation_table(personalisation(df, booster, C.APP, (0, 7, 14, 28, 56), only=q))
    for k, v in pers.items():
        for r in v:
            print(k, r)
    (out / "reports").mkdir(exist_ok=True, parents=True)
    (out / "models").mkdir(exist_ok=True)
    (out / "reports/results.json").write_text(json.dumps({"counts": counts, "models": res, "personalisation": pers}, indent=1))
    keep = b[["patient", "start", *C.APP, "low"]].copy()
    for n in MODELS:
        keep[n], keep[n + " decision"] = preds[n]
    keep.to_csv(out / "reports/predictions.csv", index=False)
    make, feats, rest = MODELS[SHIP]
    export(RiskModel(make(), feats).fit(df if rest else b), out / "models/diafit.json", res[SHIP])
