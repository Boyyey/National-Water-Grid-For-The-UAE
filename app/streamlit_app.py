import streamlit as st
import numpy as np
import pandas as pd
from pathlib import Path
import os
import sys

# Ensure project root is on PYTHONPATH when running via Streamlit
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from water_grid.sim.simulator import WaterGridSimulator
from water_grid.data.loader import load_uae_network
import pydeck as pdk

st.set_page_config(page_title="AI-Optimized National Water Grid", layout="wide")

st.markdown("<h1 style='color:#E5E7EB;'>AI-Optimized National Water Grid</h1>", unsafe_allow_html=True)
st.caption("UAE digital twin with weather-driven demand, hydraulics, outages, multi-objective KPIs")

st.sidebar.header("Scenario Controls")
num_steps = st.sidebar.slider("Simulation steps", min_value=24, max_value=24*28, value=24*7, step=24)
leakage_rate = st.sidebar.slider("Leakage rate (fraction)", 0.0, 0.12, 0.05, 0.005)
base_lpd = st.sidebar.slider("Base per-capita demand (L/day)", 250, 800, 500, 25)
head_m = st.sidebar.slider("Average head (m)", 20, 200, 80, 5)

st.sidebar.subheader("Objective Weights")
w_rel = st.sidebar.slider("Reliability weight", 0.0, 1.0, 0.4, 0.05)
w_energy = st.sidebar.slider("Energy weight", 0.0, 1.0, 0.25, 0.05)
w_cost = st.sidebar.slider("Cost weight", 0.0, 1.0, 0.2, 0.05)
w_emiss = st.sidebar.slider("Emissions weight", 0.0, 1.0, 0.15, 0.05)

st.sidebar.subheader("Map Style")
basemap_choice = st.sidebar.selectbox(
    "Basemap",
    options=["Dark", "Light", "None"],
    index=0,
    help="Choose a basemap; 'None' shows only the data layers.",
)
basemap_url = {
    "Dark": 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
    "Light": 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json',
    "None": None,
}[basemap_choice]

data_dir = st.session_state.get("data_dir", "data")
sim = WaterGridSimulator(
    data_dir=data_dir,
    leakage_rate=leakage_rate,
    base_per_capita_lpd=base_lpd,
    head_m=head_m,
)

with st.spinner("Running simulation..."):
    history = sim.run(num_steps=num_steps)

df = pd.DataFrame(history)
kpis = sim.compute_kpis(history)

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Demand (m³)", f"{kpis['total_demand']:.0f}")
c2.metric("Supply (m³)", f"{kpis['met_demand']:.0f}")
c3.metric("Reliability (%)", f"{100*kpis['reliability']:.1f}")
c4.metric("Energy (MWh)", f"{kpis['total_energy']/1000:.1f}")
c5.metric("Emissions (tCO₂)", f"{kpis['total_emissions']/1000:.2f}")
c6.metric("Cost (kUSD)", f"{kpis['total_cost']/1000:.1f}")

st.subheader("Time Series")
st.line_chart(df[["demand_total", "supply_total", "energy_kwh"]])

st.subheader("Outage-impacted dynamics")
if "emissions_kg" in df.columns:
    st.area_chart(df[["emissions_kg", "cost_usd"]])

st.subheader("Map: UAE Cities")
uae = load_uae_network(Path(data_dir))
map_df = pd.DataFrame({
    "lat": [c.lat for c in uae.cities],
    "lon": [c.lon for c in uae.cities],
    "name": [c.name for c in uae.cities],
    "population": [c.population for c in uae.cities],
})
if not map_df.empty:
    view_state = pdk.ViewState(
        latitude=float(map_df["lat"].mean()),
        longitude=float(map_df["lon"].mean()),
        zoom=6,
    )
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position='[lon, lat]',
        get_radius='population / 50',
        get_fill_color='[59,130,246,160]',
        pickable=True,
    )
    deck_kwargs = {
        "layers": [layer],
        "initial_view_state": view_state,
        "tooltip": {"text": "{name} (pop: {population})"},
    }
    if basemap_url is not None:
        deck_kwargs["map_style"] = basemap_url
    st.pydeck_chart(pdk.Deck(**deck_kwargs))

st.markdown("---")
st.write("Weights are for analysis; RL uses them to shape rewards in `water_grid/sim/env.py`.")
