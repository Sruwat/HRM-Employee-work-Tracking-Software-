from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import date


class Shift(models.Model):
    """
    Represents a work shift, e.g., 'Morning', 'Day', 'Night'.
    """
    name = models.CharField(max_length=100, unique=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    description = models.TextField(blank=True, null=True)
    # New field: Define the required work duration for this shift in minutes
    # This will be used by the penalty engine.
    required_work_duration_minutes = models.PositiveIntegerField(
        default=480, # Default to 8 hours * 60 minutes
        help_text="Required effective work duration in minutes for this shift (excluding standard breaks)."
    )

    def __str__(self):
        return self.name

    def get_required_work_seconds(self):
        return self.required_work_duration_minutes * 60


class Attendance(models.Model):
    """
    Records an employee's daily attendance, including clock-in, clock-out,
    break durations, and total work time.
    """
    STATUS_CHOICES = (
        ('CLOCK_IN', 'Clocked In'),
        ('ON_BREAK', 'On Break'),
        ('CLOCK_OUT', 'Clocked Out'),
    )

    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(default=date.today)
    clock_in = models.DateTimeField(null=True, blank=True)
    clock_out = models.DateTimeField(null=True, blank=True)
    
    # Store total break duration in seconds for the day
    break_seconds = models.PositiveIntegerField(default=0)
    # Temporary field to track when a break started, used for calculating break_seconds
    last_break_start = models.DateTimeField(null=True, blank=True)
    
    total_work_seconds = models.PositiveIntegerField(default=0)
    shift = models.ForeignKey(Shift, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='CLOCK_IN')

    class Meta:
        # Ensures an employee can only have one active attendance record per day
        unique_together = ('employee', 'date')
        ordering = ['-date', '-clock_in']
        verbose_name = "Attendance Record"
        verbose_name_plural = "Attendance Records"

    def __str__(self):
        return f"{self.employee.username}'s attendance on {self.date}"

    def calculate_total_work_seconds(self):
        """
        Calculates the total work duration for the day, excluding breaks.
        """
        if self.clock_in and self.clock_out:
            duration = self.clock_out - self.clock_in
            total_seconds_gross = int(duration.total_seconds())
            self.total_work_seconds = max(0, total_seconds_gross - self.break_seconds)
            return self.total_work_seconds
        return 0

    def save(self, *args, **kwargs):
        """
        Overrides save to ensure total_work_seconds is computed on clock-out.
        """
        if self.clock_in and self.clock_out and self.status == 'CLOCK_OUT':
            self.calculate_total_work_seconds()
        super().save(*args, **kwargs)
