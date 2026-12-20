EV Oman – Performance and Responsive UI Update

This update includes:
- Lazy loading of the large interactive map: it is not downloaded until the user clicks "Load interactive map".
- In-process caching of the station CSV, charger count, and API response records.
- Area-search UI with mobile-friendly result cards and desktop table.
- Responsive navigation, controls, spacing, and map sizing.
- Keeps the existing CSV/GeoJSON source data and GIS suitability calculations.

Install:
1. Keep a backup of your project.
2. Copy the folders in this ZIP into the matching folders in your EV_Oman project and choose Replace/Merge.
3. Activate the virtual environment and run:
   pip install pandas
   python manage.py check
   python manage.py runserver

Important:
- This improves dashboard startup/rendering and defers map loading; it cannot guarantee network speed or geocoding-provider response time.
- The map file is still the original map and is loaded only after clicking.
- Area search uses a geocoded centre plus radius, not official neighbourhood boundaries.
- Live charger availability is not supplied by the existing dataset.
