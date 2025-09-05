from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple
import json
import math

try:
    import geopandas as gpd  # type: ignore
except Exception:
    gpd = None


def haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c


@dataclass
class GeoPipeline:
    id: str
    capacity_m3ph: float
    length_km: float
    coordinates: List[Tuple[float, float]]


def load_geojson_pipelines(path: Path) -> List[GeoPipeline]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    features = data.get("features", [])
    result: List[GeoPipeline] = []
    for feat in features:
        props = feat.get("properties", {})
        coords = feat.get("geometry", {}).get("coordinates", [])
        length_km = 0.0
        for i in range(len(coords) - 1):
            lon1, lat1 = coords[i]
            lon2, lat2 = coords[i + 1]
            length_km += haversine_km(lon1, lat1, lon2, lat2)
        result.append(GeoPipeline(
            id=props.get("id", ""),
            capacity_m3ph=float(props.get("capacity_m3ph", 0.0)),
            length_km=length_km,
            coordinates=[(float(x), float(y)) for x, y in coords],
        ))
    return result


def load_shapefile_pipelines(path: Path, id_col: str = "id", capacity_col: str = "capacity_m3ph") -> List[GeoPipeline]:
    if gpd is None:
        return []
    gdf = gpd.read_file(path)
    # Ensure WGS84 for coordinates
    try:
        if gdf.crs is not None and not gdf.crs.to_string().lower().startswith("epsg:4326"):
            gdf = gdf.to_crs(epsg=4326)
    except Exception:
        pass
    result: List[GeoPipeline] = []
    for _, row in gdf.iterrows():
        geom = row.geometry
        coords = []
        try:
            coords = [(float(x), float(y)) for x, y in geom.coords]
        except Exception:
            try:
                for seg in geom.geoms:
                    coords.extend([(float(x), float(y)) for x, y in seg.coords])
            except Exception:
                coords = []
        length_km = 0.0
        for i in range(len(coords) - 1):
            lon1, lat1 = coords[i]
            lon2, lat2 = coords[i + 1]
            length_km += haversine_km(lon1, lat1, lon2, lat2)
        result.append(GeoPipeline(
            id=str(row.get(id_col, "")),
            capacity_m3ph=float(row.get(capacity_col, 0.0)),
            length_km=length_km,
            coordinates=coords,
        ))
    return result
