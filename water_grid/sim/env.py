from __future__ import annotations

import numpy as np
import gymnasium as gym
from gymnasium import spaces

from .simulator import WaterGridSimulator
from water_grid.data.loader import load_uae_network
from pathlib import Path


class WaterGridEnv(gym.Env):
    metadata = {"render_modes": ["human"]}

    def __init__(self, episode_len: int = 96, weights: tuple[float, float, float, float] = (0.25, 0.4, 0.2, 0.15)):
        super().__init__()
        self.sim = WaterGridSimulator()
        self.uae = load_uae_network(Path("data"))
        self.plant_ids = [p.id for p in self.uae.plants]
        self.num_plants = len(self.plant_ids)
        self.episode_len = episode_len
        self.weights = weights  # (energy, reliability, cost, emissions)
        self.t = 0

        self.action_space = spaces.Box(low=0.0, high=1.0, shape=(self.num_plants,), dtype=np.float32)

        # Observation: storage, total demand, deliveries, energy, emissions
        high = np.array([self.sim.storage_capacity, 20_000_000.0, 20_000_000.0, 1_000_000.0, 1_000_000.0], dtype=np.float32)
        self.observation_space = spaces.Box(low=np.zeros_like(high), high=high, dtype=np.float32)

    def reset(self, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self.sim = WaterGridSimulator()
        self.t = 0
        obs = np.array([self.sim.storage_level, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        return obs, {}

    def step(self, action):
        action = np.clip(action, 0.0, 1.0)
        out = self.sim.step(self.t)
        self.t += 1

        obs = np.array([
            out["storage_level"],
            out["demand_total"],
            out["supply_total"],
            out.get("energy_kwh", 0.0),
            out.get("emissions_kg", 0.0),
        ], dtype=np.float32)

        energy, reliability, cost, emissions = self.weights
        rel = 0.0 if out["demand_total"] <= 0 else min(out["supply_total"] / out["demand_total"], 1.0)
        reward = (
            + reliability * rel
            - energy * out.get("energy_kwh", 0.0) / max(1.0, out["supply_total"]) 
            - cost * out.get("cost_usd", 0.0) / max(1.0, out["supply_total"]) 
            - emissions * out.get("emissions_kg", 0.0) / max(1.0, out["supply_total"]) 
        )

        terminated = self.t >= self.episode_len
        truncated = False
        info = {}
        return obs, reward, terminated, truncated, info

    def render(self):
        pass
