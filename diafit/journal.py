"""Saved activities, and how the model's estimates compared with what happened."""
import io
import pandas as pd

COLUMNS = ["date", "activity", "glucose_mg_dl", "trend_mg_dl_min", "risk", "answer", "outcome", "lowest_mg_dl", "note"]
OUTCOMES = ["went low", "stayed above 70", "unknown"]
ENOUGH = 20


def to_csv(entries):
    df = pd.DataFrame(entries, columns=COLUMNS)
    for c in ("activity", "note"):      # stop spreadsheet programs from running text as a formula
        df[c] = df[c].fillna("").astype(str).map(lambda s: "'" + s if s[:1] in "=+-@" and s else s)
    return df.to_csv(index=False).encode("utf-8")


def from_csv(raw):
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as e:
        raise ValueError("This file could not be read as a CSV.") from e
    if set(COLUMNS) - set(df.columns):
        raise ValueError("This is not a DiaFit Coach journal file.")
    df = df[COLUMNS]
    if len(df) and not (df["outcome"].isin(OUTCOMES).all() and pd.to_numeric(df["risk"], errors="coerce").between(0, 1).all()):
        raise ValueError("Some rows in this journal file are damaged.")
    df[["activity", "note"]] = df[["activity", "note"]].fillna("").astype(str)
    return df.astype(object).where(df.notna(), None).to_dict("records")


def track_record(entries):
    """Lows the model expected against lows that happened, for entries with a known outcome."""
    known = [e for e in entries if e["outcome"] != "unknown"]
    missed = sum(e["outcome"] == "went low" and e["answer"] == "low risk" for e in known)
    return {"known": len(known), "expected": sum(float(e["risk"]) for e in known),
            "happened": sum(e["outcome"] == "went low" for e in known), "missed": missed, "enough": len(known) >= ENOUGH}


def badges(s):
    return [("First check", s["checks"], 1, "Check before an activity"), ("Careful eyes", s["readings"], 10, "Add 10 readings while tracking"),
            ("Full story", sum(e["outcome"] != "unknown" for e in s["journal"]), 5, "Save 5 activities with a result"),
            ("Quick learner", s["practice"], 5, "Play 5 practice rounds")]
