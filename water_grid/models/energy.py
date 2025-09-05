from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


def interpolate_piecewise(points: List[Dict[str, float]], x: float) -> float:
    points = sorted(points, key=lambda p: p["x"])
    x = max(0.0, min(1.0, x))
    for i in range(len(points) - 1):
        x0, y0 = points[i]["x"], points[i]["y"]
        x1, y1 = points[i + 1]["x"], points[i + 1]["y"]
        if x0 <= x <= x1:
            if x1 == x0:
                return y0
            t = (x - x0) / (x1 - x0)
            return y0 * (1 - t) + y1 * t
    return points[-1]["y"]


@dataclass
class EnergyModel:
    desal_curve: List[Dict[str, float]]
    base_kwh_per_m3: float
    per_100m_head_kwh_per_m3: float

    @classmethod
    def from_config(cls, cfg: Dict[str, any]) -> "EnergyModel":
        return cls(
            desal_curve=cfg["desalination"],
            base_kwh_per_m3=cfg["pumping"]["base_kwh_per_m3"],
            per_100m_head_kwh_per_m3=cfg["pumping"]["per_100m_head_kwh_per_m3"],
        )

    def desal_sec_kwh_per_m3(self, flow_fraction: float) -> float:
        return interpolate_piecewise(self.desal_curve, flow_fraction)

    def pumping_kwh_per_m3(self, head_m: float, flow_fraction: float) -> float:
        return self.base_kwh_per_m3 + (head_m / 100.0) * self.per_100m_head_kwh_per_m3
