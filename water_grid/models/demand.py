from __future__ import annotations

from dataclasses import dataclass


@dataclass
class DemandModel:
    scale: float = 1.0

    def forecast(self, t: int, num_nodes: int) -> list[float]:
        base = 100.0 * self.scale
        return [base for _ in range(num_nodes)]
