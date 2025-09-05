from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List
import yaml


@dataclass
class Provider:
    id: str
    name: str
    desal_emissions_kgco2_m3: float
    reuse_emissions_kgco2_m3: float
    energy_cost_usd_per_kwh: float


@dataclass
class ProvidersData:
    providers: Dict[str, Provider]
    city_provider: Dict[str, str]
    plant_provider: Dict[str, str]


def load_providers(data_dir: Path) -> ProvidersData:
    with (data_dir / "providers.yaml").open("r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    providers: Dict[str, Provider] = {}
    for p in raw.get("providers", []):
        # Robust to extra keys: pick only expected fields
        rec = Provider(
            id=str(p.get("id")),
            name=str(p.get("name")),
            desal_emissions_kgco2_m3=float(p.get("desal_emissions_kgco2_m3", 0.0)),
            reuse_emissions_kgco2_m3=float(p.get("reuse_emissions_kgco2_m3", 0.0)),
            energy_cost_usd_per_kwh=float(p.get("energy_cost_usd_per_kwh", 0.0)),
        )
        providers[rec.id] = rec
    return ProvidersData(
        providers=providers,
        city_provider=raw.get("assignments", {}).get("cities", {}),
        plant_provider=raw.get("assignments", {}).get("plants", {}),
    )
