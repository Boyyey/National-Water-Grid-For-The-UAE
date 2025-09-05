from __future__ import annotations

import numpy as np
import pandas as pd
from pathlib import Path
from water_grid.sim.simulator import WaterGridSimulator


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def calibrate(target_csv: str, steps: int = 168):
    target = pd.read_csv(target_csv)
    target_series = target["demand_m3ph"].values[:steps]

    best = {"loss": 1e18}
    for leak in np.linspace(0.02, 0.12, 6):
        for lpd in np.linspace(350, 700, 8):
            sim = WaterGridSimulator(leakage_rate=float(leak), base_per_capita_lpd=float(lpd))
            hist = sim.run(num_steps=steps)
            pred = np.array([h["demand_total"] for h in hist])
            loss = rmse(target_series, pred)
            if loss < best["loss"]:
                best = {"leakage_rate": float(leak), "base_per_capita_lpd": float(lpd), "loss": float(loss)}
    return best


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("target_csv", help="CSV with column demand_m3ph")
    ap.add_argument("--steps", type=int, default=168)
    args = ap.parse_args()
    res = calibrate(args.target_csv, args.steps)
    print(res)
