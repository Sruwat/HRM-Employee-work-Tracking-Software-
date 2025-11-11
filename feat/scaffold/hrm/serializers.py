from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from .models import (
    Employee, Office, Department, Shift, Attendance, HourlyLog,
    Leave, Penalty, PayrollRecord, Notification, AuditLog
)

class UserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'email', 'password']

    def create(self, validated_data):
        user = User(
            username=validated_data['email'],
            email=validated_data['email'],
        )
        user.password = make_password(validated_data['password'])
        user.save()
        return user

class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already registered.")
        return value

    def create(self, validated_data):
        user = User(
            username=validated_data['email'],
            email=validated_data['email'],
        )
        user.password = make_password(validated_data['password'])
        user.save()
        return user

class OfficeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Office
        fields = ['id', 'name', 'address']

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ['id', 'name', 'description']

class ShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shift
        fields = ['id', 'name', 'start_time', 'end_time', 'working_hours']

class EmployeeSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    department = DepartmentSerializer(read_only=True)
    office = OfficeSerializer(read_only=True)
    shift = ShiftSerializer(read_only=True)
    department_id = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(), write_only=True, source='department', allow_null=True, required=False
    )
    office_id = serializers.PrimaryKeyRelatedField(
        queryset=Office.objects.all(), write_only=True, source='office', allow_null=True, required=False
    )
    shift_id = serializers.PrimaryKeyRelatedField(
        queryset=Shift.objects.all(), write_only=True, source='shift', allow_null=True, required=False
    )
    role = serializers.ChoiceField(choices=Employee.ROLE_CHOICES)

    class Meta:
        model = Employee
        fields = [
            'id', 'user', 'role', 'department', 'office', 'shift', 'date_joined', 'is_active',
            'department_id', 'office_id', 'shift_id',
        ]

    def create(self, validated_data):
        user_data = validated_data.pop('user')
        user_serializer = UserSerializer(data=user_data)
        user_serializer.is_valid(raise_exception=True)
        user = user_serializer.save()
        employee = Employee.objects.create(user=user, **validated_data)
        return employee

    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', None)
        if user_data:
            user_serializer = UserSerializer(instance=instance.user, data=user_data, partial=True)
            user_serializer.is_valid(raise_exception=True)
            user_serializer.save()
        return super().update(instance, validated_data)

class HourlyLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = HourlyLog
        fields = ['id', 'hour', 'status']

    def validate_hour(self, value):
        if not (0 <= value <= 23):
            raise serializers.ValidationError("Hour must be between 0 and 23.")
        return value

    def validate_status(self, value):
        if value not in dict(HourlyLog.STATUS_CHOICES):
            raise serializers.ValidationError("Invalid status.")
        return value

class AttendanceSerializer(serializers.ModelSerializer):
    hourly_logs = HourlyLogSerializer(many=True, required=False)
    employee_id = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects.all(), source='employee', write_only=True
    )
    employee = EmployeeSerializer(read_only=True)

    class Meta:
        model = Attendance
        fields = ['id', 'employee', 'employee_id', 'date', 'check_in', 'check_out', 'total_hours', 'hourly_logs']

    def create(self, validated_data):
        hourly_logs_data = validated_data.pop('hourly_logs', [])
        attendance = Attendance.objects.create(**validated_data)
        for log_data in hourly_logs_data:
            HourlyLog.objects.create(attendance=attendance, **log_data)
        return attendance

    def update(self, instance, validated_data):
        hourly_logs_data = validated_data.pop('hourly_logs', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if hourly_logs_data is not None:
            instance.hourly_logs.all().delete()
            for log_data in hourly_logs_data:
                HourlyLog.objects.create(attendance=instance, **log_data)
        return instance

class LeaveSerializer(serializers.ModelSerializer):
    employee_id = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects.all(), source='employee', write_only=True
    )
    employee = EmployeeSerializer(read_only=True)

    class Meta:
        model = Leave
        fields = ['id', 'employee', 'employee_id', 'leave_type', 'start_date', 'end_date', 'status', 'applied_on']

    def validate(self, data):
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError("start_date must be before or equal to end_date.")
        return data

class PenaltySerializer(serializers.ModelSerializer):
    employee_id = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects.all(), source='employee', write_only=True
    )
    employee = EmployeeSerializer(read_only=True)

    class Meta:
        model = Penalty
        fields = ['id', 'employee', 'employee_id', 'date', 'penalty_type', 'amount', 'reason']

class PayrollRecordSerializer(serializers.ModelSerializer):
    employee_id = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects.all(), source='employee', write_only=True
    )
    employee = EmployeeSerializer(read_only=True)

    class Meta:
        model = PayrollRecord
        fields = ['id', 'employee', 'employee_id', 'month', 'year', 'total_hours', 'salary_paid']

class NotificationSerializer(serializers.ModelSerializer):
    employee_id = serializers.PrimaryKeyRelatedField(
        queryset=Employee.objects.all(), source='employee', write_only=True
    )
    employee = EmployeeSerializer(read_only=True)

    class Meta:
        model = Notification
        fields = ['id', 'employee', 'employee_id', 'message', 'is_read', 'timestamp']

class AuditLogSerializer(serializers.ModelSerializer):
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source='user', allow_null=True, required=False
    )
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = AuditLog
        fields = ['id', 'user', 'user_id', 'action_type', 'model_name', 'object_id', 'timestamp', 'changes']
