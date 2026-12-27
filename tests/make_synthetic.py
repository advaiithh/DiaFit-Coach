"""Fake files in the HUPA-UCM layout. For testing the code only: never report metrics from these."""
from pathlib import Path
import numpy as np
import pandas as pd


def write(folder, people=8, days=12, seed=0):
    rng, folder = np.random.default_rng(seed), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for q in range(people):
        n = days * 288
        t = pd.date_range("2020-01-01", periods=n, freq="5min")
        steps = rng.poisson(8, n).astype(float)
        for d in range(days):
            for _ in range(3):
                s = d * 288 + rng.integers(90, 260)
                steps[s:s + rng.integers(4, 14)] = rng.integers(300, 600)
        g = np.empty(n)
        g[0] = 140
        for i in range(1, n):
            g[i] = np.clip(g[i - 1] + 0.03 * (140 - g[i - 1]) + rng.normal(0, 4) - 5 * (steps[i] > 250), 45, 350)
        pd.DataFrame({"time": t, "glucose": g, "calories": 6.0, "heart_rate": 70 + steps / 10, "steps": steps,
                      "basal_rate": 0.07, "bolus_volume_delivered": np.where(rng.random(n) < .01, 4.0, 0),
                      "carb_input": np.where(rng.random(n) < .01, 40.0, 0)}).to_csv(folder / f"HUPA{q:04d}P.csv", sep=";", index=False)
    return folder
