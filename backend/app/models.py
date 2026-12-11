
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


# 1. STUDENT PROFILE
class StudentProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile"
    )
    student_id = models.CharField(max_length=50, unique=True)
    course = models.CharField(max_length=100)
    year_level = models.PositiveSmallIntegerField()
    section = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.student_id} - {self.user.get_full_name() or self.user.username}"


# 2. FACULTY PROFILE
class FacultyProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="faculty_profile"
    )
    employee_id = models.CharField(max_length=50, unique=True)
    department = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.employee_id} - {self.user.get_full_name() or self.user.username}"


# 3. INTERNSHIP
class Internship(models.Model):

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        ACTIVE = "Active", "Active"
        COMPLETED = "Completed", "Completed"
        DISCONTINUED = "Discontinued", "Discontinued"

    student = models.OneToOneField(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="internship"
    )
    faculty_supervisor = models.ForeignKey(
        FacultyProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="supervised_internships"
    )
    company_name = models.CharField(max_length=200)
    company_address = models.TextField()
    required_hours = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    def __str__(self):
        return f"{self.student} - {self.company_name}"


# 4. ATTENDANCE RECORD
class AttendanceRecord(models.Model):

    class Status(models.TextChoices):
        PRESENT = "Present", "Present"
        ABSENT = "Absent", "Absent"
        EXCUSED = "Excused", "Excused"

    internship = models.ForeignKey(
        Internship,
        on_delete=models.CASCADE,
        related_name="attendance_records"
    )
    date = models.DateField()
    time_in = models.TimeField(null=True, blank=True)
    time_out = models.TimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PRESENT
    )
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(
                fields=["internship", "date"],
                name="unique_attendance_per_internship_date"
            )
        ]

    def __str__(self):
        return f"{self.internship.student} - {self.date}"


# 5. DAILY LOG
class DailyLog(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending Review"
        APPROVED = "Approved", "Approved"
        REVISION = "Revision", "Needs Revision"
        REJECTED = "Rejected", "Rejected"

    internship = models.ForeignKey(
        Internship,
        on_delete=models.CASCADE,
        related_name="daily_logs"
    )
    date = models.DateField()
    tasks_completed = models.TextField()
    challenges = models.TextField(blank=True)
    learnings = models.TextField(blank=True)
    hours_worked = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    faculty_feedback = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        FacultyProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_daily_logs"
    )

    class Meta:
        ordering = ["-date"]
        indexes = [
            models.Index(
                fields=["internship", "status", "date"],
                name="dlog_int_stat_date_idx",
            ),
        ]

    def __str__(self):
        return f"Daily Log - {self.internship.student} - {self.date}"


# 6. WEEKLY REPORT
class WeeklyReport(models.Model):

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REVISION = "Revision", "Needs Revision"
        REJECTED = "Rejected", "Rejected"

    internship = models.ForeignKey(
        Internship,
        on_delete=models.CASCADE,
        related_name="weekly_reports"
    )
    week_start = models.DateField()
    week_end = models.DateField()
    report_file = models.FileField(upload_to="weekly_reports/")
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    faculty_feedback = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        FacultyProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_weekly_reports"
    )

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(
                fields=["internship", "status", "submitted_at"],
                name="wrep_int_stat_sub_idx",
            ),
        ]

    def __str__(self):
        return f"Weekly Report - {self.internship.student} - {self.week_start}"


# 7. MILESTONE
class Milestone(models.Model):
    internship = models.ForeignKey(
        Internship,
        on_delete=models.CASCADE,
        related_name="milestones"
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    due_date = models.DateField()

    def __str__(self):
        return f"{self.title} - {self.internship.student}"


# 8. MILESTONE SUBMISSION AND EVALUATION
class MilestoneSubmission(models.Model):

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REVISION = "Revision", "Needs Revision"
        REJECTED = "Rejected", "Rejected"

    milestone = models.ForeignKey(
        Milestone,
        on_delete=models.CASCADE,
        related_name="submissions"
    )
    submission_file = models.FileField(upload_to="milestone_submissions/")
    submitted_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )
    faculty_feedback = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        FacultyProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_milestone_submissions"
    )

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(
                fields=["milestone", "status"],
                name="msub_milestone_status_idx",
            ),
        ]

    def __str__(self):
        return f"Submission - {self.milestone.title}"


class AuditLog(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ojt_audit_events",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    action = models.CharField(max_length=64)
    target = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["action", "created_at"], name="audit_action_created_idx"),
        ]

    def __str__(self):
        return f"{self.action} at {self.created_at}"
