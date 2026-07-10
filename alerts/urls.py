from django.urls import path

from .views import AlertListView, AlertResolveView

urlpatterns = [
    path('alerts/', AlertListView.as_view(), name='alert-list'),
    path('alerts/<int:pk>/resolve/', AlertResolveView.as_view(), name='alert-resolve'),
]
