import logging
from celery import shared_task
from django.conf import settings
from django.utils import timezone
from datetime import timedelta, datetime
from django.db import transaction
from decimal import Decimal

from feat.attendance.models import Attendance
from .models import HourlyLog, Penalty

logger = logging.getLogger(__name__)

@shared_task
def check_daily_penalties(for_date_str=None):
    """
    Celery task to check attendance and hourly logs for penalties.
    Runs for the previous day by default, or a specified date.
    """
    if for_date_str:
        for_date = datetime.strptime(for_date_str, '%Y-%m-%d').date()
    else:
        # Penalties are checked for the *previous* day's activities
        for_date = timezone.localdate() - timedelta(days=1)

    logger.info(f"Running daily penalty check for date: {for_date}")

    active_attendances = Attendance.objects.filter(date=for_date, clock_in__isnull=False)

    for attendance in active_attendances:
        try:
            with transaction.atomic():
                employee = attendance.employee
                
                # --- Rule 1: Worked < required_hours ---
                required_work_seconds = settings.DEFAULT_REQUIRED_WORK_HOURS * 3600
                if attendance.shift:
                    required_work_seconds = attendance.shift.get_required_work_seconds()

                if attendance.status == 'CLOCK_OUT' and attendance.total_work_seconds < required_work_seconds:
                    shortage_seconds = required_work_seconds - attendance.total_work_seconds
                    reason = f"Worked {shortage_seconds / 3600:.2f} hours less than the required {required_work_seconds / 3600:.2f} hours."
                    
                    if not Penalty.objects.filter(
                        attendance=attendance, 
                        penalty_type='WORK_HOURS_SHORTAGE', 
                        is_paid=False
                    ).exists():
                        Penalty.objects.create(
                            employee=employee,
                            attendance=attendance,
                            penalty_type='WORK_HOURS_SHORTAGE',
                            amount=Decimal(settings.PENALTY_MISSED_WORK_HOURS),
                            reason=reason
                        )
                        logger.warning(f"Penalty issued for {employee.username}: {reason}")
                elif attendance.status != 'CLOCK_OUT':
                    reason = "Did not clock out for the day, implying incomplete work record."
                    if not Penalty.objects.filter(
                        attendance=attendance, 
                        penalty_type='WORK_HOURS_SHORTAGE', 
                        is_paid=False
                    ).exists():
                        Penalty.objects.create(
                            employee=employee,
                            attendance=attendance,
                            penalty_type='WORK_HOURS_SHORTAGE',
                            amount=Decimal(settings.PENALTY_MISSED_WORK_HOURS),
                            reason=reason
                        )
                        logger.warning(f"Penalty issued for {employee.username}: {reason}")

                # --- Rule 2: Missed hourly log ---
                if attendance.clock_in and attendance.clock_out:
                    expected_log_hours = []
                    current_time_pointer = attendance.clock_in
                    while current_time_pointer < attendance.clock_out:
                        expected_log_hours.append(current_time_pointer.hour)
                        current_time_pointer += timedelta(hours=1)
                    expected_log_hours = sorted(list(set(expected_log_hours)))

                    submitted_log_hours = set(HourlyLog.objects.filter(attendance=attendance).values_list('hour_number', flat=True))

                    missed_hours = [hour for hour in expected_log_hours if hour not in submitted_log_hours]

                    for hour in missed_hours:
                        reason = f"Missed hourly log for hour {hour:02d}:00-{hour:02d}:59."
                        if not Penalty.objects.filter(
                            attendance=attendance, 
                            penalty_type='MISSED_HOURLY_LOG', 
                            reason=reason,
                            is_paid=False
                        ).exists():
                            Penalty.objects.create(
                                employee=employee,
                                attendance=attendance,
                                penalty_type='MISSED_HOURLY_LOG',
                                amount=Decimal(settings.PENALTY_MISSED_HOURLY_LOG),
                                reason=reason
                            )
                            logger.warning(f"Penalty issued for {employee.username}: {reason}")

        except Exception as e:
            logger.error(f"Error processing penalties for attendance {attendance.id}: {e}", exc_info=True)

    logger.info(f"Daily penalty check for {for_date} completed.")
