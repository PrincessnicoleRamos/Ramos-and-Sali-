from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register_student, name="register"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),
    path("attendance/", views.attendance, name="attendance"),
    path("daily-logs/", views.daily_logs, name="daily_logs"),
    path("weekly-reports/", views.weekly_reports, name="weekly_reports"),
    path("milestone-submissions/", views.milestone_submissions, name="milestone_submissions"),
    path("faculty-dashboard/", views.faculty_dashboard, name="faculty_dashboard"),
    path("faculty-weekly-reports/", views.faculty_weekly_reports, name="faculty_weekly_reports"),
    path("faculty-daily-logs/", views.faculty_daily_logs, name="faculty_daily_logs"),
    path("faculty-students.json", views.faculty_students_api, name="faculty_students_api"),
    path("faculty-daily-logs/<int:log_id>/review/", views.faculty_review_daily_log, name="faculty_review_daily_log"),
    path("faculty-milestone-submissions/", views.faculty_milestone_submissions, name="faculty_milestone_submissions"),
    path("faculty-milestone-submissions/<int:submission_id>/review/", views.faculty_review_milestone_submission, name="faculty_review_milestone_submission"),
    path("api/student/metrics/", views.student_metrics_api, name="student_metrics_api"),
    path("documents/weekly-report/<int:report_id>/", views.download_weekly_report, name="download_weekly_report"),
    path("documents/milestone-submission/<int:submission_id>/", views.download_milestone_submission, name="download_milestone_submission"),
    path("faculty/reports/ojt-hours.csv", views.faculty_export_hours, name="faculty_export_hours"),
]