from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse

from .models import AuditLog


class ApiRateLimitAndAuditMiddleware:
    rate_limited_routes = {
        "student_metrics_api",
        "faculty_students_api",
        "faculty_review_daily_log",
        "faculty_review_milestone_submission",
        "faculty_export_hours",
    }
    audit_actions = {
        "faculty_review_daily_log": ("daily_log_review", "log_id"),
        "faculty_review_milestone_submission": (
            "milestone_submission_review",
            "submission_id",
        ),
        "faculty_weekly_reports": ("weekly_report_review", "report_id"),
        "faculty_export_hours": ("hours_csv_export", None),
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        route_name = getattr(request.resolver_match, "url_name", None)
        audit_config = self.audit_actions.get(route_name)
        if (
            (request.method == "POST" or route_name == "faculty_export_hours")
            and response.status_code < 400
            and audit_config
            and request.user.is_authenticated
        ):
            action, target_key = audit_config
            target = ""
            if target_key:
                target = (
                    request.resolver_match.kwargs.get(target_key)
                    or request.POST.get(target_key)
                    or ""
                )
            AuditLog.objects.create(
                user=request.user,
                ip_address=request.META.get("REMOTE_ADDR"),
                action=action,
                target=str(target),
            )
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        route_name = getattr(request.resolver_match, "url_name", None)
        if route_name not in self.rate_limited_routes:
            return None

        limit = max(1, int(getattr(settings, "OJT_API_RATE_LIMIT", 120)))
        window = max(1, int(getattr(settings, "OJT_API_RATE_WINDOW", 60)))
        actor = (
            f"user:{request.user.pk}"
            if request.user.is_authenticated
            else f"ip:{request.META.get('REMOTE_ADDR', 'unknown')}"
        )
        key = f"ojt-api-rate:{actor}:{route_name}"

        if cache.add(key, 1, timeout=window):
            count = 1
        else:
            try:
                count = cache.incr(key)
            except ValueError:
                if cache.add(key, 1, timeout=window):
                    count = 1
                else:
                    count = cache.incr(key)

        if count > limit:
            response = JsonResponse(
                {"error": "API request limit reached. Try again shortly."},
                status=429,
            )
            response["Retry-After"] = str(window)
            return response
        return None
