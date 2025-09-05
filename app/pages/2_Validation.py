import streamlit as st
import pandas as pd
import numpy as np
import os
import sys

# Ensure project root on PYTHONPATH
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from water_grid.sim.simulator import WaterGridSimulator

st.set_page_config(page_title="Validation Dashboard", layout="wide")

st.title("Validation Dashboard")
st.caption("Compare simulated outputs with observed datasets")

uploaded = st.file_uploader("Upload observed demand CSV (column: demand_m3ph)")
steps = st.slider("Steps to compare", 24, 24*28, 24*7, 24)

if uploaded is not None:
    obs = pd.read_csv(uploaded)
    obs_series = obs["demand_m3ph"].values[:steps]

    data_dir = st.session_state.get("data_dir", "data")
    sim = WaterGridSimulator(data_dir=data_dir)
    hist = sim.run(num_steps=steps)
    sim_series = np.array([h["demand_total"] for h in hist])

    df = pd.DataFrame({
        "Observed": obs_series,
        "Simulated": sim_series,
    })
    st.line_chart(df)

    rmse = float(np.sqrt(np.mean((obs_series - sim_series) ** 2)))
    st.metric("RMSE", f"{rmse:,.0f}")

    st.info("Use scripts/calibrate.py to fit parameters against your dataset.")
else:
    st.warning("Upload a CSV to start validation.")
