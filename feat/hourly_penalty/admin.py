from django.contrib import admin
from .models import HourlyLog, Penalty


@admin.register(HourlyLog)
class HourlyLogAdmin(admin.ModelAdmin):
    list_display = ('employee', 'attendance', 'hour_number', 'submitted_at', 'missed_flag')
    search_fields = ('employee__username',)


@admin.register(Penalty)
class PenaltyAdmin(admin.ModelAdmin):
    list_display = ('employee', 'penalty_type', 'amount', 'issued_at', 'is_paid')
    search_fields = ('employee__username', 'reason')
