from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict
import yaml


@dataclass
class PlantSpec:
    type: str
    sec_kwh_m3_nominal: float
    fuel_mix: Dict[str, float]
    emissions_kgco2_per_kwh: Dict[str, float]

    def emissions_kgco2_per_m3(self) -> float:
        # Weighted emissions factor per kWh times SEC
        ef = 0.0
        for fuel, share in self.fuel_mix.items():
            ef += share * self.emissions_kgco2_per_kwh.get(fuel, 0.0)
        return ef * self.sec_kwh_m3_nominal


def load_plant_specs(data_dir: Path) -> Dict[str, PlantSpec]:
    with (data_dir / "plant_specs.yaml").open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    out: Dict[str, PlantSpec] = {}
    for pid, spec in raw.get("plants", {}).items():
        out[pid] = PlantSpec(
            type=spec.get("type", "desal"),
            sec_kwh_m3_nominal=float(spec.get("sec_kwh_m3_nominal", 3.7)),
            fuel_mix=dict(spec.get("fuel_mix", {})),
            emissions_kgco2_per_kwh=dict(spec.get("emissions_kgco2_per_kwh", {})),
        )
    return out
