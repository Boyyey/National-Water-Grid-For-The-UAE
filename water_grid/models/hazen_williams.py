from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PipeSpec:
    diameter_m: float
    length_km: float
    C: float = 130.0  # Hazen–Williams roughness coefficient


class HazenWilliams:
    @staticmethod
    def headloss_m(diameter_m: float, length_km: float, flow_m3ph: float, C: float = 130.0) -> float:
        # Convert to SI units with Q in m3/s, L in m
        Q = flow_m3ph / 3600.0
        L = length_km * 1000.0
        D = diameter_m
        if D <= 0 or C <= 0:
            return 1e9
        # Headloss (m): h_f = 10.67 * L * Q^1.852 / (C^1.852 * D^4.87)
        return 10.67 * L * (Q ** 1.852) / ((C ** 1.852) * (D ** 4.87))

    @staticmethod
    def max_flow_m3ph_for_head(diameter_m: float, length_km: float, head_available_m: float, C: float = 130.0) -> float:
        # Binary search for Q where headloss <= head_available
        low, high = 0.0, 1_000_000.0
        for _ in range(40):
            mid = (low + high) / 2
            h = HazenWilliams.headloss_m(diameter_m, length_km, mid, C)
            if h > head_available_m:
                high = mid
            else:
                low = mid
        return low
