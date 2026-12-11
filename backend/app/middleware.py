from django.http import HttpResponseForbidden

from .models import FacultyProfile, StudentProfile


class RoleBasedAccessMiddleware:
    student_routes = {
        "attendance",
        "daily_logs",
        "weekly_reports",
        "milestone_submissions",
        "student_metrics_api",
    }
    faculty_routes = {
        "faculty_dashboard",
        "faculty_weekly_reports",
        "faculty_daily_logs",
        "faculty_students_api",
        "faculty_review_daily_log",
        "faculty_milestone_submissions",
        "faculty_review_milestone_submission",
        "faculty_export_hours",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated or request.user.is_superuser:
            return None

        route_name = getattr(request.resolver_match, "url_name", None)
        if route_name == "home":
            allowed = (
                StudentProfile.objects.filter(user_id=request.user.pk).exists()
                or FacultyProfile.objects.filter(user_id=request.user.pk).exists()
            )
        elif route_name in self.student_routes:
            allowed = StudentProfile.objects.filter(user_id=request.user.pk).exists()
        elif route_name in self.faculty_routes:
            allowed = FacultyProfile.objects.filter(user_id=request.user.pk).exists()
        else:
            return None

        if not allowed:
            return HttpResponseForbidden("You do not have permission to access this page.")
        return None
