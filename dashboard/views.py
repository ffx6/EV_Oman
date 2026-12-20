
import json

import pandas as pd

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render


def _station_dataframe():
    file_path = settings.BASE_DIR / "data/processed/station_suitability.csv"

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    features = data.get("features", [])

    records = []
    for feature in features:
        properties = feature.get("properties", {}).copy()

        geometry = feature.get("geometry")
        if geometry:
            properties["geometry"] = geometry

        records.append(properties)

    df = pd.DataFrame(records)

    for column in ["road_score", "population_score", "charger_gap_score"]:
        if column not in df.columns:
            df[column] = 0

        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        ).fillna(0)

    df["suitability_score"] = (
        df["road_score"] * 0.35
        + df["population_score"] * 0.40
        + df["charger_gap_score"] * 0.25
    )

    if "suitability_class" not in df.columns:
        df["suitability_class"] = "Unknown"

    return df


def _charger_count():
    charger_path = settings.BASE_DIR / "data/raw/ev_chargers.geojson"

    try:
        with open(charger_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return len(data.get("features", []))

    except (FileNotFoundError, json.JSONDecodeError):
        return 0


def home_view(request):
    return render(request, "home.html")


@login_required
def dashboard_view(request):
    df = _station_dataframe()

    top = df.sort_values(
        "suitability_score", ascending=False
    ).head(10)

    context = {
        "total_stations": len(df),
        "total_chargers": _charger_count(),
        "high_count": int(
            df["suitability_class"].isin(["High", "Very High"]).sum()
        ),
        "max_score": round(
            float(df["suitability_score"].max()), 2
        ) if not df.empty else 0,
        "top_stations": top.to_dict("records"),
        "classes": df["suitability_class"].value_counts().to_dict(),
    }

    return render(request, "dashboard.html", context)


@login_required
def station_search_data(request):
    df = _station_dataframe()

    records = df.to_dict("records")

    for record in records:
        for key, value in record.items():
            if pd.isna(value):
                record[key] = None
            elif hasattr(value, "item"):
                record[key] = value.item()

    return JsonResponse({"stations": records})
