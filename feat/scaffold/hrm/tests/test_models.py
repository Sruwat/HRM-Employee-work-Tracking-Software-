from django.test import TestCase
from django.contrib.auth.models import User
from hrm.models import (
    Employee, Office, Department, Shift, Attendance, HourlyLog,
    Leave, Penalty, PayrollRecord, Notification, AuditLog
)
from datetime import date, time

class EmployeeModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user1', email='user1@example.com', password='testpass123')
        self.department = Department.objects.create(name='IT')
        self.office = Office.objects.create(name='Main Office')
        self.shift = Shift.objects.create(name='Day Shift', start_time=time(9,0), end_time=time(17,0))

    def test_employee_creation(self):
        employee = Employee.objects.create(
            user=self.user,
            role='employee',
            department=self.department,
            office=self.office,
            shift=self.shift,
        )
        self.assertEqual(employee.user.email, 'user1@example.com')
        self.assertEqual(employee.role, 'employee')
        self.assertEqual(str(employee), f"{employee.user.email} (Employee)")

class AttendanceModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user2', email='user2@example.com', password='testpass123')
        self.employee = Employee.objects.create(user=self.user, role='employee')
        self.attendance = Attendance.objects.create(employee=self.employee, date=date.today(), check_in=time(9,0), check_out=time(17,0), total_hours=8)

    def test_attendance_str(self):
        self.assertIn(self.employee.user.email, str(self.attendance))
        self.assertIn(str(self.attendance.date), str(self.attendance))

class LeaveModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='user3', email='user3@example.com', password='testpass123')
        self.employee = Employee.objects.create(user=self.user, role='employee')

    def test_leave_creation(self):
        leave = Leave.objects.create(employee=self.employee, leave_type='sick', start_date=date.today(), end_date=date.today(), status='pending')
        self.assertEqual(leave.status, 'pending')
        self.assertEqual(str(leave), f"{self.employee.user.email} Leave sick from {leave.start_date} to {leave.end_date} (pending)")
