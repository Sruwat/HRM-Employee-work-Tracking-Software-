from django.db import models
from django.conf import settings
from django.utils import timezone

# Import Attendance and Shift from the existing attendance app
from feat.attendance.models import Attendance, Shift


class HourlyLog(models.Model):
    """
    Records an employee's activity/status for a specific hour within their attendance.
    """
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name='hourly_logs')
    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='hourly_logs_submitted')
    # hour_number: 0-23 representing the hour of the day (e.g., 9 for 9:00-9:59)
    hour_number = models.PositiveSmallIntegerField(
        help_text="Hour of the day (0-23) this log pertains to."
    )
    last_hour_text = models.TextField(blank=True, help_text="What was accomplished in the previous hour.")
    next_hour_text = models.TextField(blank=True, help_text="What is planned for the next hour.")
    submitted_at = models.DateTimeField(default=timezone.now)
    missed_flag = models.BooleanField(default=False, help_text="Set to True by penalty engine if this log was missed.")

    class Meta:
        unique_together = ('attendance', 'hour_number')
        ordering = ['attendance__date', 'hour_number']
        verbose_name = "Hourly Log"
        verbose_name_plural = "Hourly Logs"

    def __str__(self):
        return f"Log for {self.employee.username} on {self.attendance.date} at hour {self.hour_number}"


class Penalty(models.Model):
    """
    Represents a penalty issued to an employee based on attendance or hourly logs.
    """
    PENALTY_TYPES = (
        ('WORK_HOURS_SHORTAGE', 'Work Hours Shortage'),
        ('MISSED_HOURLY_LOG', 'Missed Hourly Log'),
    )

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='penalties')
    attendance = models.ForeignKey(Attendance, on_delete=models.SET_NULL, null=True, blank=True, related_name='penalties')
    
    penalty_type = models.CharField(max_length=50, choices=PENALTY_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField(blank=True, null=True)
    issued_at = models.DateTimeField(default=timezone.now)
    
    is_paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    transaction_id = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        ordering = ['-issued_at']
        verbose_name = "Penalty"
        verbose_name_plural = "Penalties"

    def __str__(self):
        status = "Paid" if self.is_paid else "Unpaid"
        return f"{self.employee.username} - {self.penalty_type} - ₹{self.amount} ({status})"
