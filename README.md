# 🌊🇦🇪 AI‑Optimized National Water Grid

A modern, end‑to‑end digital twin for the UAE’s water system with a beautiful Streamlit dashboard, real‑world data ingestion, hydraulics, and RL optimization.

## 🚀 Quickstart

```bash
python -m venv .venv
./.venv/Scripts/Activate.ps1
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

## ✨ Highlights
- 🌐 Data import hub: upload real YAML/GeoJSON/Shapefiles/EPANET INP/CSV right in the app
- 🛰️ Weather‑driven and socio‑economic demand modeling
- 🔌 Hazen–Williams and EPANET (via WNTR) hydraulic options
- 🏭 Plant‑specific SEC and fuel‑mix emissions
- 🤖 Single‑ and Multi‑Agent RL for dispatch and storage
- 🧪 Validation dashboard + calibration script
- 🎨 Modern dark theme and responsive UI

## 📂 Project Layout
```
app/
  streamlit_app.py           # Main dashboard
  pages/
    1_Data_Import.py        # Upload/validate/preview datasets
    2_Validation.py         # Compare observed vs simulated
  .streamlit/config.toml    # Theme
water_grid/
  data/
    loader.py, providers.py, gis_loader.py, plant_specs.py
  models/
    energy.py, hydraulics.py, hazen_williams.py, outages.py, socio_demand.py, epanet_adapter.py
  sim/
    simulator.py, env.py
rl/
  train.py, marl.py
schemas/
  *.schema.json
scripts/
  calibrate.py
```

## 🗂️ Data Import (in‑app)
- Go to “Data Import” → create/select a dataset folder under `uploads/`.
- Upload files:
  - `uae_network.yaml`, `energy_curves.yaml`, `providers.yaml`, `plant_specs.yaml`
  - `gis_network.geojson` or a ZIP shapefile
  - `network.inp` (EPANET)
  - `observed_demand.csv` (column: `demand_m3ph`)
- Click “Save uploads”, then “Validate dataset” for strict checks via JSON Schema.
- See mini previews for YAML sections and CSV; auto‑fix suggestions for common issues.
- Click “Set Active” to run the model with uploaded data.

## 🧠 RL
- Single‑agent env: `water_grid/sim/env.py` (multi‑objective reward)
- Multi‑agent API: `rl/marl.py` (plant, pipeline, storage)
- Train PPO:
```bash
python -m rl.train
```

## ⚙️ Calibration & Validation
- Calibration: fit leakage and base LPD to your data
```bash
python scripts/calibrate.py uploads/your_dataset/observed_demand.csv --steps 168
```
- Validation dashboard: upload CSV, compare series, view RMSE.

## 📦 Deploy
- Streamlit Community Cloud → entrypoint `app/streamlit_app.py`
- Docker example:
```Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501"]
```

## 🙌 Notes
- Included datasets are illustrative. Replace with authoritative sources.
- EPANET integration requires INP compatibility; otherwise Hazen–Williams fallback is used.
- Contributions welcome: issues, PRs, and ideas for new KPIs and agents.

---

## 🧭 Roadmap
- Data
  - Import authoritative GIS (full UAE transmission + distribution, projected CRS)
  - Plant catalogs with SEC by technology and vintage, fuel mix time‑series
  - Demand inputs by sector (residential, commercial, agri, tourism), event calendars
- Modeling
  - EPANET end‑to‑end hydraulics with pressure zone controls
  - Water quality tracking (chlorine, salinity) for constraint‑aware routing
  - Aquifer storage & recharge, surface reservoirs, evaporation
- Optimization
  - Multi‑objective RL with Pareto frontier visualization
  - Stochastic planning under outages, maintenance, and variable tariffs
  - Demand response and dynamic pricing hooks
- UI/UX
  - Scenario presets (drought, peak summer, event surge, outage day)
  - Theme toggle (light/dark), map style switcher, download reports

## 🧩 Design Principles
- Clear separation of concerns: data → models → sim → RL → app
- Strict schemas and validation for reliable ingestion
- Fallbacks everywhere (e.g., Hazen–Williams when EPANET unavailable)
- Cache remote weather, keep runs reproducible
- Human‑friendly defaults; expert‑friendly overrides

## 🔒 Security & Privacy
- No external credentials required by default
- Local caching only; you control uploads under `uploads/`
- Add API keys for private data sources as environment variables when needed

## 🛠️ Development
```bash
git clone <this-repo>
cd National-Water-Grid
python -m venv .venv && . ./.venv/Scripts/Activate.ps1
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Run linters/tests (optional):
```bash
python -m pip install ruff pytest
ruff check .
pytest -q
```

## 📈 KPIs & Metrics
- Reliability = supply / demand
- Energy (kWh), Cost (USD), Emissions (kgCO₂)
- Outage impacts (unserved demand, extra energy)
- Storage utilization and reserve margins

## 📊 Dashboards
- Main: KPIs, time series, UAE map
- Data Import: upload, validate, preview, EPANET snapshot
- Validation: observed vs simulated, RMSE

## 🤝 Contributing
1. Fork and create a feature branch
2. Make small, focused edits with clear commit messages
3. Include schema updates if you touch data formats
4. Open a PR describing the change and validation steps

## 🧾 License
MIT license

## 🙏 Acknowledgements
- Open‑Meteo for weather
- WNTR for EPANET integration
- Streamlit & PyDeck for interactive UI and maps

## 💡 Tips
- Use the Data Import page to create a dataset folder, upload, validate, and set active
- If maps look blank at work networks, switch basemap to "None"
- Use calibration to fit your observed demand first; then train RL

## 📣 Support
Open issues for bugs/requests. For collaboration inquiries, add a note in a new issue.
