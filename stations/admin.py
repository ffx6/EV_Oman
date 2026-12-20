from django.contrib import admin
from .models import PetrolStation

@admin.register(PetrolStation)
class PetrolStationAdmin(admin.ModelAdmin):
    list_display = (
        'rank', 'station_name',
        'suitability_score', 'suitability_class'
    )
    list_filter = ('suitability_class',)
    search_fields = ('station_name', 'station_id')
    ordering = ('rank',)
