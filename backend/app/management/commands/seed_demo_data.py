from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from app.models import (
    DailyLog,
    FacultyProfile,
    Internship,
    Milestone,
    MilestoneSubmission,
    StudentProfile,
    WeeklyReport,
)


def build_demo_pdf():
    stream = (
        b"BT /F1 16 Tf 30 80 Td "
        b"(OJT Manager demo submission) Tj ET\n"
    )
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\n"
        b"stream\n" + stream + b"endstream",
    ]
    document = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(document))
        document.extend(f"{object_id} 0 obj\n".encode("ascii"))
        document.extend(body)
        document.extend(b"\nendobj\n")

    xref_offset = len(document)
    document.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    document.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        document.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    document.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(document)


class Command(BaseCommand):
    help = "Create local-only sample student/faculty accounts and OJT data."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data can only be created when DEBUG=True.")

        student_user, _ = User.objects.get_or_create(
            username="demo.student",
            defaults={
                "first_name": "Demo",
                "last_name": "Student",
                "email": "demo.student@example.test",
            },
        )
        student_user.set_password("DemoStudent2026!")
        student_user.save()

        faculty_user, _ = User.objects.get_or_create(
            username="demo.faculty",
            defaults={
                "first_name": "Demo",
                "last_name": "Faculty",
                "email": "demo.faculty@example.test",
            },
        )
        faculty_user.set_password("DemoFaculty2026!")
        faculty_user.save()

        student_group, _ = Group.objects.get_or_create(name="Student")
        faculty_group, _ = Group.objects.get_or_create(name="Faculty")
        student_user.groups.add(student_group)
        faculty_user.groups.add(faculty_group)

        student, _ = StudentProfile.objects.get_or_create(
            user=student_user,
            defaults={
                "student_id": "DEMO-2026",
                "course": "BS Computer Science",
                "year_level": 4,
                "section": "4BSCS",
            },
        )
        faculty, _ = FacultyProfile.objects.get_or_create(
            user=faculty_user,
            defaults={
                "employee_id": "FAC-DEMO-01",
                "department": "Computer Science",
            },
        )

        today = timezone.localdate()
        internship, _ = Internship.objects.get_or_create(
            student=student,
            defaults={
                "faculty_supervisor": faculty,
                "company_name": "Example Technology Co.",
                "company_address": "Demo address",
                "required_hours": Decimal("120.00"),
                "start_date": today - timedelta(days=30),
                "end_date": today + timedelta(days=60),
                "status": Internship.Status.ACTIVE,
            },
        )
        if internship.faculty_supervisor_id != faculty.pk:
            internship.faculty_supervisor = faculty
            internship.save(update_fields=["faculty_supervisor"])

        DailyLog.objects.get_or_create(
            internship=internship,
            date=today - timedelta(days=2),
            defaults={
                "tasks_completed": "Completed onboarding and initial project tasks.",
                "challenges": "",
                "learnings": "Reviewed the team's development workflow.",
                "hours_worked": Decimal("12.00"),
                "status": DailyLog.Status.APPROVED,
                "reviewed_by": faculty,
            },
        )
        DailyLog.objects.get_or_create(
            internship=internship,
            date=today - timedelta(days=1),
            defaults={
                "tasks_completed": "Prepared a progress update for the supervisor.",
                "challenges": "Waiting for access to a test environment.",
                "learnings": "Practiced writing clear technical updates.",
                "hours_worked": Decimal("6.00"),
            },
        )

        milestone, _ = Milestone.objects.get_or_create(
            internship=internship,
            title="Demo progress report",
            defaults={
                "description": "Submit a short PDF summary of OJT progress.",
                "due_date": today + timedelta(days=14),
            },
        )
        pdf = build_demo_pdf()
        if not MilestoneSubmission.objects.filter(milestone=milestone).exists():
            submission = MilestoneSubmission(milestone=milestone)
            submission.submission_file.save(
                "demo-progress-report.pdf",
                ContentFile(pdf),
                save=True,
            )

        week_start = today - timedelta(days=7)
        week_end = today - timedelta(days=1)
        if not WeeklyReport.objects.filter(
            internship=internship,
            week_start=week_start,
            week_end=week_end,
        ).exists():
            report = WeeklyReport(
                internship=internship,
                week_start=week_start,
                week_end=week_end,
            )
            report.report_file.save(
                "demo-weekly-report.pdf",
                ContentFile(pdf),
                save=True,
            )

        self.stdout.write(self.style.SUCCESS("Local demo data is ready."))
        self.stdout.write("Student: demo.student / DemoStudent2026!")
        self.stdout.write("Faculty: demo.faculty / DemoFaculty2026!")
        self.stdout.write("These fixed demo credentials are for local development only.")
