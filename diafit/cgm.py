"""Read glucose exports from a sensor app. Everything is returned in mg/dL."""
import csv
import io
import numpy as np
import pandas as pd

MMOL = 18.0
RANGES = [("Below 70", -np.inf, 70), ("70 to 180", 70, 180.0001), ("Above 180", 180.0001, np.inf)]


class CannotRead(ValueError):
    pass


def _header_row(lines):
    """Libre and Dexcom exports can put details above the real header."""
    for i, line in enumerate(lines[:15]):
        low = line.lower()
        if "glucose" in low and "time" in low:
            return i
    raise CannotRead("No header row with a time column and a glucose column was found.")


def read_export(raw):
    text = raw.decode("utf-8-sig", errors="replace") if isinstance(raw, bytes) else raw
    lines = text.splitlines()
    start = _header_row(lines)
    head = lines[start]
    sep = max(",;\t", key=head.count)
    df = pd.read_csv(io.StringIO("\n".join(lines[start:])), sep=sep, dtype=str, quoting=csv.QUOTE_MINIMAL, on_bad_lines="skip")
    df.columns = [str(c).strip() for c in df.columns]
    tcol = next(c for c in df.columns if "time" in c.lower())
    gcols = [c for c in df.columns if "glucose" in c.lower() and "rate" not in c.lower()]
    if not gcols:
        raise CannotRead("No glucose column was found.")
    # Libre keeps automatic and scanned readings in separate columns; use whichever is filled.
    num = pd.concat([pd.to_numeric(df[c].str.replace(",", ".", regex=False), errors="coerce") for c in gcols], axis=1)
    g = num.bfill(axis=1).iloc[:, 0]
    iso = df[tcol].str.match(r"^\s*\d{4}-", na=False).mean() > 0.5
    t = pd.to_datetime(df[tcol], errors="coerce", format="mixed", dayfirst=not iso)
    if getattr(t.dt, "tz", None) is not None:
        t = t.dt.tz_localize(None)
    out = pd.DataFrame({"time": t, "glucose": g}).dropna()
    if "mmol" in " ".join(gcols).lower() or (len(out) and out["glucose"].max() < 35):
        out["glucose"] *= MMOL
    out = out[out["glucose"].between(20, 600)].drop_duplicates("time").sort_values("time", ignore_index=True)
    if len(out) < 2:
        raise CannotRead("The file has fewer than two usable glucose readings.")
    return out


def summary(df):
    g = df["glucose"]
    below = (g < 70).to_numpy()
    gap = df["time"].diff().dt.total_seconds().fillna(0).to_numpy() > 45 * 60
    starts = below & (~np.r_[False, below[:-1]] | gap)
    return {"mean": float(g.mean()), "readings": len(g), "days": (df["time"].max() - df["time"].min()) / pd.Timedelta(days=1),
            "low_episodes": int(starts.sum()),
            "share": {n: float(((g >= a) & (g < b)).mean()) for n, a, b in RANGES}}


def by_hour(df):
    g = df.groupby(df["time"].dt.hour)["glucose"]
    return pd.DataFrame({"low": g.quantile(.1), "mid": g.median(), "high": g.quantile(.9)}).rename_axis("hour").reset_index()


def latest(df):
    """Last reading and its trend in mg/dL per minute, or None when there is no reading 10 to 20 min earlier."""
    end = df.iloc[-1]
    mins = (end["time"] - df["time"]).dt.total_seconds() / 60
    past = df[mins.between(10, 20)]
    if past.empty:
        return float(end["glucose"]), None, end["time"]
    i = (mins[past.index] - 15).abs().idxmin()
    return float(end["glucose"]), float((end["glucose"] - df.loc[i, "glucose"]) / mins[i]), end["time"]


def example(days=7, seed=3):
    """Made-up readings so people can try the page without a file."""
    rng, n = np.random.default_rng(seed), days * 96
    t = pd.date_range("2026-01-05", periods=n, freq="15min")
    g = np.empty(n)
    g[0] = 140
    for i in range(1, n):
        meal = 26 * (t[i].hour in (8, 13, 20) and t[i].minute < 45)
        g[i] = np.clip(g[i - 1] + 0.12 * (118 - g[i - 1]) + meal + rng.normal(0, 13), 52, 320)
    return pd.DataFrame({"time": t, "glucose": g.round()})
