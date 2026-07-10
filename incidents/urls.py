from django.urls import path

from .views import IncidentAcknowledgeView, IncidentListCreateView, IncidentResolveView

urlpatterns = [
    path('incidents/', IncidentListCreateView.as_view(), name='incident-list-create'),
    path('incidents/<int:pk>/acknowledge/', IncidentAcknowledgeView.as_view(), name='incident-acknowledge'),
    path('incidents/<int:pk>/resolve/', IncidentResolveView.as_view(), name='incident-resolve'),
]
