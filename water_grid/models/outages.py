from __future__ import annotations

from dataclasses import dataclass
from typing import Dict
import random


@dataclass
class OutageParams:
    mtbf_h: float  # mean time between failures
    mttr_h: float  # mean time to repair


class Outages:
    def __init__(self, seed: int | None = 42) -> None:
        self.rng = random.Random(seed)
        self.plant_params: Dict[str, OutageParams] = {}
        self.pipeline_params: Dict[str, OutageParams] = {}
        self.plant_state: Dict[str, bool] = {}  # True if up
        self.pipeline_state: Dict[str, bool] = {}

    def set_plant(self, plant_id: str, mtbf_h: float = 2000.0, mttr_h: float = 10.0) -> None:
        self.plant_params[plant_id] = OutageParams(mtbf_h, mttr_h)
        self.plant_state[plant_id] = True

    def set_pipeline(self, key: str, mtbf_h: float = 3000.0, mttr_h: float = 8.0) -> None:
        self.pipeline_params[key] = OutageParams(mtbf_h, mttr_h)
        self.pipeline_state[key] = True

    def step_component(self, is_up: bool, params: OutageParams) -> bool:
        if is_up:
            p_fail = 1.0 / params.mtbf_h
            return self.rng.random() > p_fail
        else:
            p_repair = 1.0 / params.mttr_h
            return self.rng.random() < p_repair

    def step(self) -> None:
        for pid, params in self.plant_params.items():
            self.plant_state[pid] = self.step_component(self.plant_state[pid], params)
        for key, params in self.pipeline_params.items():
            self.pipeline_state[key] = self.step_component(self.pipeline_state[key], params)

    def is_plant_up(self, plant_id: str) -> bool:
        return self.plant_state.get(plant_id, True)

    def is_pipeline_up(self, key: str) -> bool:
        return self.pipeline_state.get(key, True)
