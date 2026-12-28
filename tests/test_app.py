import time
from pathlib import Path
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from diafit import cgm, journal

APP = str(Path(__file__).parents[1] / "app.py")
PAGES = ["check", "track", "journal", "sensor", "exercises", "how"]


def open_page(name="check", **state):
    at = AppTest.from_file(APP, default_timeout=20)
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    if name != "check":
        at.switch_page(f"views/{name}.py").run()
    assert not at.exception, at.exception
    return at


def page_html(at):
    return " ".join(h.proto.body for h in at.get("html"))


def session(minutes_ago=0, readings=None):
    return {"start": time.time() - minutes_ago * 60, "activity": "Yoga", "glucose": 160.0, "trend": 0.0, "risk": 0.12,
            "answer": "low risk", "readings": readings or [(0, 160.0)]}


def entry(outcome="went low", risk=0.1, answer="low risk", note=""):
    return dict(zip(journal.COLUMNS, ["2026-12-28 09:00", "Yoga", 150, 0.0, risk, answer, outcome, 65, note]))


@pytest.mark.parametrize("name", PAGES)
def test_every_page_opens_empty_and_filled(name):
    open_page(name)
    open_page(name, unit="mmol/L", journal=[entry()], session=session(30), sensor=cgm.example(), activity="Yoga")


@pytest.mark.parametrize("glucose,trend,says,can_track", [
    (65, 0.0, "already low", False), (400, 0.0, "Too high", False), (85, -2.0, "Higher risk", True),
    (130, 0.0, "Not sure", True), (200, 0.0, "Low risk", True)])
def test_check_answers(glucose, trend, says, can_track):
    at = open_page(glucose=float(glucose), trend=trend)
    assert says in page_html(at)
    assert any("Track" in b.label for b in at.button) == can_track


def test_unit_switch_keeps_the_same_glucose():
    at = open_page(glucose=180.0, unit="mmol/L")
    assert at.number_input[0].value == 10.0 and at.session_state["glucose"] == pytest.approx(180)


def test_trend_from_two_readings():
    at = open_page(glucose=130.0)
    at.toggle[0].set_value(True).run()
    at.number_input[1].set_value(160).run()
    assert at.session_state["trend"] == pytest.approx(-2) and "Higher risk" in page_html(at)


def press(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, at.exception


def test_track_then_save():
    at = open_page("track", session=session(125))
    at.radio[0].set_value("No, I stayed above it")
    press(at, "Save to journal")
    assert at.session_state["session"] is None and at.session_state["journal"][0]["outcome"] == "stayed above 70"


def test_cannot_claim_safe_before_two_hours_or_after_a_low():
    at = open_page("track", session=session(40))
    at.radio[0].set_value("No, I stayed above it")
    press(at, "Save to journal")
    assert "not over" in at.error[0].value and not at.session_state["journal"]
    at = open_page("track", session=session(130, [(0, 160.0), (60, 62.0)]))
    at.radio[0].set_value("No, I stayed above it")
    press(at, "Save to journal")
    assert "below" in at.error[0].value and not at.session_state["journal"]


def test_low_reading_while_tracking_tells_you_to_stop():
    assert "You are low now" in page_html(open_page("track", session=session(20, [(0, 160.0), (18, 66.0)])))


def test_choose_exercise_reaches_check():
    at = open_page("exercises")
    press(at, "Choose this")
    assert at.session_state["activity"]


def test_journal_round_trip_and_record():
    es = [entry(note="=1+1"), entry("stayed above 70", 0.3, "not sure"), entry("unknown", 0.9, "high risk")]
    back = journal.from_csv(journal.to_csv(es))
    assert back[0]["note"].startswith("'=") and len(back) == 3
    r = journal.track_record(back)
    assert (r["known"], r["happened"], r["missed"]) == (2, 1, 1) and r["expected"] == pytest.approx(0.4)
    with pytest.raises(ValueError):
        journal.from_csv(b"a,b\n1,2\n")


def test_reads_sensor_exports():
    libre = ("Glucose Data,Generated on,28-12-2026\nDevice,Serial Number,Device Timestamp,Record Type,Historic Glucose mmol/L,Scan Glucose mmol/L\n"
             "FreeStyle,1,03-12-2026 10:00,0,10.0,\nFreeStyle,1,03-12-2026 10:15,1,,8.0\n")
    d = cgm.read_export(libre.encode())
    assert d["glucose"].tolist() == [180, 144] and d["time"].iloc[0] == pd.Timestamp("2026-12-03 10:00")
    dex = "Index,Timestamp (YYYY-MM-DDThh:mm:ss),Event Type,Glucose Value (mg/dL),Glucose Rate of Change (mg/dL/min)\n1,,Name,,\n2,2026-12-03T10:00:00,EGV,120,\n3,2026-12-03T10:15:00,EGV,90,\n"
    g, t, _ = cgm.latest(cgm.read_export(dex))
    assert g == 90 and t == pytest.approx(-2)
    with pytest.raises(cgm.CannotRead):
        cgm.read_export("hello\nworld")


def test_low_episodes_are_counted_once():
    d = pd.DataFrame({"time": pd.date_range("2026-01-01", periods=6, freq="15min"), "glucose": [100, 65, 60, 90, 68, 100]})
    assert cgm.summary(d)["low_episodes"] == 2


def test_dots_match_the_estimate():
    html = page_html(open_page(glucose=130.0))
    assert html.count("aspect-ratio") == 100 and html.count('class="drop"') == 20 and "<svg" not in html
