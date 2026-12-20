import geopandas as gpd
import pandas as pd
import numpy as np
import rasterio
from rasterio.mask import mask
from shapely.geometry import mapping
from pathlib import Path
import time

start = time.time()

print("=== EV OMAN GIS ANALYSIS ===", flush=True)

output = Path("data/processed")
output.mkdir(parents=True, exist_ok=True)

fuel = gpd.read_file(
    "data/raw/export.geojson"
).to_crs("EPSG:4326")

ev = gpd.read_file(
    "data/raw/ev_chargers.geojson"
).to_crs("EPSG:4326")

roads = gpd.read_file(
    "data/processed/oman_roads.gpkg",
    layer="roads"
)

eligible = [
    "motorway", "motorway_link",
    "trunk", "trunk_link",
    "primary", "primary_link",
    "secondary", "secondary_link",
    "tertiary", "tertiary_link"
]

roads = roads[roads["highway"].isin(eligible)].copy()

metric_crs = (
    "+proj=aeqd +lat_0=21 +lon_0=57 "
    "+datum=WGS84 +units=m +no_defs"
)

fuel = fuel.reset_index(drop=True)
fuel["station_id"] = np.arange(1, len(fuel) + 1)

fuel["longitude"] = fuel.geometry.x
fuel["latitude"] = fuel.geometry.y

fuel_m = fuel.to_crs(metric_crs)
roads_m = roads.to_crs(metric_crs)
ev_m = ev.to_crs(metric_crs)

print("Petrol stations:", len(fuel), flush=True)
print("Eligible roads:", len(roads), flush=True)
print("Recorded EV chargers:", len(ev), flush=True)

print("\n[1/5] Calculating road accessibility...", flush=True)

nearest_roads = gpd.sjoin_nearest(
    fuel_m[["station_id", "geometry"]],
    roads_m[["geometry"]],
    how="left",
    distance_col="road_distance_m"
)

fuel["road_distance_m"] = fuel["station_id"].map(
    nearest_roads.groupby("station_id")[
        "road_distance_m"
    ].min()
)

print("[2/5] Calculating charger coverage gaps...", flush=True)

nearest_ev = gpd.sjoin_nearest(
    fuel_m[["station_id", "geometry"]],
    ev_m[["geometry"]],
    how="left",
    distance_col="charger_distance_m"
)

fuel["charger_distance_m"] = fuel["station_id"].map(
    nearest_ev.groupby("station_id")[
        "charger_distance_m"
    ].min()
)

print("[3/5] Calculating population within 5 km...", flush=True)

buffers = fuel_m.geometry.buffer(5000)

population = []

with rasterio.open(
    "data/raw/omn_pop_2024_UC_100m_R2024A_v1.tif"
) as src:

    zones = buffers.to_crs(src.crs)

    for i, zone in enumerate(zones):

        try:
            values, _ = mask(
                src,
                [mapping(zone)],
                crop=True,
                filled=False,
                indexes=1
            )

            valid = values.compressed()
            valid = valid[
                np.isfinite(valid) & (valid >= 0)
            ]

            total = (
                float(valid.sum())
                if valid.size else np.nan
            )

        except ValueError:
            total = np.nan

        population.append(total)

        if (i + 1) % 50 == 0:
            print(
                f"Population processed: {i+1}/{len(fuel)}",
                flush=True
            )

fuel["population_5km"] = population

print("[4/5] Calculating suitability scores...", flush=True)

def normalize(series, reverse=False):
    minimum = series.min()
    maximum = series.max()

    if maximum == minimum:
        return series.where(series.isna(), 0.5)

    result = (series - minimum) / (maximum - minimum)

    return 1 - result if reverse else result

fuel["road_score"] = normalize(
    fuel["road_distance_m"],
    reverse=True
)

fuel["population_score"] = normalize(
    fuel["population_5km"]
)

fuel["charger_gap_score"] = normalize(
    fuel["charger_distance_m"]
)

fuel["suitability_score"] = 100 * (
    0.35 * fuel["road_score"] +
    0.40 * fuel["population_score"] +
    0.25 * fuel["charger_gap_score"]
)

fuel["suitability_class"] = pd.cut(
    fuel["suitability_score"],
    bins=[-0.001, 20, 40, 60, 80, 100.001],
    labels=[
        "Very Low",
        "Low",
        "Moderate",
        "High",
        "Very High"
    ]
).astype("string").fillna("Insufficient Data")

fuel["rank"] = fuel["suitability_score"].rank(
    ascending=False,
    method="first"
).astype("Int64")

fuel = fuel.sort_values(
    "suitability_score",
    ascending=False
)

fuel["station_name"] = (
    fuel["name"].fillna("Unnamed Petrol Station")
    if "name" in fuel.columns
    else "Unnamed Petrol Station"
)

columns = [
    "station_id",
    "station_name",
    "latitude",
    "longitude",
    "road_distance_m",
    "population_5km",
    "charger_distance_m",
    "road_score",
    "population_score",
    "charger_gap_score",
    "suitability_score",
    "suitability_class",
    "rank"
]

print("[5/5] Saving analysis results...", flush=True)

fuel[columns].to_csv(
    output / "station_suitability.csv",
    index=False
)

fuel[columns + ["geometry"]].to_file(
    output / "station_suitability.geojson",
    driver="GeoJSON"
)

print("\n=== FINAL ANALYSIS RESULTS ===")
print("Total petrol records:", len(fuel))
print("Scored stations:", fuel["suitability_score"].count())
print("Missing population:", fuel["population_5km"].isna().sum())

print("\nSuitability classifications:")
print(fuel["suitability_class"].value_counts())

print("\nTOP 10 CANDIDATE STATIONS:")
print(
    fuel[[
        "rank",
        "station_name",
        "suitability_score",
        "suitability_class"
    ]].head(10).to_string(index=False)
)

print("\nElapsed seconds:", round(time.time() - start, 2))
print("GIS SUITABILITY ANALYSIS COMPLETED!")
