from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple
import numpy as np

from water_grid.sim.simulator import WaterGridSimulator


@dataclass
class AgentActionSpace:
    low: float
    high: float
    shape: Tuple[int, ...]


class MultiAgentEnv:
    def __init__(self, episode_len: int = 96) -> None:
        self.sim = WaterGridSimulator()
        self.episode_len = episode_len
        self.t = 0
        self.plant_ids = [p.id for p in self.sim.uae.plants]
        self.pipe_keys = [f"{pl.source}->{pl.target}" for pl in self.sim.uae.pipelines]
        self.agents = {
            "plant": AgentActionSpace(0.0, 1.0, (len(self.plant_ids),)),
            "pipeline": AgentActionSpace(0.0, 1.0, (len(self.pipe_keys),)),
            "storage": AgentActionSpace(-1.0, 1.0, (1,)),
        }

    def reset(self):
        self.sim = WaterGridSimulator()
        self.t = 0
        return {aid: np.zeros(space.shape, dtype=np.float32) for aid, space in self.agents.items()}

    def step(self, actions: Dict[str, np.ndarray]):
        controls: Dict[str, float] = {}
        if "plant" in actions:
            a = actions["plant"].reshape(-1)
            for i, pid in enumerate(self.plant_ids):
                controls[f"plant::{pid}"] = float(np.clip(a[i], 0.0, 1.0))
        if "pipeline" in actions:
            a = actions["pipeline"].reshape(-1)
            for i, key in enumerate(self.pipe_keys):
                controls[f"pipe::{key}"] = float(np.clip(a[i], 0.0, 1.0))
        if "storage" in actions:
            controls["storage::delta"] = float(np.clip(actions["storage"][0], -1.0, 1.0))

        out = self.sim._dispatch(self.t, controls=controls)
        out["t"] = self.t
        self.t += 1

        obs = {aid: np.array([out["storage_level"], out["demand_total"], out["supply_total"]], dtype=np.float32) for aid in self.agents}
        rewards = {aid: float(out["supply_total"] - out["demand_total"]) - 0.001 * float(out.get("energy_kwh", 0.0)) for aid in self.agents}
        done = self.t >= self.episode_len
        return obs, rewards, {aid: done for aid in self.agents}, {}
