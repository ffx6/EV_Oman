import uuid
from django.db import models

class PetrolStation(models.Model):
    station_id = models.CharField(max_length=100, unique=True)
    station_name = models.CharField(max_length=255)
    latitude = models.FloatField()
    longitude = models.FloatField()
    road_distance_m = models.FloatField()
    population_5km = models.FloatField()
    charger_distance_m = models.FloatField()
    road_score = models.FloatField()
    population_score = models.FloatField()
    charger_gap_score = models.FloatField()
    suitability_score = models.FloatField()
    suitability_class = models.CharField(max_length=30)
    rank = models.PositiveIntegerField()

    class Meta:
        ordering = ['rank']

    def __str__(self):
        return self.station_name


from django.conf import settings

def generate_booking_code():
    return f"EV-{uuid.uuid4().hex[:12].upper()}"

class Booking(models.Model):
    STATUS_CHOICES = [
        ("CONFIRMED", "Confirmed"),
        ("CANCELLED", "Cancelled"),
    ]

    station = models.ForeignKey(
        PetrolStation,
        on_delete=models.CASCADE,
        related_name="bookings"
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ev_bookings"
    )

    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="CONFIRMED"
    )

    booking_code = models.CharField(
    max_length=15,
    unique=True,
    null=True,
    blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.booking_code:
         self.booking_code = generate_booking_code()
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["station", "start_time", "end_time"]),
        ]

    def __str__(self):
        return f"{self.station.station_name} - {self.user}"
