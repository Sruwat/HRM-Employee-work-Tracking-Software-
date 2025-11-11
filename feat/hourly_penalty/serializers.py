from rest_framework import serializers
from .models import HourlyLog, Penalty
from feat.attendance.models import Attendance
from django.utils import timezone


class HourlyLogSerializer(serializers.ModelSerializer):
    employee_username = serializers.CharField(source='employee.username', read_only=True)
    attendance_date = serializers.DateField(source='attendance.date', read_only=True)

    class Meta:
        model = HourlyLog
        fields = ['id', 'attendance', 'employee', 'employee_username', 'attendance_date', 
                  'hour_number', 'last_hour_text', 'next_hour_text', 'submitted_at', 'missed_flag']
        read_only_fields = ['employee', 'submitted_at', 'missed_flag']

    def validate(self, data):
        request = self.context.get('request')
        employee = request.user
        attendance = data.get('attendance')
        hour_number = data.get('hour_number')

        if not attendance:
            raise serializers.ValidationError({"attendance": "Attendance ID is required."})

        if attendance.employee != employee:
            raise serializers.ValidationError({"attendance": "You can only submit hourly logs for your own attendance records."})

        if attendance.status == 'CLOCK_OUT':
            raise serializers.ValidationError({"attendance": "Cannot submit hourly logs for a clocked-out attendance."})
        
        if attendance.status not in ['CLOCK_IN', 'ON_BREAK']:
             raise serializers.ValidationError({"detail": "You must be clocked in or on break to submit an hourly log."})

        if not (0 <= hour_number <= 23):
            raise serializers.ValidationError({"hour_number": "Hour number must be between 0 and 23."})

        now = timezone.now()
        current_hour = now.hour
        if hour_number > current_hour + 1:
            raise serializers.ValidationError({"hour_number": "Cannot submit logs for hours far in the future."})

        if attendance.date != now.date():
             raise serializers.ValidationError({"attendance": "Hourly logs can only be submitted for today's attendance."})

        from .models import HourlyLog as HL
        if HL.objects.filter(attendance=attendance, hour_number=hour_number).exists():
            raise serializers.ValidationError({"hour_number": f"An hourly log for hour {hour_number} already exists for this attendance."})

        return data


class PenaltySerializer(serializers.ModelSerializer):
    employee_username = serializers.CharField(source='employee.username', read_only=True)
    attendance_date = serializers.DateField(source='attendance.date', read_only=True)

    class Meta:
        model = Penalty
        fields = ['id', 'employee', 'employee_username', 'attendance', 'attendance_date', 
                  'penalty_type', 'amount', 'reason', 'issued_at', 'is_paid', 'paid_at', 'transaction_id']
        read_only_fields = ['employee', 'attendance', 'penalty_type', 'amount', 'reason', 'issued_at', 'paid_at', 'is_paid']


class PayPenaltySerializer(serializers.Serializer):
    transaction_id = serializers.CharField(max_length=255, required=True, help_text="Unique transaction ID for the payment.")
