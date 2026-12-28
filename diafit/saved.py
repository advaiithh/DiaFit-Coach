"""What is kept in the person's browser, and strict checks when reading it back."""
import json
import math
import time
from . import journal

SETTINGS = {"unit": ["mg/dL", "mmol/L"], "size": ["Normal", "Large", "Extra large"], "guided": [True, False],
            "motion": [True, False], "sound": [True, False], "welcomed": [True, False]}
COUNTS = ["checks", "readings", "practice"]
ANSWERS = ["low risk", "not sure", "high risk"]


def _num(x, lo, hi):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and lo <= x <= hi


def dump(s):
    return json.dumps({"settings": {k: s[k] for k in SETTINGS}, "counts": {k: s[k] for k in COUNTS}, "journal": s["journal"], "session": s["session"]})


def _session(x):
    ok = (isinstance(x, dict) and _num(x.get("start"), 1.6e9, time.time() + 300) and _num(x.get("glucose"), 20, 600)
          and _num(x.get("trend"), -10, 10) and _num(x.get("risk"), 0, 1) and x.get("answer") in ANSWERS and isinstance(x.get("activity"), str)
          and isinstance(x.get("readings"), list) and x["readings"]
          and all(isinstance(r, list) and len(r) == 2 and _num(r[0], 0, 1e5) and _num(r[1], 20, 600) for r in x["readings"]))
    if not ok or time.time() - x["start"] > 24 * 3600:
        return None
    return {**{k: x[k] for k in ("start", "glucose", "trend", "risk", "answer")}, "activity": x["activity"][:60], "readings": [tuple(r) for r in x["readings"]]}


def load(text):
    """Return only the parts that are valid. Damaged data is dropped, never shown."""
    try:
        d = json.loads(text)
        assert isinstance(d, dict)
    except (ValueError, AssertionError, TypeError):
        return {}
    out, sett, cnt = {}, d.get("settings"), d.get("counts")
    if isinstance(sett, dict):
        out.update({k: sett[k] for k, ok in SETTINGS.items() if any(sett.get(k) is o or (isinstance(o, str) and sett.get(k) == o) for o in ok)})
    if isinstance(cnt, dict):
        out.update({k: int(cnt[k]) for k in COUNTS if _num(cnt.get(k), 0, 1e6)})
    try:
        es = d.get("journal")
        if isinstance(es, list) and all(isinstance(e, dict) for e in es):
            out["journal"] = journal.from_csv(journal.to_csv(es)) if es else []
    except (ValueError, KeyError):
        pass
    out["session"] = _session(d.get("session"))
    return out
