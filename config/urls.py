
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views

from accounts import views as account_views
from dashboard import views as dashboard_views
from stations.views import station_detail, booking_ticket


admin.site.site_header = 'EV Oman Administration'
admin.site.site_title = 'EV Oman Admin'
admin.site.index_title = 'System Management'


urlpatterns = [
    path('admin/', admin.site.urls),

    path('', dashboard_views.home_view, name='home'),

    path('register/', account_views.register_view, name='register'),

    path(
        'login/',
        auth_views.LoginView.as_view(template_name='login.html'),
        name='login'
    ),

    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),

    path('profile/', account_views.profile_view, name='profile'),

    path('dashboard/', dashboard_views.dashboard_view, name='dashboard'),

    path(
        'stations/<str:station_id>/',
        station_detail,
        name='station_detail'
    ),

    path(
        'booking/<str:booking_code>/',
        booking_ticket,
        name='booking_ticket'
    ),

    path(
        'api/stations/',
        dashboard_views.station_search_data,
        name='station_search_data'
    ),
]
