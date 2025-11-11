from rest_framework import serializers
from .models import Attendance, Shift
from django.utils import timezone


class ShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shift
        fields = '__all__'


class AttendanceSerializer(serializers.ModelSerializer):
    employee_username = serializers.CharField(source='employee.username', read_only=True)
    shift_name = serializers.CharField(source='shift.name', read_only=True)

    class Meta:
        model = Attendance
        fields = '__all__'
        read_only_fields = ('employee', 'date', 'clock_in', 'clock_out', 
                            'break_seconds', 'total_work_seconds', 'status', 'last_break_start')
        # These fields are primarily set by the API views, not directly editable by a generic serializer.


class ClockInSerializer(serializers.Serializer):
    """
    Serializer for the clock-in endpoint.
    """
    shift_id = serializers.IntegerField(required=False, help_text="Optional: ID of the shift to associate.")


class StartBreakSerializer(serializers.Serializer):
    """
    Serializer for the start-break endpoint (no specific input needed).
    """
    pass


class EndBreakSerializer(serializers.Serializer):
    """
    Serializer for the end-break endpoint (no specific input needed).
    """
    pass


class ClockOutSerializer(serializers.Serializer):
    """
    Serializer for the clock-out endpoint (no specific input needed).
    """
    pass
