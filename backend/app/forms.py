from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import (
    DailyLog,
    FacultyProfile,
    MilestoneSubmission,
    StudentProfile,
    WeeklyReport,
)

MAX_PDF_SIZE = 5 * 1024 * 1024


def validate_pdf_upload(upload):
    if not upload.name.lower().endswith(".pdf"):
        raise ValidationError("Only PDF files are allowed.")
    if upload.size > MAX_PDF_SIZE:
        raise ValidationError("PDF files must be 5 MB or smaller.")
    if upload.content_type != "application/pdf":
        raise ValidationError("Upload a PDF file.")

    signature = upload.read(5)
    upload.seek(0)
    if signature != b"%PDF-":
        raise ValidationError("The uploaded file is not a valid PDF.")


class DailyLogForm(forms.ModelForm):
    class Meta:
        model = DailyLog
        fields = [
            "date",
            "tasks_completed",
            "challenges",
            "learnings",
            "hours_worked",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "tasks_completed": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "challenges": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "learnings": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "hours_worked": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0",
            }),
        }


class WeeklyReportForm(forms.ModelForm):
    class Meta:
        model = WeeklyReport
        fields = ["week_start", "week_end", "report_file"]
        widgets = {
            "week_start": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "week_end": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "report_file": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".pdf,application/pdf",
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        week_start = cleaned_data.get("week_start")
        week_end = cleaned_data.get("week_end")
        if week_start and week_end and week_end < week_start:
            self.add_error("week_end", "Week end must not be earlier than week start.")
        return cleaned_data

    def clean_report_file(self):
        report_file = self.cleaned_data.get("report_file")
        if report_file:
            validate_pdf_upload(report_file)
        return report_file


class StudentRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    student_id = forms.CharField(max_length=50)
    course = forms.CharField(max_length=100)
    year_level = forms.IntegerField(min_value=1, max_value=6)
    section = forms.CharField(max_length=50, required=False)

    class Meta:
        model = User
        fields = [
            "email",
            "first_name",
            "last_name",
            "username",
            "student_id",
            "course",
            "year_level",
            "section",
            "password1",
            "password2",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        autocomplete = {
            "username": "username",
            "first_name": "given-name",
            "last_name": "family-name",
            "email": "email",
            "student_id": "off",
            "course": "off",
            "year_level": "off",
            "section": "off",
            "password1": "new-password",
            "password2": "new-password",
        }
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            field.widget.attrs["autocomplete"] = autocomplete[name]

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"]
        if StudentProfile.objects.filter(student_id=student_id).exists():
            raise ValidationError("This student ID is already registered.")
        return student_id

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            StudentProfile.objects.create(
                user=user,
                student_id=self.cleaned_data["student_id"],
                course=self.cleaned_data["course"],
                year_level=self.cleaned_data["year_level"],
                section=self.cleaned_data["section"],
            )
        return user


class FacultyRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    employee_id = forms.CharField(max_length=50)
    department = forms.CharField(max_length=100)

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "employee_id",
            "department",
            "password1",
            "password2",
        ]

    def clean_employee_id(self):
        employee_id = self.cleaned_data["employee_id"]
        if FacultyProfile.objects.filter(employee_id=employee_id).exists():
            raise ValidationError("This employee ID is already registered.")
        return employee_id

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            FacultyProfile.objects.create(
                user=user,
                employee_id=self.cleaned_data["employee_id"],
                department=self.cleaned_data["department"],
            )
        return user


class MilestoneSubmissionForm(forms.ModelForm):
    class Meta:
        model = MilestoneSubmission
        fields = ["submission_file"]
        widgets = {
            "submission_file": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".pdf,application/pdf",
            }),
        }

    def clean_submission_file(self):
        submission_file = self.cleaned_data.get("submission_file")
        if submission_file:
            validate_pdf_upload(submission_file)
        return submission_file
