import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from diafit import config as C
from diafit.data import clean, load_all, load_patient
from diafit.evaluate import out_of_person
from diafit.features import bout_features, build_samples, detect_bouts, insulin_on_board
from diafit.deploy import Deployed, export
from diafit.model import RiskModel, baseline, booster, person_weights
from make_synthetic import write


@pytest.fixture(scope="session")
def patients(tmp_path_factory):
    return load_all(write(tmp_path_factory.mktemp("d")))


@pytest.fixture(scope="session")
def samples(patients):
    return build_samples(patients)


def test_bouts_bridge_short_pause_and_drop_short():
    s = np.zeros(40); s[5:8] = 400; s[9:11] = 400; s[20:22] = 400
    assert detect_bouts(s) == [(5, 6)]


def test_iob_decays_and_ignores_future():
    b = np.zeros(100); b[49] = 4; b[50] = 99
    assert 3.8 < insulin_on_board(b, 50) < 4
    b[50] = 0
    assert insulin_on_board(b, 80) < insulin_on_board(b, 55)


def test_features_do_not_change_when_the_future_does(patients):
    df = next(iter(patients.values()))
    i, n = next(b for b in detect_bouts(df["steps"]) if b[0] > 300)
    alt = df.copy()
    alt.iloc[i:] = 999.0
    k = i - C.GLUCOSE_LAG_MIN // C.BIN_MIN
    alt.iloc[k + 1:i, alt.columns.get_loc("glucose")] = 999.0      # interpolated readings are off limits too
    assert bout_features(df, i, n) == bout_features(alt, i, n)


def test_label_matches_raw_glucose(patients, samples):
    r = samples.iloc[len(samples) // 2]
    g = patients[r["patient"]]["glucose"]
    w = g[(g.index > r["start"]) & (g.index <= r["start"] + pd.Timedelta(minutes=C.HORIZON_MIN))]
    assert r["low"] == int(w.min() < C.LOW)


def test_gap_in_time_is_not_joined(tmp_path):
    f = sorted(write(tmp_path, 1, 3).glob("*.csv"))[0]
    raw = pd.read_csv(f, sep=";").drop(index=range(100, 130))
    raw.to_csv(f, sep=";", index=False)
    assert load_patient(f)["glucose"].isna().sum() >= 30


def test_predictions_and_decisions(samples):
    p, d = out_of_person(samples, booster, C.APP, folds=4)
    assert ((p >= 0) & (p <= 1)).all() and set(d) <= {"low risk", "high risk", "not sure"}


def test_reasons_cover_all_inputs(samples):
    m = RiskModel(booster(), C.APP).fit(samples)
    assert set(m.reasons(samples.head(1))[0]) == set(C.APP)


def test_exercise_file():
    ex = json.loads((Path(__file__).parents[1] / "data/exercises.json").read_text(encoding="utf-8"))
    assert len(ex) == 51
    assert all(e["name"] and e["place"] in ("indoor", "outdoor") and e["steps"] for e in ex)
    assert all(ord(c) < 128 for e in ex for s in e["steps"] for c in s)


def test_filled_glucose_is_removed_and_units_fixed():
    n = 288 * 2
    rng = np.random.default_rng(1)
    df = pd.DataFrame({"glucose": 150 + rng.normal(0, 5, n), "heart_rate": 70 + rng.normal(0, 3, n), "carb_input": 0.0,
                       "bolus_volume_delivered": 0.0})
    df.iloc[100:140, 0] = np.linspace(150, 90, 40)
    df.iloc[[10, 200], 2] = 5
    out = clean(df)
    assert out["glucose"].iloc[101:139].isna().all() and out["glucose"].isna().sum() < 45
    assert out["carb_input"].max() == 50                       # servings became grams
    assert out["bolus_volume_delivered"].isna().all()          # no log is not the same as no insulin


def test_one_long_record_cannot_dominate():
    df = pd.DataFrame({"patient": ["a"] * 700 + ["b"] * 10, "kind": "bout", "low": 0})
    w = pd.Series(person_weights(df)).groupby(df["patient"]).sum()
    assert w["a"] == pytest.approx(C.CAP_BOUTS) and w["b"] == 10


def test_longer_activity_never_lowers_risk(samples):
    m = RiskModel(booster(), C.APP).fit(samples)
    row = samples.head(20)
    ps = [m.predict(row.assign(duration=d)) for d in (15, 30, 60, 90)]
    assert all((b >= a - 1e-9).all() for a, b in zip(ps, ps[1:]))


def test_exported_model_matches_training_model(samples, tmp_path):
    b = samples[samples["kind"] == "bout"]
    m = RiskModel(baseline(), C.SHIPPED).fit(b)
    export(m, tmp_path / "m.json", {})
    d, rows = Deployed(tmp_path / "m.json"), b.head(40)
    p = m.predict(rows)
    mine = [d.predict(glucose=g, trend=t)[0] for g, t in zip(rows["glucose"], rows["trend"])]
    assert np.allclose(p, mine)
    assert [d.decide(x) for x in p] == list(m.decide(p))


def test_app_safety_rules_and_answers():
    from streamlit.testing.v1 import AppTest
    app = str(Path(__file__).parents[1] / "app.py")
    at = AppTest.from_file(app).run()
    assert not at.exception
    at.number_input[0].set_value(65).run()
    assert "already below 70" in at.error[0].value and not at.table
    at.number_input[0].set_value(85).run()
    at.selectbox[0].set_value("↓ falling fast").run()
    assert "Higher risk" in at.error[0].value and not at.subheader
    at.number_input[0].set_value(400).run()
    assert "too little data" in at.warning[0].value
    assert not at.exception


def test_shipped_model_moves_the_right_way():
    d = Deployed(Path(__file__).parents[1] / "models/diafit.json")
    ps = [d.predict(glucose=g, trend=0)[0] for g in range(70, 301, 10)]
    assert ps == sorted(ps, reverse=True)
    assert d.predict(glucose=130, trend=-2)[0] > d.predict(glucose=130, trend=2)[0]
