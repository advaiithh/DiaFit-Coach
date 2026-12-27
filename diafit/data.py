"""Load HUPA-UCM preprocessed files (one semicolon-separated CSV per person)."""
from pathlib import Path
import numpy as np
import pandas as pd
from . import config as C
from .config import BIN_MIN

COLUMNS = ["glucose", "calories", "heart_rate", "steps", "basal_rate", "bolus_volume_delivered", "carb_input"]
EVENTS = ["steps", "bolus_volume_delivered", "carb_input", "calories"]


def load_patient(path):
    df = pd.read_csv(path, sep=None, engine="python")
    df.columns = [c.strip().lower() for c in df.columns]
    missing = {"time", *COLUMNS} - set(df.columns)
    if missing:
        raise ValueError(f"{path}: missing columns {sorted(missing)}")
    df["time"] = pd.to_datetime(df["time"])
    df = df.drop_duplicates("time").set_index("time").sort_index()[COLUMNS].apply(pd.to_numeric, errors="coerce")
    df = df.asfreq(f"{BIN_MIN}min")          # makes gaps explicit instead of silently joining them
    df[EVENTS] = df[EVENTS].fillna(0)
    return clean(df)


def straight_runs(x, min_bins):
    """Mask points inside long perfectly straight stretches (linear interpolation or a stuck value)."""
    x = np.asarray(x, float)
    flat = np.r_[False, np.abs(np.diff(x, 2)) < 1e-6, False].astype(int)
    edges = np.diff(np.r_[0, flat, 0])
    mask = np.zeros(len(x), bool)
    for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
        if b - a >= min_bins:
            mask[a:b] = True
    return mask


def clean(df):
    df, days = df.copy(), max(len(df) * BIN_MIN / 1440, 1)
    df.loc[straight_runs(df["glucose"], C.FILLED_RUN_BINS), "glucose"] = np.nan
    df.loc[straight_runs(df["heart_rate"], 12), "heart_rate"] = np.nan
    if df["carb_input"].max() <= C.GRAMS_IF_ENTRY_OVER:
        df["carb_input"] *= 10
    if df["carb_input"].sum() / days < C.MIN_CARBS_PER_DAY:
        df["carb_input"] = np.nan
    if df["bolus_volume_delivered"].sum() / days < C.MIN_BOLUS_PER_DAY:
        df["bolus_volume_delivered"] = np.nan
    return df


def load_all(folder):
    files = sorted(Path(folder).rglob("HUPA????P.csv"))
    if not files:
        raise FileNotFoundError(f"No HUPA*.csv under {folder}. See README, 'Get the data'.")
    return {f.stem: load_patient(f) for f in files}
