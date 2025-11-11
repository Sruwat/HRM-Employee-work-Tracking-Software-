from rest_framework.routers import DefaultRouter
from django.urls import path, include
from .views import (
    EmployeeViewSet, OfficeViewSet, DepartmentViewSet, ShiftViewSet,
    AttendanceViewSet, HourlyLogViewSet, LeaveViewSet, PenaltyViewSet,
    PayrollRecordViewSet, NotificationViewSet, AuditLogViewSet,
    RegistrationViewSet, CustomTokenObtainPairView, AdminDashboardView
)
from rest_framework_simplejwt.views import TokenRefreshView

router = DefaultRouter()
router.register('employees', EmployeeViewSet, basename='employee')
router.register('offices', OfficeViewSet, basename='office')
router.register('departments', DepartmentViewSet, basename='department')
router.register('shifts', ShiftViewSet, basename='shift')
router.register('attendances', AttendanceViewSet, basename='attendance')
router.register('hourlylogs', HourlyLogViewSet, basename='hourlylog')
router.register('leaves', LeaveViewSet, basename='leave')
router.register('penalties', PenaltyViewSet, basename='penalty')
router.register('payrolls', PayrollRecordViewSet, basename='payroll')
router.register('notifications', NotificationViewSet, basename='notification')
router.register('auditlogs', AuditLogViewSet, basename='auditlog')
router.register('auth/register', RegistrationViewSet, basename='register')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('admin-dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
]
