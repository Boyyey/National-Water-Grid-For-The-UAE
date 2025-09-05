import streamlit as st
import os
from pathlib import Path
import time
import zipfile
import io
import yaml
import json
import pydeck as pdk
import sys

# Ensure project root on PYTHONPATH
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from water_grid.models.epanet_adapter import EPANETAdapter
from water_grid.data.gis_loader import load_geojson_pipelines, load_shapefile_pipelines
from jsonschema import validate as js_validate, ValidationError

st.set_page_config(page_title="Data Import", layout="wide")

st.title("Data Import")
st.caption("Upload real datasets (YAML/GeoJSON/Shapefile/EPANET INP/CSV) and set active data directory")

BASE_UPLOADS = Path("uploads")
BASE_UPLOADS.mkdir(parents=True, exist_ok=True)

# Create a new dataset directory
with st.expander("Create new dataset folder"):
    label = st.text_input("Dataset label", value=f"dataset_{int(time.time())}")
    if st.button("Create folder"):
        target = BASE_UPLOADS / label
        target.mkdir(parents=True, exist_ok=True)
        st.success(f"Created {target}")
        st.session_state["data_dir"] = str(target)

# Helper to persist upload
def save_file(uploaded_file, target_path: Path):
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "wb") as f:
        f.write(uploaded_file.read())

# Select active dataset directory
existing = [str(p) for p in BASE_UPLOADS.glob("*/")]
active = st.selectbox("Active data directory", options=["data"] + existing, index=0)
if st.button("Set Active"):
    st.session_state["data_dir"] = active
    st.success(f"Active dataset set to {active}")

st.markdown("---")
left, right = st.columns(2)

with left:
    st.subheader("Network and Specs")
    up_uae = st.file_uploader(
        "uae_network.yaml",
        type=["yaml", "yml"],
        help="Schema: cities[id,name,lat,lon,population], plants[id,type,city_id,capacity_m3_per_h], pipelines[source,target,capacity_m3_per_h,length_km]",
    )
    up_energy = st.file_uploader(
        "energy_curves.yaml",
        type=["yaml", "yml"], key="energy",
        help="Schema: desalination: [{x,y}], pumping: {base_kwh_per_m3, per_100m_head_kwh_per_m3}",
    )
    up_providers = st.file_uploader(
        "providers.yaml",
        type=["yaml", "yml"], key="providers",
        help="Schema: providers: [{id,name,desal_emissions_kgco2_m3,reuse_emissions_kgco2_m3,energy_cost_usd_per_kwh}], assignments:{cities,plants}",
    )
    up_plants = st.file_uploader(
        "plant_specs.yaml",
        type=["yaml", "yml"], key="plants",
        help="Schema: plants: {PLANT_ID:{type, sec_kwh_m3_nominal, fuel_mix:{}, emissions_kgco2_per_kwh:{}}}",
    )
    up_geojson = st.file_uploader(
        "GIS network (GeoJSON)",
        type=["geojson", "json"], key="geojson",
        help="LineString features with properties: {id, capacity_m3ph}",
    )
    up_shp_zip = st.file_uploader(
        "GIS shapefile (ZIP)",
        type=["zip"], key="shpzip",
        help="Upload a ZIP containing .shp/.shx/.dbf/.prj; will be extracted to [active]/shapefile",
    )

with right:
    st.subheader("Hydraulics and Observations")
    up_inp = st.file_uploader(
        "EPANET INP file",
        type=["inp"], key="inp",
        help="EPANET .inp file compatible with WNTR; enables hydraulic snapshot runs",
    )
    up_obs = st.file_uploader(
        "Observed demand CSV (demand_m3ph)",
        type=["csv"], key="csv",
        help="CSV must include a column named demand_m3ph (per-hour demand)",
    )

if st.button("Save uploads to active directory"):
    target_root = Path(st.session_state.get("data_dir", "data"))
    try:
        if up_uae: save_file(up_uae, target_root / "uae_network.yaml")
        if up_energy: save_file(up_energy, target_root / "energy_curves.yaml")
        if up_providers: save_file(up_providers, target_root / "providers.yaml")
        if up_plants: save_file(up_plants, target_root / "plant_specs.yaml")
        if up_geojson: save_file(up_geojson, target_root / "gis_network.geojson")
        if up_inp: save_file(up_inp, target_root / "network.inp")
        if up_obs: save_file(up_obs, target_root / "observed_demand.csv")
        if up_shp_zip:
            z = zipfile.ZipFile(io.BytesIO(up_shp_zip.read()))
            shp_dir = target_root / "shapefile"
            shp_dir.mkdir(parents=True, exist_ok=True)
            z.extractall(shp_dir)
        st.success("Uploads saved")
    except Exception as e:
        st.error(f"Failed to save: {e}")

st.markdown("---")
# Validate basic YAMLs if present
if st.button("Validate dataset"):
    target_root = Path(st.session_state.get("data_dir", "data"))
    errors = []
    for fname in ["uae_network.yaml", "energy_curves.yaml", "providers.yaml", "plant_specs.yaml"]:
        fpath = target_root / fname
        if fpath.exists():
            try:
                yaml.safe_load(open(fpath, "r", encoding="utf-8"))
            except Exception as e:
                errors.append(f"{fname}: {e}")
    for gname in ["gis_network.geojson"]:
        gpath = target_root / gname
        if gpath.exists():
            try:
                json.load(open(gpath, "r", encoding="utf-8"))
            except Exception as e:
                errors.append(f"{gname}: {e}")
    if errors:
        st.error("Validation errors:\n" + "\n".join(errors))
    else:
        st.success("Dataset appears valid. You can now run the simulator with this data.")

# Detailed per-file schema validation and previews
st.markdown("---")
st.subheader("File Validation & Previews")

def preview_yaml_table(obj, top_keys: list[str]):
    import pandas as pd
    try:
        rows = obj
        if isinstance(obj, dict):
            # Try flatten first level dict to rows
            rows = [
                {"key": k, "value": v if not isinstance(v, (dict, list)) else str(v)} for k, v in obj.items()
            ]
        df = pd.DataFrame(rows)
        if top_keys:
            cols = [c for c in top_keys if c in df.columns]
            if cols:
                df = df[cols + [c for c in df.columns if c not in cols]]
        st.dataframe(df.head(20))
    except Exception as e:
        st.info(f"Preview unavailable: {e}")

def load_yaml_safe(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def require_keys(d: dict, keys: list[str], ctx: str, errors: list[str]):
    for k in keys:
        if k not in d:
            errors.append(f"{ctx}: missing key '{k}'")

def validate_uae_network(path: Path) -> list[str]:
    errs: list[str] = []
    try:
        y = load_yaml_safe(path)
        # Strict schema validation
        try:
            schema = json.load(open("schemas/uae_network.schema.json", "r", encoding="utf-8"))
            js_validate(instance=y, schema=schema)
        except ValidationError as ve:
            errs.append(f"jsonschema: {ve.message}")
        require_keys(y, ["cities", "plants", "pipelines"], "uae_network", errs)
        for i, c in enumerate(y.get("cities", [])):
            for k in ["id", "name", "lat", "lon", "population"]:
                if k not in c:
                    errs.append(f"cities[{i}]: missing '{k}'")
        for i, p in enumerate(y.get("plants", [])):
            for k in ["id", "type", "city_id", "capacity_m3_per_h"]:
                if k not in p:
                    errs.append(f"plants[{i}]: missing '{k}'")
        for i, e in enumerate(y.get("pipelines", [])):
            for k in ["source", "target", "capacity_m3_per_h"]:
                if k not in e:
                    errs.append(f"pipelines[{i}]: missing '{k}'")
    except Exception as ex:
        errs.append(f"uae_network.yaml: {ex}")
    return errs

def validate_energy_curves(path: Path) -> list[str]:
    errs: list[str] = []
    try:
        y = load_yaml_safe(path)
        try:
            schema = json.load(open("schemas/energy_curves.schema.json", "r", encoding="utf-8"))
            js_validate(instance=y, schema=schema)
        except ValidationError as ve:
            errs.append(f"jsonschema: {ve.message}")
        if "desalination" not in y or not isinstance(y["desalination"], list):
            errs.append("energy_curves: 'desalination' list missing")
        else:
            for i, pt in enumerate(y["desalination"]):
                for k in ["x", "y"]:
                    if k not in pt:
                        errs.append(f"desalination[{i}] missing '{k}'")
        if "pumping" not in y or not isinstance(y["pumping"], dict):
            errs.append("energy_curves: 'pumping' dict missing")
        else:
            for k in ["base_kwh_per_m3", "per_100m_head_kwh_per_m3"]:
                if k not in y["pumping"]:
                    errs.append(f"pumping missing '{k}'")
    except Exception as ex:
        errs.append(f"energy_curves.yaml: {ex}")
    return errs

def validate_providers(path: Path) -> list[str]:
    errs: list[str] = []
    try:
        y = load_yaml_safe(path)
        try:
            schema = json.load(open("schemas/providers.schema.json", "r", encoding="utf-8"))
            js_validate(instance=y, schema=schema)
        except ValidationError as ve:
            errs.append(f"jsonschema: {ve.message}")
        if "providers" not in y or not isinstance(y["providers"], list):
            errs.append("providers: 'providers' list missing")
        else:
            for i, p in enumerate(y["providers"]):
                for k in ["id", "name", "desal_emissions_kgco2_m3", "reuse_emissions_kgco2_m3", "energy_cost_usd_per_kwh"]:
                    if k not in p:
                        errs.append(f"providers[{i}] missing '{k}'")
    except Exception as ex:
        errs.append(f"providers.yaml: {ex}")
    return errs

def validate_plant_specs(path: Path) -> list[str]:
    errs: list[str] = []
    try:
        y = load_yaml_safe(path)
        try:
            schema = json.load(open("schemas/plant_specs.schema.json", "r", encoding="utf-8"))
            js_validate(instance=y, schema=schema)
        except ValidationError as ve:
            errs.append(f"jsonschema: {ve.message}")
        if "plants" not in y or not isinstance(y["plants"], dict):
            errs.append("plant_specs: 'plants' mapping missing")
        else:
            for pid, spec in y["plants"].items():
                for k in ["type", "sec_kwh_m3_nominal"]:
                    if k not in spec:
                        errs.append(f"plant_specs[{pid}] missing '{k}'")
    except Exception as ex:
        errs.append(f"plant_specs.yaml: {ex}")
    return errs

def preview_yaml_list_section(path: Path, section: str, top_keys: list[str]):
    try:
        y = load_yaml_safe(path)
        if section in y:
            st.caption(section)
            preview_yaml_table(y[section], top_keys)
    except Exception as e:
        st.info(f"Preview error: {e}")

files = [
    ("uae_network.yaml", validate_uae_network, [
        ("cities", ["id", "name", "lat", "lon", "population"]),
        ("plants", ["id", "type", "city_id", "capacity_m3_per_h"]),
        ("pipelines", ["source", "target", "capacity_m3_per_h", "length_km"]),
    ]),
    ("energy_curves.yaml", validate_energy_curves, []),
    ("providers.yaml", validate_providers, [("providers", ["id", "name"]) ]),
    ("plant_specs.yaml", validate_plant_specs, []),
]

target_root = Path(st.session_state.get("data_dir", "data"))
for fname, validator, sections in files:
    fpath = target_root / fname
    with st.expander(f"{fname}"):
        if fpath.exists():
            errs = validator(fpath)
            if errs:
                st.error("\n".join(errs))
            else:
                st.success("Schema OK")
            for section, cols in sections:
                preview_yaml_list_section(fpath, section, cols)
        else:
            st.info("File not found in active dataset.")

# CSV preview with auto-fix suggestions
csv_path = target_root / "observed_demand.csv"
with st.expander("observed_demand.csv"):
    if csv_path.exists():
        import pandas as pd
        try:
            df = pd.read_csv(csv_path)
            st.dataframe(df.head(50))
            if "demand_m3ph" not in df.columns:
                st.error("Missing column 'demand_m3ph'")
                # Suggest common renames
                candidates = ["demand_m3ph", "demand_m3ph", "demand_m3h", "demand_m3", "demand"]
                found = None
                for c in candidates:
                    if c in df.columns:
                        found = c
                        break
                if found:
                    if st.button(f"Auto-rename '{found}' -> 'demand_m3ph'"):
                        df = df.rename(columns={found: "demand_m3ph"})
                        df.to_csv(csv_path, index=False)
                        st.success("Renamed and saved.")
            elif not pd.api.types.is_numeric_dtype(df["demand_m3ph"]):
                st.error("'demand_m3ph' must be numeric")
            else:
                # Units conversion hint
                if df["demand_m3ph"].max() < 10:  # likely in m3/s
                    if st.button("Convert 'demand_m3ph' from m3/s to m3/h (x3600)"):
                        df["demand_m3ph"] = df["demand_m3ph"] * 3600.0
                        df.to_csv(csv_path, index=False)
                        st.success("Converted and saved.")
                st.success("CSV looks good")
        except Exception as e:
            st.error(f"CSV read error: {e}")
    else:
        st.info("File not found in active dataset.")

# Live GIS preview if available
st.markdown("---")
st.subheader("GIS Preview")
target_root = Path(st.session_state.get("data_dir", "data"))
geojson_path = target_root / "gis_network.geojson"
shp_dir = target_root / "shapefile"
pipelines = []
if geojson_path.exists():
    try:
        pipelines = load_geojson_pipelines(geojson_path)
    except Exception as e:
        st.error(f"Failed to load GeoJSON: {e}")
elif shp_dir.exists():
    try:
        # Try to find a .shp file in folder
        shp_files = list(shp_dir.glob("*.shp"))
        if shp_files:
            pipelines = load_shapefile_pipelines(shp_files[0])
    except Exception as e:
        st.error(f"Failed to load shapefile: {e}")

if pipelines:
    # Construct a simple deck.gl LineLayer
    # We don't have actual coordinates here from loader; this preview is only for geojson lines
    try:
        with open(geojson_path, "r", encoding="utf-8") as f:
            gj = json.load(f)
        layer = pdk.Layer(
            "GeoJsonLayer",
            gj,
            stroked=True,
            filled=False,
            get_line_color=[59, 130, 246],
            get_line_width=2,
        )
        view_state = pdk.ViewState(latitude=24.5, longitude=54.5, zoom=6)
        st.pydeck_chart(pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            map_style='https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json'
        ))
    except Exception:
        st.info("GeoJSON preview unavailable; ensure coordinates are present.")
else:
    st.write("No GIS data found in active dataset.")

# EPANET snapshot runner
st.markdown("---")
st.subheader("EPANET Snapshot")
inp_path = target_root / "network.inp"
if inp_path.exists():
    if st.button("Run EPANET snapshot"):
        try:
            adapter = EPANETAdapter(inp_path)
            result = adapter.simulate_snapshot()
            st.success("EPANET run complete")
            if result.node_pressures:
                st.write(f"Nodes: {len(result.node_pressures)} | Links: {len(result.link_flows_m3ph)}")
                # Show top 10 high/low pressures
                pres = sorted(result.node_pressures.items(), key=lambda kv: kv[1])
                st.write({"min_pressure": pres[0], "max_pressure": pres[-1]})
        except Exception as e:
            st.error(f"EPANET run failed: {e}")
else:
    st.info("Upload an EPANET .inp file to enable snapshot runs.")
