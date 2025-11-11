from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta, time, datetime
from unittest.mock import patch

from feat.attendance.models import Attendance, Shift
from .models import HourlyLog, Penalty
from .tasks import check_daily_penalties
from django.conf import settings
from decimal import Decimal

User = get_user_model()


class HourlyPenaltyTests(APITestCase):
    def setUp(self):
        self.employee_user = User.objects.create_user(username='employee1', password='password123')
        self.employee_user2 = User.objects.create_user(username='employee2', password='password123')
        self.manager_user = User.objects.create_superuser(username='manager1', password='password123', email='manager@example.com')
        
        self.shift = Shift.objects.create(name='Day Shift', start_time=time(9, 0), end_time=time(17, 0), required_work_duration_minutes=480)

        self.clock_in_url = reverse('clock-in')
        self.hourlylog_create_url = reverse('hourlylog-create')
        self.penalty_list_url = reverse('penalty-list')

    def _authenticate_user(self, user):
        self.client.force_authenticate(user=user)

    @patch('django.utils.timezone.now')
    def test_submit_hourly_log_and_penalty_task(self, mock_now):
        self._authenticate_user(self.employee_user)
        now = timezone.make_aware(datetime.combine(timezone.localdate(), time(9, 0, 0)))
        mock_now.return_value = now
        # Clock in
        response = self.client.post(self.clock_in_url, {'shift_id': self.shift.id}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        attendance = Attendance.objects.first()

        # Submit an hourly log for 10 AM
        mock_now.return_value = now + timedelta(hours=1, minutes=30)
        log_data = {
            'attendance': attendance.id,
            'hour_number': 10,
            'last_hour_text': 'Did X',
            'next_hour_text': 'Will do Y'
        }
        response = self.client.post(self.hourlylog_create_url, log_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(HourlyLog.objects.count(), 1)

        # Create an attendance in the past (yesterday) to trigger penalty task
        target_date = timezone.localdate() - timedelta(days=1)
        clock_in_time = timezone.make_aware(datetime.combine(target_date, time(9, 0, 0)))
        clock_out_time = timezone.make_aware(datetime.combine(target_date, time(14, 0, 0)))
        attendance2 = Attendance.objects.create(
            employee=self.employee_user,
            date=target_date,
            clock_in=clock_in_time,
            clock_out=clock_out_time,
            shift=self.shift,
            status='CLOCK_OUT'
        )
        attendance2.calculate_total_work_seconds()
        attendance2.save()

        mock_now.return_value = timezone.make_aware(datetime.combine(timezone.localdate(), time(1,0,0)))
        check_daily_penalties(for_date_str=target_date.strftime('%Y-%m-%d'))
        self.assertTrue(Penalty.objects.filter(employee=self.employee_user).exists())
