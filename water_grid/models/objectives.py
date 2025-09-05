from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass
class ObjectiveWeights:
    energy: float = 0.25
    reliability: float = 0.4
    cost: float = 0.2
    emissions: float = 0.15


@dataclass
class ObjectiveTracker:
    total_energy_kwh: float = 0.0
    total_supply_m3: float = 0.0
    total_demand_m3: float = 0.0
    total_cost_usd: float = 0.0
    total_emissions_kgco2: float = 0.0

    def reliability(self) -> float:
        return 0.0 if self.total_demand_m3 <= 0 else min(self.total_supply_m3 / self.total_demand_m3, 1.0)

    def score(self, w: ObjectiveWeights) -> float:
        rel = self.reliability()
        # Minimize energy/cost/emissions, maximize reliability
        return (
            + w.reliability * rel
            - w.energy * self.total_energy_kwh / max(1.0, self.total_supply_m3)
            - w.cost * self.total_cost_usd / max(1.0, self.total_supply_m3)
            - w.emissions * self.total_emissions_kgco2 / max(1.0, self.total_supply_m3)
        )
