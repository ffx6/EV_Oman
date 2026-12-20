import geopandas as gpd
import pyogrio
from pathlib import Path
import time

start = time.time()

print("Loading Oman boundary...", flush=True)

boundary = gpd.read_file(
    "data/raw/oman_boundary.geojson"
).to_crs("EPSG:4326")

bounds = tuple(boundary.total_bounds)

print("Extracting road network from OSM...", flush=True)
print("Please wait. This may take several minutes.", flush=True)

roads = pyogrio.read_dataframe(
    "data/raw/gcc-states-261118.osm.pbf",
    layer="lines",
    bbox=bounds,
    where="highway IS NOT NULL",
    columns=["osm_id", "name", "highway"]
)

print("Extracted road records:", len(roads), flush=True)

roads = roads.to_crs("EPSG:4326")

roads = roads[
    roads.geometry.notna() &
    ~roads.geometry.is_empty
].copy()

roads = gpd.clip(
    roads,
    boundary,
    keep_geom_type=True
)

roads = roads[
    roads.geometry.notna() &
    ~roads.geometry.is_empty
].copy()

if roads.empty:
    raise ValueError("No roads found inside Oman.")

output = Path("data/processed/oman_roads.gpkg")

roads.to_file(
    output,
    layer="roads",
    driver="GPKG"
)

print("\n=== ROAD EXTRACTION RESULTS ===")
print("Road records inside Oman:", len(roads))
print("CRS:", roads.crs)
print("\nRoad classifications:")
print(roads["highway"].value_counts().to_string())
print("\nSaved to:", output)
print("Elapsed seconds:", round(time.time() - start, 2))
print("Road extraction completed successfully!")
