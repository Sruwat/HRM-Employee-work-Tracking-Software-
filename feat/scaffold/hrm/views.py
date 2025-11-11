from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth.models import User
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import datetime
from .models import (
    Employee, Office, Department, Shift, Attendance, HourlyLog,
    Leave, Penalty, PayrollRecord, Notification, AuditLog
)
from .serializers import (
    EmployeeSerializer, OfficeSerializer, DepartmentSerializer, ShiftSerializer, AttendanceSerializer,
    HourlyLogSerializer, LeaveSerializer, PenaltySerializer, PayrollRecordSerializer,
    NotificationSerializer, AuditLogSerializer, RegistrationSerializer
)
from .permissions import RoleBasedPermission, IsAdmin, IsHR, IsManager, IsEmployee

class RegistrationViewSet(viewsets.GenericViewSet):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=['post'])
    def register(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({"detail": "User registered successfully."}, status=status.HTTP_201_CREATED)

class CustomTokenObtainPairView(TokenObtainPairView):
    # Use email as username field for authentication
    # Override serializer_class to support email login
    from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

    class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
        @classmethod
        def get_token(cls, user):
            token = super().get_token(user)
            token['email'] = user.email
            if hasattr(user, 'employee_profile'):
                token['role'] = user.employee_profile.role
            return token

        def validate(self, attrs):
            # Override to authenticate with email instead of username
            from django.contrib.auth import authenticate
            credentials = {
                'username': attrs.get('email'),
                'password': attrs.get('password')
            }
            user = authenticate(**credentials)
            if user is None:
                raise serializers.ValidationError('Invalid email or password.')
            data = super().validate(attrs)
            return data

    serializer_class = MyTokenObtainPairSerializer

# ViewSets for all models follow

class OfficeViewSet(viewsets.ModelViewSet):
    queryset = Office.objects.all()
    serializer_class = OfficeSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    allowed_roles = {
        'list': ['admin', 'hr', 'manager', 'employee'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr'],
        'update': ['admin', 'hr'],
        'partial_update': ['admin', 'hr'],
        'destroy': ['admin'],
        'default': []
    }

class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    allowed_roles = {
        'list': ['admin', 'hr', 'manager', 'employee'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr'],
        'update': ['admin', 'hr'],
        'partial_update': ['admin', 'hr'],
        'destroy': ['admin'],
        'default': []
    }

class ShiftViewSet(viewsets.ModelViewSet):
    queryset = Shift.objects.all()
    serializer_class = ShiftSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    allowed_roles = {
        'list': ['admin', 'hr', 'manager', 'employee'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr'],
        'update': ['admin', 'hr'],
        'partial_update': ['admin', 'hr'],
        'destroy': ['admin'],
        'default': []
    }

class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related('user', 'department', 'office', 'shift').all()
    serializer_class = EmployeeSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email', 'role', 'department__name', 'office__name']
    ordering_fields = ['date_joined', 'user__email', 'role']
    allowed_roles = {
        'list': ['admin', 'hr', 'manager'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr'],
        'update': ['admin', 'hr'],
        'partial_update': ['admin', 'hr'],
        'destroy': ['admin'],
        'default': []
    }

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if hasattr(user, 'employee_profile'):
            role = user.employee_profile.role
            if role == 'employee':
                return qs.filter(user=user)
            elif role == 'manager':
                # Manager sees employees in their department
                if user.employee_profile.department:
                    return qs.filter(department=user.employee_profile.department)
        return qs

class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = Attendance.objects.select_related('employee__user').prefetch_related('hourly_logs').all()
    serializer_class = AttendanceSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['date']
    allowed_roles = {
        'list': ['admin', 'hr', 'manager', 'employee'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr', 'manager', 'employee'],
        'update': ['admin', 'hr', 'manager', 'employee'],
        'partial_update': ['admin', 'hr', 'manager', 'employee'],
        'destroy': ['admin', 'hr'],
        'default': []
    }

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if hasattr(user, 'employee_profile'):
            role = user.employee_profile.role
            if role == 'employee':
                return qs.filter(employee__user=user)
            elif role == 'manager':
                dept = user.employee_profile.department
                if dept:
                    return qs.filter(employee__department=dept)
        return qs

    def perform_create(self, serializer):
        # Validate total_hours and penalties handled elsewhere, just save
        serializer.save()

class HourlyLogViewSet(viewsets.ModelViewSet):
    queryset = HourlyLog.objects.select_related('attendance').all()
    serializer_class = HourlyLogSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    allowed_roles = {
        'list': ['admin', 'hr', 'manager', 'employee'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr', 'manager', 'employee'],
        'update': ['admin', 'hr', 'manager', 'employee'],
        'partial_update': ['admin', 'hr', 'manager', 'employee'],
        'destroy': ['admin', 'hr'],
        'default': []
    }

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if hasattr(user, 'employee_profile'):
            role = user.employee_profile.role
            if role == 'employee':
                return qs.filter(attendance__employee__user=user)
            elif role == 'manager':
                dept = user.employee_profile.department
                if dept:
                    return qs.filter(attendance__employee__department=dept)
        return qs

class LeaveViewSet(viewsets.ModelViewSet):
    queryset = Leave.objects.select_related('employee__user').all()
    serializer_class = LeaveSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    filter_backends = [filters.OrderingFilter]
    ordering = ['-applied_on']
    allowed_roles = {
        'list': ['admin', 'hr', 'manager', 'employee'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr', 'manager', 'employee'],
        'update': ['admin', 'hr', 'manager'],
        'partial_update': ['admin', 'hr', 'manager'],
        'destroy': ['admin', 'hr'],
        'default': []
    }

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if hasattr(user, 'employee_profile'):
            role = user.employee_profile.role
            if role == 'employee':
                return qs.filter(employee__user=user)
            elif role == 'manager':
                dept = user.employee_profile.department
                if dept:
                    return qs.filter(employee__department=dept)
        return qs

    @action(detail=True, methods=['post'], permission_classes=[IsHR|IsManager|IsAdmin])
    def approve(self, request, pk=None):
        leave = self.get_object()
        if leave.status != 'pending':
            return Response({'detail': 'Leave already processed.'}, status=status.HTTP_400_BAD_REQUEST)
        leave.status = 'approved'
        leave.save()
        return Response({'detail': 'Leave approved.'})

    @action(detail=True, methods=['post'], permission_classes=[IsHR|IsManager|IsAdmin])
    def reject(self, request, pk=None):
        leave = self.get_object()
        if leave.status != 'pending':
            return Response({'detail': 'Leave already processed.'}, status=status.HTTP_400_BAD_REQUEST)
        leave.status = 'rejected'
        leave.save()
        return Response({'detail': 'Leave rejected.'})

class PenaltyViewSet(viewsets.ModelViewSet):
    queryset = Penalty.objects.select_related('employee__user').all()
    serializer_class = PenaltySerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    allowed_roles = {
        'list': ['admin', 'hr', 'manager'],
        'retrieve': ['admin', 'hr', 'manager'],
        'create': ['admin', 'hr'],
        'update': ['admin', 'hr'],
        'partial_update': ['admin', 'hr'],
        'destroy': ['admin', 'hr'],
        'default': []
    }

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if hasattr(user, 'employee_profile'):
            role = user.employee_profile.role
            if role == 'manager':
                dept = user.employee_profile.department
                if dept:
                    return qs.filter(employee__department=dept)
            elif role == 'employee':
                return qs.filter(employee__user=user)
        return qs

class PayrollRecordViewSet(viewsets.ModelViewSet):
    queryset = PayrollRecord.objects.select_related('employee__user').all()
    serializer_class = PayrollRecordSerializer
    permission_classes = [permissions.IsAuthenticated, RoleBasedPermission]
    filter_backends = [filters.OrderingFilter]
    ordering = ['-year', '-month']
    allowed_roles = {
        'list': ['admin', 'hr', 'manager'],
        'retrieve': ['admin', 'hr', 'manager', 'employee'],
        'create': ['admin', 'hr'],
        'update': ['admin', 'hr'],
        'partial_update': ['admin', 'hr'],
        'destroy': ['admin', 'hr'],
        'default': []
    }

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if hasattr(user, 'employee_profile'):
            role = user.employee_profile.role
            if role == 'employee':
                return qs.filter(employee__user=user)
            elif role == 'manager':
                dept = user.employee_profile.department
                if dept:
                    return qs.filter(employee__department=dept)
        return qs

class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.select_related('employee__user').all()
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [filters.OrderingFilter]
    ordering = ['-timestamp']

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'employee_profile'):
            return self.queryset.filter(employee__user=user)
        return Notification.objects.none()

    def perform_create(self, serializer):
        if hasattr(self.request.user, 'employee_profile'):
            serializer.save(employee=self.request.user.employee_profile)
        else:
            serializer.save()

class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related('user').all()
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]

# Admin Dashboard Views

from rest_framework.views import APIView

class AdminDashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdmin]

    def get(self, request):
        employees_count = Employee.objects.count()
        attendance_today = Attendance.objects.filter(date=timezone.now().date()).count()
        payrolls_this_month = PayrollRecord.objects.filter(
            month=timezone.now().month,
            year=timezone.now().year
        ).aggregate(total_salary=Sum('salary_paid'))['total_salary'] or 0
        data = {
            'employees_count': employees_count,
            'attendance_today': attendance_today,
            'payrolls_this_month_total_salary': payrolls_this_month,
        }
        return Response(data)
