from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AttendanceViewSet, ClockInView, StartBreakView, 
    EndBreakView, ClockOutView, ShiftViewSet
)

router = DefaultRouter()
router.register(r'shifts', ShiftViewSet, basename='shift')
router.register(r'attendance', AttendanceViewSet, basename='attendance')

urlpatterns = [
    path('', include(router.urls)), # /api/v1/shifts/ and /api/v1/attendance/
    path('attendance/clock-in/', ClockInView.as_view(), name='clock-in'),
    path('attendance/start-break/', StartBreakView.as_view(), name='start-break'),
    path('attendance/end-break/', EndBreakView.as_view(), name='end-break'),
    path('attendance/clock-out/', ClockOutView.as_view(), name='clock-out'),
]
