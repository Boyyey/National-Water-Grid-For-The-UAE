from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SupplyModel:
    desal_capacity_per_node: float = 80.0
    reuse_capacity_per_node: float = 30.0

    def capacity(self, num_nodes: int) -> list[float]:
        return [self.desal_capacity_per_node + self.reuse_capacity_per_node for _ in range(num_nodes)]
