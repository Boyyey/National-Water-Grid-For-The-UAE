from __future__ import annotations

import math
from typing import Dict, List, Any

import numpy as np

from pathlib import Path
from water_grid.data.loader import load_uae_network, load_energy_curves
from water_grid.data.providers import load_providers
from water_grid.models.weather import WeatherClient, demand_multiplier_from_weather
from water_grid.models.energy import EnergyModel
from water_grid.models.hydraulics import Hydraulics
from water_grid.models.hazen_williams import HazenWilliams
from water_grid.models.outages import Outages
from water_grid.data.gis_loader import load_geojson_pipelines
from water_grid.data.plant_specs import load_plant_specs
from water_grid.models.socio_demand import SocioDemandModel


class WaterGridSimulator:
    def __init__(
        self,
        data_dir: str | Path = "data",
        storage_capacity: float = 5_000_000.0,
        initial_storage: float = 2_000_000.0,
        leakage_rate: float = 0.05,
        base_per_capita_lpd: float = 500.0,
        head_m: float = 80.0,
        random_seed: int | None = 42,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.uae = load_uae_network(self.data_dir)
        self.providers = load_providers(self.data_dir)
        self.energy_cfg = load_energy_curves(self.data_dir)
        self.energy = EnergyModel.from_config(self.energy_cfg)
        self.weather = WeatherClient(cache_dir=Path(".cache/weather"))
        self.hydraulics = Hydraulics(default_head_m=head_m)
        self.outages = Outages(seed=random_seed)
        self.hazen = HazenWilliams()
        self.geo_pipes = load_geojson_pipelines(self.data_dir / "gis_network.geojson") if (self.data_dir / "gis_network.geojson").exists() else []
        self.plant_specs = load_plant_specs(self.data_dir)
        self.socio = SocioDemandModel(base_per_capita_lpd=base_per_capita_lpd)

        self.leakage_rate = leakage_rate
        self.storage_capacity = storage_capacity
        self.storage_level = min(max(initial_storage, 0.0), storage_capacity)
        self.base_per_capita_lpd = base_per_capita_lpd
        self.head_m = head_m

        self._weather_forecasts = {}

        # Assign zones (simple round-robin)
        zones = ["Z1", "Z2"]
        for i, c in enumerate(self.uae.cities):
            self.hydraulics.assign_city_zone(c.id, zones[i % len(zones)])

        # Initialize outages params
        for p in self.uae.plants:
            self.outages.set_plant(p.id)
        for pl in self.uae.pipelines:
            key = f"{pl.source}->{pl.target}"
            self.outages.set_pipeline(key)

    def _get_city_weather(self, city_id: str):
        city = next(c for c in self.uae.cities if c.id == city_id)
        key = (city.lat, city.lon)
        if key not in self._weather_forecasts:
            self._weather_forecasts[key] = self.weather.fetch_hourly(city.lat, city.lon, days=7)
        return self._weather_forecasts[key]

    def _hour_index(self, t: int) -> int:
        return t % (24 * 7)

    def _city_demand_m3_per_h(self, city_id: str, t: int) -> float:
        city = next(c for c in self.uae.cities if c.id == city_id)
        df = self._get_city_weather(city_id)
        row = df.iloc[self._hour_index(t)]
        mult = self.socio.city_multiplier(
            temperature_c=float(row.get("temperature_2m", 30.0)),
            humidity_pct=float(row.get("relative_humidity_2m", 50.0)),
            income_index=1.0,
            tourism_index=1.0,
            event_boost=1.0,
        )
        lpd = self.socio.lpd(self.base_per_capita_lpd, mult)
        return (lpd / 1000.0) * city.population / 24.0

    def _plant_supply_cap(self, plant_id: str, load_fraction: float) -> tuple[float, float, str]:
        plant = next(p for p in self.uae.plants if p.id == plant_id)
        # Use plant-specific SEC when available
        if plant_id in self.plant_specs:
            sec = self.plant_specs[plant_id].sec_kwh_m3_nominal * (0.9 + 0.2 * (1.0 - load_fraction))
        else:
            sec = self.energy.desal_sec_kwh_per_m3(max(0.1, min(1.0, load_fraction))) if plant.type == "desal" else 0.3
        provider_id = self.providers.plant_provider.get(plant.id, next(iter(self.providers.providers)))
        return plant.capacity_m3_per_h, sec, provider_id

    def _apply_hydraulics(self, flows: Dict[str, float]) -> Dict[str, float]:
        adj = {}
        for pl in self.uae.pipelines:
            key = f"{pl.source}->{pl.target}"
            if not self.outages.is_pipeline_up(key):
                continue
            cap = self.hydraulics.max_flow_for_pipeline(pl.length_km, pl.capacity_m3_per_h, self.head_m)
            # If GIS pipe available, further constrain using Hazen–Williams with assumed diameter
            if self.geo_pipes:
                # Assume 1.2 m main as placeholder; later map by id
                cap_hw = self.hazen.max_flow_m3ph_for_head(diameter_m=1.2, length_km=pl.length_km, head_available_m=self.head_m, C=130.0)
                cap = min(cap, cap_hw)
            adj[key] = min(flows.get(key, 0.0), cap)
        return adj

    def _dispatch(self, t: int, controls: Dict[str, float] | None = None) -> Dict[str, Any]:
        controls = controls or {}
        self.outages.step()

        city_ids = [c.id for c in self.uae.cities]
        demand = {cid: self._city_demand_m3_per_h(cid, t) for cid in city_ids}
        demand_total = float(sum(demand.values()))

        supplies, energy_kwh, emissions_kg, cost_usd = {}, 0.0, 0.0, 0.0
        for plant in self.uae.plants:
            if not self.outages.is_plant_up(plant.id):
                continue
            util = float(controls.get(f"plant::{plant.id}", 0.75))
            util = max(0.0, min(1.0, util))
            cap, sec, provider_id = self._plant_supply_cap(plant.id, load_fraction=util)
            produced = cap * util
            supplies[plant.id] = produced
            energy_kwh += produced * sec
            provider = self.providers.providers.get(provider_id)
            if plant.id in self.plant_specs:
                emissions_kg += produced * self.plant_specs[plant.id].emissions_kgco2_per_m3()
            else:
                if plant.type == "desal":
                    emissions_kg += produced * provider.desal_emissions_kgco2_m3
                else:
                    emissions_kg += produced * provider.reuse_emissions_kgco2_m3
            cost_usd += produced * sec * provider.energy_cost_usd_per_kwh

        # Route supply to cities via pipelines (very simplified proportional allocation)
        flows_req = {}
        for pl in self.uae.pipelines:
            key = f"{pl.source}->{pl.target}"
            plant_out = supplies.get(pl.source, 0.0)
            city_dem = demand.get(pl.target, 0.0)
            pipe_util = float(controls.get(f"pipe::{key}", 0.8))
            pipe_util = max(0.0, min(1.0, pipe_util))
            flows_req[key] = min(plant_out, city_dem) * pipe_util
        flows = self._apply_hydraulics(flows_req)
        routed = sum(flows.values())

        # Local plant-to-city direct supplies (within same city)
        for plant in self.uae.plants:
            if plant.city_id in demand:
                local = min(supplies.get(plant.id, 0.0) * 0.25, demand[plant.city_id])
                routed += local

        storage_action = float(controls.get("storage::delta", 0.0))  # -1..1 discharge/charge intent
        target_discharge = max(0.0, storage_action) * min(self.storage_level, max(0.0, demand_total - routed))
        delivered_total = min(routed + target_discharge, demand_total)
        storage_used = max(0.0, delivered_total - routed)
        self.storage_level -= storage_used
        delivered_total *= (1.0 - self.leakage_rate)

        unmet_total = max(0.0, demand_total - delivered_total)

        # Refill storage with residual supply if any
        residual_supply = max(0.0, sum(supplies.values()) - routed)
        refill_intent = max(0.0, -storage_action)
        refill = min(residual_supply * (0.2 + 0.6 * refill_intent), self.storage_capacity - self.storage_level)
        self.storage_level += refill
        energy_kwh += refill * self.energy.desal_sec_kwh_per_m3(0.7)

        # Pumping energy for delivered volume
        energy_kwh += delivered_total * self.energy.pumping_kwh_per_m3(self.head_m, 0.8)

        return {
            "demand_total": demand_total,
            "supply_total": delivered_total,
            "unmet_total": unmet_total,
            "energy_kwh": energy_kwh,
            "emissions_kg": emissions_kg,
            "cost_usd": cost_usd,
            "storage_level": self.storage_level,
        }

    def step(self, t: int) -> Dict[str, Any]:
        return {"t": t, **self._dispatch(t)}

    def run(self, num_steps: int = 168) -> List[Dict[str, Any]]:
        history: List[Dict[str, Any]] = []
        for t in range(num_steps):
            history.append(self.step(t))
        return history

    def compute_kpis(self, history: List[Dict[str, Any]]) -> Dict[str, float]:
        demand = sum(h["demand_total"] for h in history)
        supply = sum(h["supply_total"] for h in history)
        energy = sum(h["energy_kwh"] for h in history)
        emissions = sum(h.get("emissions_kg", 0.0) for h in history)
        cost = sum(h.get("cost_usd", 0.0) for h in history)
        reliability = 0.0 if demand <= 0 else min(supply / demand, 1.0)
        return {
            "total_demand": demand,
            "met_demand": supply,
            "total_energy": energy,
            "total_emissions": emissions,
            "total_cost": cost,
            "reliability": reliability,
        }
