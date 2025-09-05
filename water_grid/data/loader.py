from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Any
import yaml
from pathlib import Path


@dataclass
class City:
    id: str
    name: str
    lat: float
    lon: float
    population: int


@dataclass
class Plant:
    id: str
    type: str
    city_id: str
    capacity_m3_per_h: float


@dataclass
class Pipeline:
    source: str
    target: str
    capacity_m3_per_h: float
    length_km: float


@dataclass
class UAEData:
    cities: List[City]
    plants: List[Plant]
    pipelines: List[Pipeline]


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_uae_network(data_dir: Path) -> UAEData:
    raw = load_yaml(data_dir / "uae_network.yaml")
    cities = [City(**c) for c in raw["cities"]]
    plants = [Plant(**p) for p in raw["plants"]]
    pipelines = [Pipeline(**p) for p in raw["pipelines"]]
    return UAEData(cities=cities, plants=plants, pipelines=pipelines)


def load_energy_curves(data_dir: Path) -> Dict[str, Any]:
    return load_yaml(data_dir / "energy_curves.yaml")
