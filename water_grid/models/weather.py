from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd
import requests


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


@dataclass
class WeatherClient:
    cache_dir: Path

    def _cache_path(self, lat: float, lon: float, days: int) -> Path:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        key = f"{lat:.3f}_{lon:.3f}_{days}.parquet".replace("-", "m")
        return self.cache_dir / key

    def fetch_hourly(self, lat: float, lon: float, days: int = 7) -> pd.DataFrame:
        path = self._cache_path(lat, lon, days)
        if path.exists():
            return pd.read_parquet(path)
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,relative_humidity_2m,dew_point_2m,precipitation,wind_speed_10m",
            "forecast_days": days,
            "timezone": "auto",
        }
        r = requests.get(OPEN_METEO_URL, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()["hourly"]
        df = pd.DataFrame(data)
        df["time"] = pd.to_datetime(df["time"])
        df.to_parquet(path, index=False)
        return df


def demand_multiplier_from_weather(row: pd.Series) -> float:
    temp = float(row.get("temperature_2m", 30.0))
    humidity = float(row.get("relative_humidity_2m", 50.0))
    heat_index = temp + 0.1 * humidity / 10.0
    return max(0.8, min(1.6, 0.6 + 0.02 * heat_index))
