from django.urls import path

from .views import ReadingCreateView, RecentReadingsView

urlpatterns = [
    path('readings/', ReadingCreateView.as_view(), name='reading-create'),
    path('sensors/<int:sensor_id>/readings/', RecentReadingsView.as_view(), name='sensor-recent-readings'),
]
