
import json
import pandas as pd

from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import render, redirect
from django.utils import timezone
from django.shortcuts import get_object_or_404
from .models import PetrolStation, Booking


def _number(value, default=0):
    result = pd.to_numeric(value, errors="coerce")
    return default if pd.isna(result) else float(result)


@login_required
def station_detail(request, station_id):
    file_path = settings.BASE_DIR / "data/processed/station_suitability.csv"

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    features = data.get("features", [])

    records = [
        feature.get("properties", {})
        for feature in features
    ]

    df = pd.DataFrame(records)

    if "station_id" not in df.columns:
        raise Http404("Station ID not found in station data")

    df["station_id"] = df["station_id"].astype(str)

    matches = df[df["station_id"] == str(station_id)]

    if matches.empty:
        raise Http404("Station not found")

    station = matches.iloc[0].to_dict()

    score_columns = [
        "road_score",
        "population_score",
        "charger_gap_score",
    ]

    for column in score_columns:
        value = _number(station.get(column, 0))
        station[column] = value
        station[f"{column}_percent"] = round(value * 100, 2)

    booking_error = None

    if request.method == "POST":
        try:
            start_time = datetime.fromisoformat(
                request.POST.get("start_time", "")
            )

            duration = int(request.POST.get("duration", "30"))

            if duration not in [30, 60, 90]:
                raise ValueError("Invalid duration")

            if timezone.is_naive(start_time):
                start_time = timezone.make_aware(start_time)

            end_time = start_time + timedelta(minutes=duration)

            if start_time <= timezone.now():
                raise ValueError("Please select a future arrival time.")

            with transaction.atomic():
                db_station, created = PetrolStation.objects.get_or_create(
                    station_id=str(station_id),
                    defaults={
                        "station_name": str(station.get("station_name", "Unknown")),
                        "latitude": _number(station.get("latitude")),
                        "longitude": _number(station.get("longitude")),
                        "road_distance_m": _number(station.get("road_distance_m")),
                        "population_5km": _number(station.get("population_5km")),
                        "charger_distance_m": _number(station.get("charger_distance_m")),
                        "road_score": _number(station.get("road_score")),
                        "population_score": _number(station.get("population_score")),
                        "charger_gap_score": _number(station.get("charger_gap_score")),
                        "suitability_score": _number(station.get("suitability_score")),
                        "suitability_class": str(station.get("suitability_class", "Unknown")),
                        "rank": int(_number(station.get("rank"), 0)),
                    }
                )

                conflict = Booking.objects.filter(
                    station=db_station,
                    status="CONFIRMED",
                    start_time__lt=end_time,
                    end_time__gt=start_time,
                ).exists()

                if conflict:
                    booking_error = (
                        "This time slot is already booked. Please choose another time."
                    )
                else:
                    booking = Booking.objects.create(
                      station=db_station,
                       user=request.user,
                       start_time=start_time,
                       end_time=end_time,
                       status="CONFIRMED",
                       )

                    return redirect(
                    "booking_ticket",
                     booking_code=booking.booking_code
                    )

                    messages.success(
                        request,
                        "Your charging slot has been booked successfully!"
                    )

                    return redirect(
                        "station_detail",
                        station_id=station_id
                    )

        except (ValueError, TypeError):
            booking_error = "Please enter a valid future date and time."

    return render(
        request,
        "station_detail.html",
               {
            "station": station,
            "booking_error": booking_error,
        }
    )

@login_required
def booking_ticket(request, booking_code):
         booking = get_object_or_404(
         Booking.objects.select_related("station", "user"),
         booking_code=booking_code,
         user=request.user
    )

         return render(
         request,
         "booking_ticket.html",
         {"booking": booking}
    )
    
