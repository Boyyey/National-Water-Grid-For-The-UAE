from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass
class PressureZone:
    id: str
    min_pressure_m: float
    max_pressure_m: float


class Hydraulics:
    def __init__(self, default_head_m: float = 80.0) -> None:
        self.default_head_m = default_head_m
        self.zones: Dict[str, PressureZone] = {
            "Z1": PressureZone(id="Z1", min_pressure_m=30.0, max_pressure_m=120.0),
            "Z2": PressureZone(id="Z2", min_pressure_m=25.0, max_pressure_m=110.0),
        }
        self.city_zone: Dict[str, str] = {}

    def assign_city_zone(self, city_id: str, zone_id: str) -> None:
        self.city_zone[city_id] = zone_id

    def check_pressure(self, city_id: str, head_m: float) -> Tuple[bool, float]:
        zone_id = self.city_zone.get(city_id, "Z1")
        zone = self.zones.get(zone_id, self.zones["Z1"])
        within = zone.min_pressure_m <= head_m <= zone.max_pressure_m
        penalty = 0.0 if within else min(abs(head_m - zone.max_pressure_m), abs(head_m - zone.min_pressure_m))
        return within, penalty

    def max_flow_for_pipeline(self, length_km: float, design_capacity_m3ph: float, head_m: float) -> float:
        # Simplified: reduce capacity if head is low or length is long
        head_factor = max(0.5, min(1.0, head_m / self.default_head_m))
        length_factor = max(0.5, min(1.0, 1.0 - 0.001 * max(0.0, length_km - 20)))
        return design_capacity_m3ph * head_factor * length_factor
