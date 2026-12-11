from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import MAX_PDF_SIZE, WeeklyReportForm
from .models import (
    DailyLog,
    AuditLog,
    FacultyProfile,
    Internship,
    Milestone,
    MilestoneSubmission,
    StudentProfile,
    WeeklyReport,
)


class OJTWorkflowTests(TestCase):
    def setUp(self):
        self.student_user = User.objects.create_user(
            username="student",
            password="SecurePass123!",
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            student_id="STU-001",
            course="BS Computer Science",
            year_level=4,
            section="4BSCS",
        )
        self.faculty_user = User.objects.create_user(
            username="faculty",
            password="SecurePass123!",
            first_name="Demo",
            last_name="Faculty",
        )
        self.faculty = FacultyProfile.objects.create(
            user=self.faculty_user,
            employee_id="FAC-001",
            department="Computer Science",
        )
        today = timezone.localdate()
        self.internship = Internship.objects.create(
            student=self.student,
            faculty_supervisor=self.faculty,
            company_name="Example Co.",
            company_address="Example address",
            required_hours=Decimal("120.00"),
            start_date=today - timedelta(days=10),
            end_date=today + timedelta(days=80),
            status=Internship.Status.ACTIVE,
        )

    def make_log(self, status, date=None, hours="6.00"):
        return DailyLog.objects.create(
            internship=self.internship,
            date=date or timezone.localdate(),
            tasks_completed="Completed project tasks.",
            hours_worked=Decimal(hours),
            status=status,
        )

    def test_role_middleware_forbids_wrong_role(self):
        self.client.force_login(self.student_user)
        faculty_response = self.client.get(reverse("faculty_dashboard"))
        self.assertEqual(faculty_response.status_code, 403)

        self.client.force_login(self.faculty_user)
        student_response = self.client.get(reverse("attendance"))
        self.assertEqual(student_response.status_code, 403)

    def test_role_dashboards_render(self):
        self.client.force_login(self.student_user)
        student_response = self.client.get(reverse("home"))
        self.assertEqual(student_response.status_code, 200)
        self.assertContains(student_response, "Completion")
        self.assertContains(student_response, reverse("attendance"))

        self.client.force_login(self.faculty_user)
        faculty_response = self.client.get(reverse("faculty_dashboard"))
        self.assertEqual(faculty_response.status_code, 200)
        self.assertContains(faculty_response, "Assigned students")
        self.assertContains(faculty_response, reverse("faculty_daily_logs"))
        self.assertNotContains(faculty_response, "Demo Faculty")

    def test_student_registration_uses_two_steps_and_creates_account(self):
        registration_page = self.client.get(reverse("register"))
        self.assertEqual(registration_page.status_code, 200)
        self.assertContains(registration_page, 'data-auth-step="1"')
        self.assertContains(registration_page, 'data-auth-step="2"')

        response = self.client.post(
            reverse("register"),
            {
                "email": "new.student@example.com",
                "first_name": "New",
                "last_name": "Student",
                "username": "new-student",
                "student_id": "STU-NEW",
                "course": "BS Computer Science",
                "year_level": "4",
                "section": "4BSCS",
                "password1": "StrongUniquePass!2026",
                "password2": "StrongUniquePass!2026",
            },
        )

        self.assertRedirects(response, reverse("login"))
        self.assertTrue(User.objects.filter(username="new-student").exists())
        self.assertTrue(StudentProfile.objects.filter(student_id="STU-NEW").exists())

    def test_student_metrics_count_only_approved_hours(self):
        today = timezone.localdate()
        self.make_log(DailyLog.Status.APPROVED, today - timedelta(days=1), "12.00")
        self.make_log(DailyLog.Status.PENDING, today, "6.00")

        self.client.force_login(self.student_user)
        response = self.client.get(reverse("student_metrics_api"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["approved_hours"], 12.0)
        self.assertEqual(response.json()["progress_percent"], 10.0)
        self.assertEqual(sum(response.json()["daily_hours"]), 12.0)

    def test_assigned_faculty_can_approve_daily_log(self):
        log = self.make_log(DailyLog.Status.PENDING)
        self.client.force_login(self.faculty_user)

        response = self.client.post(
            reverse("faculty_review_daily_log", args=[log.pk]),
            {"status": DailyLog.Status.APPROVED, "faculty_feedback": "Hours verified."},
        )

        self.assertEqual(response.status_code, 200)
        log.refresh_from_db()
        self.assertEqual(log.status, DailyLog.Status.APPROVED)
        self.assertEqual(log.reviewed_by, self.faculty)
        self.assertTrue(AuditLog.objects.filter(
            user=self.faculty_user,
            action="daily_log_review",
            target=str(log.pk),
        ).exists())

    def test_student_cannot_submit_faculty_review(self):
        log = self.make_log(DailyLog.Status.PENDING)
        self.client.force_login(self.student_user)

        response = self.client.post(
            reverse("faculty_review_daily_log", args=[log.pk]),
            {"status": DailyLog.Status.APPROVED},
        )

        self.assertEqual(response.status_code, 403)
        log.refresh_from_db()
        self.assertEqual(log.status, DailyLog.Status.PENDING)

    def test_faculty_risk_filter_returns_only_at_risk_assigned_students(self):
        self.client.force_login(self.faculty_user)

        response = self.client.get(
            reverse("faculty_students_api"),
            {"risk": "at_risk"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["students"]), 1)
        self.assertEqual(response.json()["students"][0]["risk"], "At risk")

    def test_faculty_csv_export_contains_assigned_student_summary(self):
        self.make_log(DailyLog.Status.APPROVED, hours="12.00")
        self.internship.company_name = "=1+1"
        self.internship.save(update_fields=["company_name"])
        self.client.force_login(self.faculty_user)

        response = self.client.get(reverse("faculty_export_hours"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("STU-001", response.content.decode("utf-8"))
        self.assertIn("12.00", response.content.decode("utf-8"))
        self.assertIn("'=1+1", response.content.decode("utf-8"))
        self.assertTrue(AuditLog.objects.filter(
            user=self.faculty_user,
            action="hours_csv_export",
        ).exists())

    @override_settings(OJT_API_RATE_LIMIT=1, OJT_API_RATE_WINDOW=60)
    def test_api_rate_limit_returns_429_after_limit(self):
        cache.clear()
        self.client.force_login(self.student_user)
        url = reverse("student_metrics_api")

        first_response = self.client.get(url)
        second_response = self.client.get(url)

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 429)
        self.assertEqual(second_response["Retry-After"], "60")

    def test_faculty_can_grade_assigned_milestone_submission(self):
        milestone = Milestone.objects.create(
            internship=self.internship,
            title="Project milestone",
            description="Submit project progress.",
            due_date=timezone.localdate() + timedelta(days=7),
        )
        submission = MilestoneSubmission.objects.create(
            milestone=milestone,
            submission_file="milestone_submissions/test.pdf",
        )
        self.client.force_login(self.faculty_user)

        response = self.client.post(
            reverse("faculty_review_milestone_submission", args=[submission.pk]),
            {
                "status": MilestoneSubmission.Status.APPROVED,
                "score": "92.5",
                "faculty_feedback": "Good progress.",
            },
        )

        self.assertEqual(response.status_code, 200)
        submission.refresh_from_db()
        self.assertEqual(submission.score, Decimal("92.5"))
        self.assertEqual(submission.reviewed_by, self.faculty)

    def test_weekly_report_upload_requires_pdf_signature_and_size_limit(self):
        valid_form = WeeklyReportForm(
            data={
                "week_start": "2026-01-01",
                "week_end": "2026-01-07",
            },
            files={
                "report_file": SimpleUploadedFile(
                    "report.pdf",
                    b"%PDF-1.4\nsample",
                    content_type="application/pdf",
                ),
            },
        )
        self.assertTrue(valid_form.is_valid(), valid_form.errors)

        invalid_form = WeeklyReportForm(
            data={
                "week_start": "2026-01-01",
                "week_end": "2026-01-07",
            },
            files={
                "report_file": SimpleUploadedFile(
                    "report.pdf",
                    b"not a pdf",
                    content_type="application/pdf",
                ),
            },
        )
        self.assertFalse(invalid_form.is_valid())
        self.assertIn("report_file", invalid_form.errors)

        oversized_form = WeeklyReportForm(
            data={
                "week_start": "2026-01-01",
                "week_end": "2026-01-07",
            },
            files={
                "report_file": SimpleUploadedFile(
                    "large.pdf",
                    b"%PDF-" + b"x" * MAX_PDF_SIZE,
                    content_type="application/pdf",
                ),
            },
        )
        self.assertFalse(oversized_form.is_valid())
        self.assertIn("report_file", oversized_form.errors)


class ProtectedDocumentDownloadTests(TransactionTestCase):
    def test_weekly_report_download_is_limited_to_student_or_supervisor(self):
        student_user = User.objects.create_user(
            username="document-owner",
            password="SecurePass123!",
        )
        student = StudentProfile.objects.create(
            user=student_user,
            student_id="DOC-001",
            course="BS Computer Science",
            year_level=4,
        )
        faculty_user = User.objects.create_user(
            username="document-faculty",
            password="SecurePass123!",
        )
        faculty = FacultyProfile.objects.create(
            user=faculty_user,
            employee_id="DOC-FAC-001",
            department="Computer Science",
        )
        today = timezone.localdate()
        internship = Internship.objects.create(
            student=student,
            faculty_supervisor=faculty,
            company_name="Example Co.",
            company_address="Example address",
            required_hours=Decimal("120.00"),
            start_date=today - timedelta(days=10),
            end_date=today + timedelta(days=80),
            status=Internship.Status.ACTIVE,
        )
        unrelated_user = User.objects.create_user(
            username="unrelated",
            password="SecurePass123!",
        )

        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                report = WeeklyReport(
                    internship=internship,
                    week_start=today - timedelta(days=7),
                    week_end=today - timedelta(days=1),
                )
                report.report_file.save(
                    "weekly.pdf",
                    SimpleUploadedFile(
                        "weekly.pdf",
                        b"%PDF-1.4\nsample",
                        content_type="application/pdf",
                    ),
                    save=True,
                )
                self.client.force_login(student_user)
                response = self.client.get(
                    reverse("download_weekly_report", args=[report.pk])
                )
                self.assertEqual(response.status_code, 200)
                self.assertIn("attachment", response["Content-Disposition"])
                response.close()

                self.client.force_login(unrelated_user)
                denied = self.client.get(
                    reverse("download_weekly_report", args=[report.pk])
                )
                self.assertEqual(denied.status_code, 403)


class DemoFixtureTests(TransactionTestCase):
    def test_database_fixture_loads_hashed_demo_accounts(self):
        fixture_path = Path(__file__).resolve().parents[2] / "database_seed.json"
        call_command("loaddata", str(fixture_path), verbosity=0)

        student = User.objects.get(username="demo.student")
        faculty = User.objects.get(username="demo.faculty")
        self.assertTrue(student.check_password("DemoStudent2026!"))
        self.assertTrue(faculty.check_password("DemoFaculty2026!"))
        self.assertTrue(hasattr(student, "student_profile"))
        self.assertTrue(hasattr(faculty, "faculty_profile"))
