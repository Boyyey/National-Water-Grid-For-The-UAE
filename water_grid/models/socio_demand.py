from __future__ import annotations

from dataclasses import dataclass
from typing import Dict
import math


@dataclass
class SocioDemandModel:
    base_per_capita_lpd: float = 500.0
    tourism_factor: float = 1.0
    income_elasticity: float = 0.1

    def city_multiplier(self, temperature_c: float, humidity_pct: float, income_index: float = 1.0, tourism_index: float = 1.0, event_boost: float = 1.0) -> float:
        heat = 0.6 + 0.02 * (temperature_c + 0.1 * humidity_pct / 10.0)
        return max(0.7, min(1.9, heat * (1.0 + self.income_elasticity * (income_index - 1.0)) * tourism_index * event_boost))

    def lpd(self, base: float, multiplier: float) -> float:
        return base * multiplier
