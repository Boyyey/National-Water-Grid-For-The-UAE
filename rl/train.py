from __future__ import annotations

import os
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv

from water_grid.sim.env import WaterGridEnv


def make_env():
    return WaterGridEnv()


def main():
    env = DummyVecEnv([make_env])
    model = PPO("MlpPolicy", env, verbose=1, n_steps=2048, batch_size=256)
    model.learn(total_timesteps=50_000)
    os.makedirs("artifacts", exist_ok=True)
    model.save("artifacts/ppo_water_grid")


if __name__ == "__main__":
    main()
