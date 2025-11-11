from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta, time

from .models import Attendance, Shift

User = get_user_model()


class AttendanceAPITests(APITestCase):
    def setUp(self):
        self.employee_user = User.objects.create_user(username='employee1', password='password123')
        # Create a staff user for manager/HR roles
        self.manager_user = User.objects.create_superuser(username='manager1', password='password123', email='manager@example.com')
        
        self.shift = Shift.objects.create(name='Day Shift', start_time=time(9, 0), end_time=time(17, 0))

        self.clock_in_url = reverse('clock-in')
        self.start_break_url = reverse('start-break')
        self.end_break_url = reverse('end-break')
        self.clock_out_url = reverse('clock-out')
        self.attendance_list_url = reverse('attendance-list') 

    def _authenticate_user(self, user):
        """Helper to authenticate a user."""
        self.client.force_authenticate(user=user)

    def test_employee_can_clock_in(self):
        self._authenticate_user(self.employee_user)
        response = self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Attendance.objects.count(), 1)
        attendance = Attendance.objects.first()
        self.assertEqual(attendance.employee, self.employee_user)
        self.assertIsNotNone(attendance.clock_in)
        self.assertEqual(attendance.status, 'CLOCK_IN')
        self.assertEqual(attendance.shift, self.shift)

    def test_employee_cannot_clock_in_twice_on_same_day(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        response = self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already clocked in", response.data['detail'])
        self.assertEqual(Attendance.objects.count(), 1) 

    def test_employee_can_start_and_end_break(self):
        self._authenticate_user(self.employee_user)
        # Clock in first
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        attendance = Attendance.objects.first()
        self.assertEqual(attendance.status, 'CLOCK_IN')

        # Manually adjust clock_in for a realistic scenario (e.g., 2 hours ago)
        attendance.clock_in = timezone.now() - timedelta(hours=2) 
        attendance.save()

        # Start break
        response = self.client.post(self.start_break_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        attendance.refresh_from_db()
        self.assertEqual(attendance.status, 'ON_BREAK')
        self.assertIsNotNone(attendance.last_break_start)

        # Simulate break duration by manually setting last_break_start in the past
        mock_break_start_time = timezone.now() - timedelta(minutes=30)
        attendance.last_break_start = mock_break_start_time
        attendance.save()
        
        # End break
        response = self.client.post(self.end_break_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        attendance.refresh_from_db()
        self.assertEqual(attendance.status, 'CLOCK_IN')
        self.assertIsNone(attendance.last_break_start)
        
        # Check if break_seconds is updated (should be around 30 minutes * 60 seconds)
        expected_break_seconds = timedelta(minutes=30).total_seconds()
        self.assertAlmostEqual(attendance.break_seconds, expected_break_seconds, delta=2) # Allow 2 seconds deviation

    def test_employee_cannot_start_break_if_not_clocked_in(self):
        self._authenticate_user(self.employee_user)
        response = self.client.post(self.start_break_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("You are not clocked in today", response.data['detail'])

    def test_employee_cannot_end_break_if_not_on_break(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        response = self.client.post(self.end_break_url, format='json') 
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("You are not currently on break", response.data['detail'])

    def test_employee_can_clock_out_and_total_work_seconds_computed(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        attendance = Attendance.objects.first()
        
        # Manually set clock_in much earlier for a meaningful duration (e.g., 8 hours ago)
        expected_work_hours = 8
        attendance.clock_in = timezone.now() - timedelta(hours=expected_work_hours)
        attendance.save()

        # Clock out
        response = self.client.post(self.clock_out_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        attendance.refresh_from_db()
        self.assertEqual(attendance.status, 'CLOCK_OUT')
        self.assertIsNotNone(attendance.clock_out)
        
        expected_total_seconds = timedelta(hours=expected_work_hours).total_seconds()
        self.assertAlmostEqual(attendance.total_work_seconds, expected_total_seconds, delta=5) # Allow 5 seconds deviation

    def test_employee_cannot_clock_out_while_on_break(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        self.client.post(self.start_break_url, format='json')
        response = self.client.post(self.clock_out_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Please end your break before clocking out", response.data['detail'])

    def test_manager_hr_can_list_all_attendance(self):
        # Create attendance for employee1
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        self.client.post(self.clock_out_url, format='json') 

        # Create attendance for employee2
        employee2 = User.objects.create_user(username='employee2', password='password123')
        self._authenticate_user(employee2)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')

        # Manager user logs in and lists all
        self._authenticate_user(self.manager_user)
        response = self.client.get(self.attendance_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # If pagination is used DRF returns {'count': N, 'results': [...]}
        if isinstance(response.data, dict):
            self.assertEqual(response.data.get('count', 0), 2)
        else:
            self.assertEqual(len(response.data), 2)

    def test_employee_can_only_list_their_own_attendance(self):
        # Create attendance for employee1 and employee2
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        self.client.post(self.clock_out_url, format='json') 

        employee2 = User.objects.create_user(username='employee2', password='password123')
        self._authenticate_user(employee2)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')

        # Employee1 tries to list attendance (should only see their own)
        self._authenticate_user(self.employee_user)
        response = self.client.get(self.attendance_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        if isinstance(response.data, dict):
            self.assertEqual(response.data.get('count', 0), 1)
            results = response.data.get('results', [])
        else:
            self.assertEqual(len(response.data), 1)
            results = response.data
        self.assertEqual(results[0]['employee'], self.employee_user.id)
    
    def test_manager_hr_can_retrieve_and_update_attendance(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        attendance = Attendance.objects.first()

        self._authenticate_user(self.manager_user)
        detail_url = reverse('attendance-detail', kwargs={'pk': attendance.pk})
        
        # Retrieve
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], attendance.id)

        # Update (e.g., manually adjust break_seconds)
        updated_break_seconds = 1800 # 30 minutes
        response = self.client.patch(detail_url, {'break_seconds': updated_break_seconds}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        attendance.refresh_from_db()
        self.assertEqual(attendance.break_seconds, updated_break_seconds)

    def test_employee_cannot_update_other_employees_attendance(self):
        employee2 = User.objects.create_user(username='employee2', password='password123')
        self._authenticate_user(employee2)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        other_attendance = Attendance.objects.first() # This is employee2's attendance

        self._authenticate_user(self.employee_user) # Now employee1 is logged in
        detail_url = reverse('attendance-detail', kwargs={'pk': other_attendance.pk})
        
        # Employee1 tries to update employee2's attendance
        response = self.client.patch(detail_url, {'break_seconds': 100}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_can_retrieve_their_own_attendance(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        attendance = Attendance.objects.first()
        detail_url = reverse('attendance-detail', kwargs={'pk': attendance.pk})

        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], attendance.id)
        self.assertEqual(response.data['employee'], self.employee_user.id)

    def test_employee_cannot_retrieve_other_employees_attendance(self):
        employee2 = User.objects.create_user(username='employee2', password='password123')
        self._authenticate_user(employee2)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        other_attendance = Attendance.objects.first() 

        self._authenticate_user(self.employee_user)
        detail_url = reverse('attendance-detail', kwargs={'pk': other_attendance.pk})

        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_hr_can_delete_attendance(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        attendance = Attendance.objects.first()

        self._authenticate_user(self.manager_user)
        detail_url = reverse('attendance-detail', kwargs={'pk': attendance.pk})
        
        response = self.client.delete(detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Attendance.objects.count(), 0)

    def test_employee_cannot_delete_attendance(self):
        self._authenticate_user(self.employee_user)
        self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        attendance = Attendance.objects.first()
        detail_url = reverse('attendance-detail', kwargs={'pk': attendance.pk})
        
        response = self.client.delete(detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Attendance.objects.count(), 1)
