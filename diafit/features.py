"""Turn a 5-minute time series into one row per activity bout. Features never look past the start."""
import numpy as np
import pandas as pd
from . import config as C


def detect_bouts(steps):
    """Return (start, length) in bins for sustained stepping."""
    active = np.asarray(steps) >= C.STEPS_ACTIVE
    bouts, i, n = [], 0, len(active)
    while i < n:
        if not active[i]:
            i += 1
            continue
        end = j = i
        while j < n and j - end <= C.MAX_GAP_BINS + 1:
            if active[j]:
                end = j
            j += 1
        length = end - i + 1
        if length * C.BIN_MIN >= C.MIN_BOUT_MIN:
            bouts.append((i, length))
        i = end + 1
    return bouts


def insulin_on_board(bolus, i):
    """Linear decay of boluses given before bin i. A simple proxy, not a clinical IOB model."""
    n = C.INSULIN_ACTION_MIN // C.BIN_MIN
    past = np.asarray(bolus[max(0, i - n):i], float)
    age = np.arange(len(past), 0, -1)
    return float(np.sum(past * (1 - age / (n + 1))))      # NaN (no insulin log) stays NaN


def bout_features(df, i, length):
    b = C.BIN_MIN
    g, k = df["glucose"].to_numpy(), i - C.GLUCOSE_LAG_MIN // b
    if k < 24:
        return None
    hour = df.index[i].hour + df.index[i].minute / 60
    day = g[max(0, k - 288 + 1):k + 1]
    hr = df["heart_rate"].to_numpy()[i - 3:i]
    return {
        "glucose": g[k],
        "trend": (g[k] - g[k - 3]) / 15,                       # mg/dL per minute
        "duration": min(length * b, C.MAX_BOUT_MIN),
        "iob": insulin_on_board(df["bolus_volume_delivered"].to_numpy(), i),
        "carbs_2h": df["carb_input"].to_numpy()[i - 24:i].sum(),
        "steps_1h": df["steps"].to_numpy()[i - 12:i].sum(),
        "heart_rate": np.nanmean(hr) if np.isfinite(hr).any() else np.nan,
        "hour_sin": np.sin(2 * np.pi * hour / 24), "hour_cos": np.cos(2 * np.pi * hour / 24),
        "glucose_sd_1h": np.std(g[k - 11:k + 1]),
        "glucose_min_2h": np.min(g[k - 23:k + 1]),
        "pct_low_24h": np.nanmean(day < C.LOW),
        "slope_30": (g[k] - g[k - 6]) / 30,
        "basal_1h": np.nansum(df["basal_rate"].to_numpy()[i - 12:i]),
    }


def build_samples(patients):
    rows, dropped = [], {"history_or_gap": 0, "already_low": 0}
    h = C.HORIZON_MIN // C.BIN_MIN
    for pid, df in patients.items():
        g = df["glucose"].to_numpy()
        bouts = detect_bouts(df["steps"])
        busy = np.zeros(len(df), bool)
        for i, length in bouts:
            busy[max(0, i - 6):i + length] = True
        rest = [(i, 0) for i in range(27, len(df), C.REST_EVERY_MIN // C.BIN_MIN) if not busy[i]]
        for i, length in bouts + rest:
            kind = "bout" if length else "rest"
            f = bout_features(df, i, length)
            future = g[i + 1:i + 1 + h]
            if f is None or not np.isfinite(g[i - 27:i + 1]).all() or len(future) < h or not np.isfinite(future).all():
                dropped["history_or_gap"] += kind == "bout"
                continue
            if f["glucose"] < C.LOW or g[i] < C.LOW:   # already low: a safety rule handles this, not a model
                dropped["already_low"] += kind == "bout"
                continue
            rows.append({"patient": pid, "kind": kind, "start": df.index[i], "day": (df.index[i] - df.index[0]).days,
                         "elapsed": (df.index[i] - df.index[0]) / pd.Timedelta(days=1),
                         **f, "low": int(future.min() < C.LOW), "min_glucose": future.min(),
                         "low_after_end": bool(future.min() < C.LOW and (np.argmax(future < C.LOW) + 1) > length)})
    out = pd.DataFrame(rows).sort_values(["patient", "start"], ignore_index=True)
    out.attrs["dropped"] = dropped
    return out
