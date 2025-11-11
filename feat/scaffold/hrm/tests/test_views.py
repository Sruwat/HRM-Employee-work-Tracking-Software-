from rest_framework.test import APITestCase
from django.urls import reverse
from django.contrib.auth.models import User
from hrm.models import Employee, Department
from rest_framework import status

class AuthTests(APITestCase):
    def setUp(self):
        self.register_url = reverse('register-register')
        self.login_url = reverse('token_obtain_pair')
        self.user_data = {
            'email': 'testuser@example.com',
            'password': 'strongpassword123'
        }

    def test_register(self):
        response = self.client.post(self.register_url, self.user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_login(self):
        self.client.post(self.register_url, self.user_data, format='json')
        response = self.client.post(self.login_url, self.user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

class EmployeeAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='emp1', email='emp1@example.com', password='password123')
        self.employee = Employee.objects.create(user=self.user, role='employee')
        self.department = Department.objects.create(name='IT')
        self.list_url = reverse('employee-list')
        self.detail_url = reverse('employee-detail', kwargs={'pk': self.employee.pk})
        self.client.login(username='emp1', password='password123')

    def test_employee_list_requires_auth(self):
        self.client.logout()
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_employee_list_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

class AttendanceAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='emp2', email='emp2@example.com', password='password123')
        self.employee = Employee.objects.create(user=self.user, role='employee')
        self.list_url = reverse('attendance-list')
        self.client.force_authenticate(user=self.user)

    def test_create_attendance(self):
        data = {
            'employee_id': self.employee.id,
            'date': '2024-06-01',
            'check_in': '09:00:00',
            'check_out': '17:00:00',
            'total_hours': '8.00',
            'hourly_logs': [
                {'hour': i, 'status': 'present'} for i in range(8, 16)
            ]
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

class LeaveAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='emp3', email='emp3@example.com', password='password123')
        self.employee = Employee.objects.create(user=self.user, role='employee')
        self.list_url = reverse('leave-list')
        self.client.force_authenticate(user=self.user)

    def test_create_leave(self):
        data = {
            'employee_id': self.employee.id,
            'leave_type': 'sick',
            'start_date': '2024-06-01',
            'end_date': '2024-06-05',
            'status': 'pending'
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

class PayrollRecordAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='emp4', email='emp4@example.com', password='password123')
        self.employee = Employee.objects.create(user=self.user, role='employee')
        self.list_url = reverse('payroll-list')
        self.client.force_authenticate(user=self.user)

    def test_create_payroll_record(self):
        data = {
            'employee_id': self.employee.id,
            'month': 6,
            'year': 2024,
            'total_hours': '160.00',
            'salary_paid': '4000.00',
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
