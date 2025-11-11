from django.urls import path
from .views import HourlyLogCreateAPIView, PenaltyListView, PayPenaltyView

urlpatterns = [
    path('hourlylogs/', HourlyLogCreateAPIView.as_view(), name='hourlylog-create'),
    path('penalties/', PenaltyListView.as_view(), name='penalty-list'),
    path('penalties/<int:pk>/pay/', PayPenaltyView.as_view(), name='penalty-pay'),
]
