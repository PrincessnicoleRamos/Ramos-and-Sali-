
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone
from datetime import datetime
from decimal import Decimal
from django.views.decorators.http import require_POST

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
    else:
        form = StudentRegistrationForm()

    return render(request, "register.html", {"form": form})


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
    return render(request, "dashboard.html")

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