
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.db import transaction
from django.db.models import Q, Sum
from django.http import FileResponse, Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.utils import timezone
import csv
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from django.views.decorators.http import require_GET, require_POST

from .forms import (
    StudentRegistrationForm,
    DailyLogForm,
    WeeklyReportForm,
    MilestoneSubmissionForm
)

from .models import (
    Internship,
    AttendanceRecord,
    DailyLog,
    WeeklyReport,
    Milestone,
    MilestoneSubmission,
    StudentProfile,
    FacultyProfile
)


def register_student(request):
    registration_step = 1
    if request.method == "POST":
        form = StudentRegistrationForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                student_group, created = Group.objects.get_or_create(
                    name="Student"
                )
                user.groups.add(student_group)

            messages.success(
                request,
                "Your student account has been created. You can now log in."
            )
            return redirect("login")
        if "password1" in form.errors or "password2" in form.errors:
            registration_step = 2
    else:
        form = StudentRegistrationForm()

    return render(
        request,
        "register.html",
        {"form": form, "registration_step": registration_step},
    )


def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("home")

        messages.error(request, "Invalid username or password.")

    return render(request, "login.html")


@login_required
def home(request):
    student = StudentProfile.objects.filter(user=request.user).first()
    if student is None and FacultyProfile.objects.filter(user=request.user).exists():
        return redirect("faculty_dashboard")

    internship = Internship.objects.filter(student=student).first() if student else None
    approved_hours = Decimal("0")
    required_hours = Decimal("0")
    if internship:
        approved_hours = internship.daily_logs.filter(
            status=DailyLog.Status.APPROVED
        ).aggregate(total=Sum("hours_worked"))["total"] or Decimal("0")
        required_hours = internship.required_hours

    progress = 0
    if required_hours:
        progress = min(100, round(float(approved_hours / required_hours * 100), 1))

    return render(request, "dashboard.html", {
        "internship": internship,
        "approved_hours": approved_hours,
        "required_hours": required_hours,
        "progress_percent": progress,
    })


@login_required
@require_GET
def student_metrics_api(request):
    student = StudentProfile.objects.filter(user=request.user).first()
    if student is None:
        return JsonResponse({"error": "Student profile not found."}, status=403)

    internship = Internship.objects.filter(student=student).first()
    today = timezone.localdate()
    week_start = today - timedelta(days=6)
    labels = [(week_start + timedelta(days=index)) for index in range(7)]
    hours_by_day = {day: Decimal("0") for day in labels}

    approved_hours = Decimal("0")
    required_hours = Decimal("0")
    if internship:
        approved_hours = internship.daily_logs.filter(
            status=DailyLog.Status.APPROVED
        ).aggregate(total=Sum("hours_worked"))["total"] or Decimal("0")
        required_hours = internship.required_hours
        recent_logs = internship.daily_logs.filter(
            status=DailyLog.Status.APPROVED,
            date__gte=week_start,
            date__lte=today,
        ).values_list("date", "hours_worked")
        for day, hours in recent_logs:
            hours_by_day[day] += hours

    progress = 0
    if required_hours:
        progress = min(100, round(float(approved_hours / required_hours * 100), 1))

    return JsonResponse({
        "approved_hours": float(approved_hours),
        "required_hours": float(required_hours),
        "progress_percent": progress,
        "labels": [day.strftime("%a") for day in labels],
        "daily_hours": [float(hours_by_day[day]) for day in labels],
    })

@login_required
def faculty_dashboard(request):
    try:
        faculty = FacultyProfile.objects.get(user=request.user)
    except FacultyProfile.DoesNotExist:
        messages.error(request, "Faculty profile not found.")
        return redirect("home")

    internships = Internship.objects.filter(
        faculty_supervisor=faculty
    ).select_related("student__user")

    total_students = internships.count()

    pending_reports = WeeklyReport.objects.filter(
        internship__in=internships,
        status=WeeklyReport.Status.PENDING
    ).count()

    pending_submissions = MilestoneSubmission.objects.filter(
        milestone__internship__in=internships,
        status=MilestoneSubmission.Status.PENDING
    ).count()

    return render(request, "faculty_dashboard.html", {
        "internships": internships,
        "total_students": total_students,
        "pending_reports": pending_reports,
        "pending_submissions": pending_submissions,
    })


@login_required
@require_GET
def faculty_students_api(request):
    faculty = FacultyProfile.objects.filter(user=request.user).first()
    if faculty is None:
        return JsonResponse({"error": "Faculty profile not found."}, status=403)

    internships = Internship.objects.filter(
        faculty_supervisor=faculty
    ).select_related(
        "student__user"
    ).annotate(
        approved_hours=Sum(
            "daily_logs__hours_worked",
            filter=Q(daily_logs__status=DailyLog.Status.APPROVED),
        )
    )

    search = request.GET.get("q", "").strip().casefold()
    risk_filter = request.GET.get("risk", "all")
    students = []
    at_risk_count = 0
    on_track_count = 0

    for internship in internships:
        student = internship.student
        approved_hours = internship.approved_hours or Decimal("0")
        required_hours = internship.required_hours
        progress = 0
        if required_hours:
            progress = min(100, round(float(approved_hours / required_hours * 100), 1))
        at_risk = internship.status == Internship.Status.ACTIVE and progress < 50
        risk = "At risk" if at_risk else "On track"
        at_risk_count += int(at_risk)
        on_track_count += int(not at_risk)

        name = student.user.get_full_name() or student.user.username
        if search and search not in " ".join(
            (name, student.student_id, internship.company_name)
        ).casefold():
            continue
        if risk_filter == "at_risk" and not at_risk:
            continue
        if risk_filter == "on_track" and at_risk:
            continue

        students.append({
            "student_id": student.student_id,
            "name": name,
            "company": internship.company_name,
            "internship_status": internship.status,
            "approved_hours": float(approved_hours),
            "required_hours": float(required_hours),
            "progress_percent": progress,
            "risk": risk,
        })

    return JsonResponse({
        "students": students,
        "summary": {
            "at_risk": at_risk_count,
            "on_track": on_track_count,
        },
    })


def _csv_safe(value):
    value = str(value)
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


@login_required
@require_GET
def faculty_export_hours(request):
    faculty = FacultyProfile.objects.filter(user=request.user).first()
    if faculty is None:
        return HttpResponseForbidden("Faculty profile not found.")

    internships = Internship.objects.filter(
        faculty_supervisor=faculty
    ).select_related(
        "student__user"
    ).annotate(
        approved_hours=Sum(
            "daily_logs__hours_worked",
            filter=Q(daily_logs__status=DailyLog.Status.APPROVED),
        )
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="ojt-hours-{timezone.localdate():%Y%m%d}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow([
        "Student ID",
        "Student Name",
        "Company",
        "Internship Status",
        "Approved Hours",
        "Required Hours",
        "Completion Percent",
        "Risk Status",
    ])
    for internship in internships:
        approved_hours = internship.approved_hours or Decimal("0")
        required_hours = internship.required_hours
        progress = 0
        if required_hours:
            progress = min(100, round(float(approved_hours / required_hours * 100), 1))
        risk = (
            "At risk"
            if internship.status == Internship.Status.ACTIVE and progress < 50
            else "On track"
        )
        student = internship.student
        writer.writerow([
            _csv_safe(student.student_id),
            _csv_safe(student.user.get_full_name() or student.user.username),
            _csv_safe(internship.company_name),
            internship.status,
            f"{approved_hours:.2f}",
            f"{required_hours:.2f}",
            f"{progress:.1f}",
            risk,
        ])
    return response


@require_POST
@login_required
def user_logout(request):
    logout(request)
    messages.success(request, "You have successfully logged out.")
    return redirect("login")


@login_required
def attendance(request):
    try:
        student = StudentProfile.objects.get(user=request.user)
    except StudentProfile.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    try:
        internship = student.internship
    except Internship.DoesNotExist:
        messages.error(request, "No internship record found.")
        return redirect("home")

    today = timezone.localdate()

    record, created = AttendanceRecord.objects.get_or_create(
        internship=internship,
        date=today
    )

    # Handle Time In
    if request.method == "POST" and request.POST.get("action") == "time_in":
        if record.time_in is None:
            record.time_in = timezone.localtime().time()
            record.save()
            messages.success(request, "Time In recorded successfully.")
        else:
            messages.error(request, "You have already recorded Time In today.")

        return redirect("attendance")

    # Handle Time Out
    if request.method == "POST" and request.POST.get("action") == "time_out":
        if record.time_in is None:
            messages.error(request, "Please record Time In first.")

        elif record.time_out is not None:
            messages.error(request, "You have already recorded Time Out today.")

        else:
            current_time = timezone.localtime()

            if current_time.time() <= record.time_in:
                messages.error(
                    request,
                    "Time Out must be later than Time In."
                )
            else:
                record.time_out = current_time.time()
                record.save()

                messages.success(
                    request,
                    "Time Out recorded successfully."
                )

        return redirect("attendance")

    # Get attendance history
    records = AttendanceRecord.objects.filter(
        internship=internship
    ).order_by("-date")

    # Calculate total completed hours
    total_seconds = 0

    for item in records:
        if item.time_in and item.time_out:
            start = datetime.combine(item.date, item.time_in)
            end = datetime.combine(item.date, item.time_out)

            duration = end - start

            if duration.total_seconds() > 0:
                total_seconds += duration.total_seconds()

    total_hours = Decimal(str(total_seconds / 3600)).quantize(
        Decimal("0.01")
    )

    return render(request, "attendance.html", {
        "record": record,
        "records": records,
        "total_hours": total_hours,
    })


@login_required
def daily_logs(request):
    try:
        student = StudentProfile.objects.get(user=request.user)
    except StudentProfile.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    try:
        internship = student.internship
    except Internship.DoesNotExist:
        messages.error(request, "Your internship profile has not been set up yet.")
        return redirect("home")

    if request.method == "POST":
        form = DailyLogForm(request.POST)

        if form.is_valid():
            daily_log = form.save(commit=False)
            daily_log.internship = internship
            daily_log.save()

            messages.success(request, "Daily log submitted successfully.")
            return redirect("daily_logs")
    else:
        form = DailyLogForm()

    logs = DailyLog.objects.filter(
        internship=internship
    ).order_by("-date")

    return render(request, "daily_logs.html", {
        "form": form,
        "logs": logs,
    })


@login_required
def weekly_reports(request):
    try:
        student = StudentProfile.objects.get(user=request.user)
    except StudentProfile.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    try:
        internship = student.internship
    except Internship.DoesNotExist:
        messages.error(request, "Your internship profile has not been set up yet.")
        return redirect("home")

    if request.method == "POST":
        form = WeeklyReportForm(request.POST, request.FILES)

        if form.is_valid():
            report = form.save(commit=False)
            report.internship = internship
            report.save()

            messages.success(
                request,
                "Weekly report submitted successfully."
            )
            return redirect("weekly_reports")
    else:
        form = WeeklyReportForm()

    reports = WeeklyReport.objects.filter(
        internship=internship
    ).order_by("-submitted_at")

    return render(request, "weekly_reports.html", {
        "form": form,
        "reports": reports,
    })


@login_required
def milestone_submissions(request):
    try:
        student = StudentProfile.objects.get(user=request.user)
    except StudentProfile.DoesNotExist:
        messages.error(request, "Student profile not found.")
        return redirect("home")

    try:
        internship = student.internship
    except Internship.DoesNotExist:
        messages.error(request, "No internship record found.")
        return redirect("home")

    milestones = Milestone.objects.filter(
        internship=internship
    )

    if request.method == "POST":
        form = MilestoneSubmissionForm(
            request.POST,
            request.FILES
        )

        milestone_id = request.POST.get("milestone_id")
        milestone = milestones.filter(id=milestone_id).first()

        if not milestone:
            messages.error(request, "Invalid milestone selected.")
            return redirect("milestone_submissions")

        if form.is_valid():
            submission = form.save(commit=False)
            submission.milestone = milestone
            submission.save()

            messages.success(
                request,
                "Milestone submitted successfully!"
            )
            return redirect("milestone_submissions")
    else:
        form = MilestoneSubmissionForm()

    submissions = MilestoneSubmission.objects.filter(
        milestone__internship=internship
    ).select_related("milestone")

    return render(request, "milestone_submissions.html", {
        "milestones": milestones,
        "form": form,
        "submissions": submissions,
    })

@login_required
def faculty_weekly_reports(request):
    try:
        faculty = FacultyProfile.objects.get(user=request.user)
    except FacultyProfile.DoesNotExist:
        messages.error(request, "Faculty profile not found.")
        return redirect("home")

    reports = WeeklyReport.objects.filter(
        internship__faculty_supervisor=faculty
    ).select_related(
        "internship__student__user"
    ).order_by("-submitted_at")

    if request.method == "POST":
        report_id = request.POST.get("report_id")
        report = reports.filter(id=report_id).first()

        if not report:
            messages.error(request, "Weekly report not found.")
            return redirect("faculty_weekly_reports")

        status = request.POST.get("status")
        feedback = request.POST.get("faculty_feedback", "").strip()

        allowed_statuses = [
            WeeklyReport.Status.APPROVED,
            WeeklyReport.Status.REVISION,
            WeeklyReport.Status.REJECTED,
        ]

        if status not in allowed_statuses:
            messages.error(request, "Invalid review status.")
            return redirect("faculty_weekly_reports")

        report.status = status
        report.faculty_feedback = feedback
        report.reviewed_by = faculty
        report.save()

        messages.success(request, "Weekly report reviewed successfully.")
        return redirect("faculty_weekly_reports")

    return render(request, "faculty_weekly_reports.html", {
        "reports": reports,
    })


@login_required
@require_GET
def faculty_daily_logs(request):
    faculty = FacultyProfile.objects.filter(user=request.user).first()
    if faculty is None:
        return JsonResponse({"error": "Faculty profile not found."}, status=403)

    logs = DailyLog.objects.filter(
        internship__faculty_supervisor=faculty
    ).select_related(
        "internship__student__user"
    )
    return render(request, "faculty_daily_logs.html", {"logs": logs})


@login_required
@require_POST
def faculty_review_daily_log(request, log_id):
    faculty = FacultyProfile.objects.filter(user=request.user).first()
    if faculty is None:
        return JsonResponse({"error": "Faculty profile not found."}, status=403)

    log = DailyLog.objects.filter(
        pk=log_id,
        internship__faculty_supervisor=faculty,
    ).first()
    if log is None:
        return JsonResponse({"error": "Daily log not found."}, status=404)

    status = request.POST.get("status")
    feedback = request.POST.get("faculty_feedback", "").strip()
    allowed_statuses = {
        DailyLog.Status.APPROVED,
        DailyLog.Status.REVISION,
        DailyLog.Status.REJECTED,
    }
    if status not in allowed_statuses:
        return JsonResponse({"error": "Choose a valid review status."}, status=400)
    if len(feedback) > 2000:
        return JsonResponse({"error": "Feedback must be 2000 characters or fewer."}, status=400)

    log.status = status
    log.faculty_feedback = feedback
    log.reviewed_by = faculty
    log.save(update_fields=["status", "faculty_feedback", "reviewed_by"])
    return JsonResponse({
        "id": log.pk,
        "status": log.status,
        "faculty_feedback": log.faculty_feedback,
    })


@login_required
@require_GET
def faculty_milestone_submissions(request):
    faculty = FacultyProfile.objects.filter(user=request.user).first()
    if faculty is None:
        return JsonResponse({"error": "Faculty profile not found."}, status=403)

    submissions = MilestoneSubmission.objects.filter(
        milestone__internship__faculty_supervisor=faculty
    ).select_related(
        "milestone",
        "milestone__internship__student__user",
    )
    return render(request, "faculty_milestone_submissions.html", {
        "submissions": submissions,
    })


@login_required
@require_POST
def faculty_review_milestone_submission(request, submission_id):
    faculty = FacultyProfile.objects.filter(user=request.user).first()
    if faculty is None:
        return JsonResponse({"error": "Faculty profile not found."}, status=403)

    submission = MilestoneSubmission.objects.filter(
        pk=submission_id,
        milestone__internship__faculty_supervisor=faculty,
    ).first()
    if submission is None:
        return JsonResponse({"error": "Milestone submission not found."}, status=404)

    status = request.POST.get("status")
    feedback = request.POST.get("faculty_feedback", "").strip()
    score_text = request.POST.get("score", "").strip()
    allowed_statuses = {
        MilestoneSubmission.Status.APPROVED,
        MilestoneSubmission.Status.REVISION,
        MilestoneSubmission.Status.REJECTED,
    }
    if status not in allowed_statuses:
        return JsonResponse({"error": "Choose a valid review status."}, status=400)
    if len(feedback) > 2000:
        return JsonResponse({"error": "Feedback must be 2000 characters or fewer."}, status=400)

    score = None
    if score_text:
        try:
            score = Decimal(score_text)
        except InvalidOperation:
            return JsonResponse({"error": "Enter a valid score from 0 to 100."}, status=400)
        if not score.is_finite() or not Decimal("0") <= score <= Decimal("100"):
            return JsonResponse({"error": "Enter a valid score from 0 to 100."}, status=400)

    submission.status = status
    submission.score = score
    submission.faculty_feedback = feedback
    submission.reviewed_by = faculty
    submission.save(update_fields=[
        "status",
        "score",
        "faculty_feedback",
        "reviewed_by",
    ])
    return JsonResponse({
        "id": submission.pk,
        "status": submission.status,
        "score": str(submission.score) if submission.score is not None else "",
        "faculty_feedback": submission.faculty_feedback,
    })


@login_required
def download_weekly_report(request, report_id):
    report = WeeklyReport.objects.select_related(
        "internship__student__user"
    ).filter(pk=report_id).first()
    if report is None:
        raise Http404("Report not found.")

    owns_report = report.internship.student.user_id == request.user.pk
    supervises_report = FacultyProfile.objects.filter(
        user_id=request.user.pk,
        supervised_internships=report.internship,
    ).exists()
    if not (request.user.is_superuser or owns_report or supervises_report):
        return HttpResponseForbidden("You do not have permission to access this file.")
    if not report.report_file:
        raise Http404("Report file not found.")
    try:
        file_handle = report.report_file.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Report file not found.") from exc
    filename = report.report_file.name.rsplit("/", 1)[-1]
    return FileResponse(file_handle, as_attachment=True, filename=filename, content_type="application/pdf")


@login_required
def download_milestone_submission(request, submission_id):
    submission = MilestoneSubmission.objects.select_related(
        "milestone__internship__student__user"
    ).filter(pk=submission_id).first()
    if submission is None:
        raise Http404("Submission not found.")

    internship = submission.milestone.internship
    owns_submission = internship.student.user_id == request.user.pk
    supervises_submission = FacultyProfile.objects.filter(
        user_id=request.user.pk,
        supervised_internships=internship,
    ).exists()
    if not (request.user.is_superuser or owns_submission or supervises_submission):
        return HttpResponseForbidden("You do not have permission to access this file.")
    if not submission.submission_file:
        raise Http404("Submission file not found.")
    try:
        file_handle = submission.submission_file.open("rb")
    except (FileNotFoundError, OSError) as exc:
        raise Http404("Submission file not found.") from exc
    filename = submission.submission_file.name.rsplit("/", 1)[-1]
    return FileResponse(file_handle, as_attachment=True, filename=filename, content_type="application/pdf")