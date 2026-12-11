
from django.contrib import admin
from .models import (
    StudentProfile,
    FacultyProfile,
    Internship,
    AttendanceRecord,
    DailyLog,
    WeeklyReport,
    Milestone,
    MilestoneSubmission,
)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("student_id", "user", "course", "year_level")
    search_fields = ("student_id", "user__username", "user__first_name", "user__last_name")


@admin.register(FacultyProfile)
class FacultyProfileAdmin(admin.ModelAdmin):
    list_display = ("employee_id", "user", "department")
    search_fields = ("employee_id", "user__username")


@admin.register(Internship)
class InternshipAdmin(admin.ModelAdmin):
    list_display = ("student", "company_name", "required_hours", "status")
    list_filter = ("status",)
    search_fields = ("company_name", "student__student_id")


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("internship", "date", "time_in", "time_out", "status")
    list_filter = ("status", "date")


@admin.register(DailyLog)
class DailyLogAdmin(admin.ModelAdmin):
    list_display = ("internship", "date", "hours_worked")
    list_filter = ("date",)


@admin.register(WeeklyReport)
class WeeklyReportAdmin(admin.ModelAdmin):
    list_display = ("internship", "week_start", "week_end", "status")
    list_filter = ("status",)


@admin.register(Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ("title", "internship", "due_date")


@admin.register(MilestoneSubmission)
class MilestoneSubmissionAdmin(admin.ModelAdmin):
    list_display = ("milestone", "submitted_at", "status", "score")
    list_filter = ("status",)
