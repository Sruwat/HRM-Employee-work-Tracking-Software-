from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.db import IntegrityError
from django.shortcuts import get_object_or_404

from .models import Attendance, Shift
from .serializers import (
    AttendanceSerializer, ClockInSerializer, StartBreakSerializer, 
    EndBreakSerializer, ClockOutSerializer, ShiftSerializer
)
from .permissions import IsManagerHR, IsEmployeeSelfOrManagerHR


class ShiftViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Shifts to be viewed or edited.
    Only managers/HR can manage shifts.
    """
    queryset = Shift.objects.all()
    serializer_class = ShiftSerializer
    permission_classes = [IsAuthenticated, IsManagerHR]


class AttendanceViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Attendance records to be viewed or edited.
    - Managers/HR can list, retrieve, update, and delete any attendance record.
    - Employees can list and retrieve their own attendance records.
    - Creation of records is done via the `clock-in` endpoint, not here.
    """
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated, IsEmployeeSelfOrManagerHR] 
    http_method_names = ['get', 'patch', 'head', 'options', 'delete'] # Limit methods for this ViewSet

    def get_queryset(self):
        """
        Filter attendance records: managers see all, employees see only their own.
        """
        if self.request.user.is_staff:
            return Attendance.objects.all()
        return Attendance.objects.filter(employee=self.request.user)

    def create(self, request, *args, **kwargs):
        """
        Disallow creation via this ViewSet. Clock-in endpoint should be used.
        """
        return Response({"detail": "Use the /attendance/clock-in/ endpoint to create attendance records."}, 
                        status=status.HTTP_405_METHOD_NOT_ALLOWED)
    
    def perform_update(self, serializer):
        """
        Ensures total_work_seconds is recalculated if clock_in/out or break_seconds are changed by manager.
        """
        instance = serializer.save()
        if instance.status == 'CLOCK_OUT' and (instance.clock_in and instance.clock_out):
            instance.calculate_total_work_seconds()
            instance.save(update_fields=['total_work_seconds'])


class ClockInView(APIView):
    """
    Allows an employee to clock in for the day.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ClockInSerializer
    
    def post(self, request, *args, **kwargs):
        employee = request.user
        today = timezone.localdate()

        # Check if already clocked in or on break today
        if Attendance.objects.filter(employee=employee, date=today).exclude(status='CLOCK_OUT').exists():
            return Response({"detail": "You are already clocked in or on break today."}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        shift_id = serializer.validated_data.get('shift_id')
        shift = None
        if shift_id:
            shift = get_object_or_404(Shift, id=shift_id)

        try:
            attendance = Attendance.objects.create(
                employee=employee,
                date=today,
                clock_in=timezone.now(),
                shift=shift,
                status='CLOCK_IN'
            )
            return Response(AttendanceSerializer(attendance).data, status=status.HTTP_201_CREATED)
        except IntegrityError:
            # This catch is mostly a fallback; the filter above should prevent it.
            return Response({"detail": "An attendance record already exists for this employee today."}, status=status.HTTP_400_BAD_REQUEST)


class StartBreakView(APIView):
    """
    Allows an employee to start a break.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = StartBreakSerializer

    def post(self, request, *args, **kwargs):
        employee = request.user
        today = timezone.localdate()

        attendance = Attendance.objects.filter(employee=employee, date=today).first()

        if not attendance:
            return Response({"detail": "You are not clocked in today."}, status=status.HTTP_400_BAD_REQUEST)
        
        if attendance.status == 'ON_BREAK':
            return Response({"detail": "You are already on break."}, status=status.HTTP_400_BAD_REQUEST)
        
        if attendance.status == 'CLOCK_OUT':
            return Response({"detail": "You have already clocked out today."}, status=status.HTTP_400_BAD_REQUEST)

        attendance.last_break_start = timezone.now()
        attendance.status = 'ON_BREAK'
        attendance.save(update_fields=['last_break_start', 'status'])
        
        return Response(AttendanceSerializer(attendance).data, status=status.HTTP_200_OK)


class EndBreakView(APIView):
    """
    Allows an employee to end a break.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = EndBreakSerializer

    def post(self, request, *args, **kwargs):
        employee = request.user
        today = timezone.localdate()

        attendance = Attendance.objects.filter(employee=employee, date=today).first()

        if not attendance:
            return Response({"detail": "You are not clocked in today."}, status=status.HTTP_400_BAD_REQUEST)
        
        if attendance.status != 'ON_BREAK':
            return Response({"detail": "You are not currently on break."}, status=status.HTTP_400_BAD_REQUEST)
        
        if not attendance.last_break_start:
            # This case indicates an inconsistency, break started without recording time.
            return Response({"detail": "Break start time not recorded. Cannot end break."}, status=status.HTTP_400_BAD_REQUEST)

        break_duration = (timezone.now() - attendance.last_break_start).total_seconds()
        attendance.break_seconds += int(break_duration)
        attendance.last_break_start = None # Reset break start
        attendance.status = 'CLOCK_IN'
        attendance.save(update_fields=['break_seconds', 'last_break_start', 'status'])
        
        return Response(AttendanceSerializer(attendance).data, status=status.HTTP_200_OK)


class ClockOutView(APIView):
    """
    Allows an employee to clock out for the day, calculating total work hours.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ClockOutSerializer

    def post(self, request, *args, **kwargs):
        employee = request.user
        today = timezone.localdate()

        attendance = Attendance.objects.filter(employee=employee, date=today).first()

        if not attendance:
            return Response({"detail": "You are not clocked in today."}, status=status.HTTP_400_BAD_REQUEST)
        
        if attendance.status == 'ON_BREAK':
            return Response({"detail": "Please end your break before clocking out."}, status=status.HTTP_400_BAD_REQUEST)
        
        if attendance.status == 'CLOCK_OUT':
            return Response({"detail": "You have already clocked out today."}, status=status.HTTP_400_BAD_REQUEST)

        attendance.clock_out = timezone.now()
        attendance.status = 'CLOCK_OUT'
        # The save method will trigger total_work_seconds calculation
        attendance.save() 
        
        return Response(AttendanceSerializer(attendance).data, status=status.HTTP_200_OK)
