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
]