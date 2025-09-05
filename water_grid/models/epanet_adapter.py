from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict

try:
    import wntr  # type: ignore
except Exception:
    wntr = None


@dataclass
class EPANETResult:
    node_pressures: Dict[str, float]
    link_flows_m3ph: Dict[str, float]


class EPANETAdapter:
    def __init__(self, inp_path: Path) -> None:
        self.inp_path = inp_path
        self._wn = None
        if wntr is not None and inp_path.exists():
            self._wn = wntr.network.WaterNetworkModel(str(inp_path))

    def simulate_snapshot(self) -> EPANETResult:
        if self._wn is None:
            return EPANETResult(node_pressures={}, link_flows_m3ph={})
        sim = wntr.sim.EpanetSimulator(self._wn)
        results = sim.run_sim()
        pressures = results.node["pressure"].iloc[-1].to_dict()
        flows_m3s = results.link["flowrate"].iloc[-1].to_dict()
        flows_m3ph = {k: float(v) * 3600.0 for k, v in flows_m3s.items()}
        return EPANETResult(node_pressures=pressures, link_flows_m3ph=flows_m3ph)
