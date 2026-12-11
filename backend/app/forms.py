
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import (
    DailyLog,
    WeeklyReport,
    StudentProfile,
    FacultyProfile,
    MilestoneSubmission
)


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
            "date": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "tasks_completed": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
            "challenges": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
            "learnings": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
            "hours_worked": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0"
            }),
        }


from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import (
    DailyLog,
    WeeklyReport,
    StudentProfile,
    FacultyProfile
)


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
            "date": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "tasks_completed": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
            "challenges": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
            "learnings": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
            "hours_worked": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0"
            }),
        }


class WeeklyReportForm(forms.ModelForm):
    class Meta:
        model = WeeklyReport
        fields = [
            "week_start",
            "week_end",
            "report_file",
        ]

        widgets = {
            "week_start": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "week_end": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "report_file": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".pdf"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        week_start = cleaned_data.get("week_start")
        week_end = cleaned_data.get("week_end")
        report_file = cleaned_data.get("report_file")

        if week_start and week_end and week_end < week_start:
            self.add_error(
                "week_end",
                "Week end must not be earlier than week start."
            )

        if report_file:
            if not report_file.name.lower().endswith(".pdf"):
                self.add_error(
                    "report_file",
                    "Only PDF files are allowed."
                )

        return cleaned_data

class WeeklyReportForm(forms.ModelForm):
    class Meta:
        model = WeeklyReport
        fields = [
            "week_start",
            "week_end",
            "report_file",
        ]

        widgets = {
            "week_start": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "week_end": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "report_file": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".pdf"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        week_start = cleaned_data.get("week_start")
        week_end = cleaned_data.get("week_end")
        report_file = cleaned_data.get("report_file")

        if week_start and week_end and week_end < week_start:
            self.add_error(
                "week_end",
                "Week end must not be earlier than week start."
            )

        if report_file:
            if not report_file.name.lower().endswith(".pdf"):
                self.add_error(
                    "report_file",
                    "Only PDF files are allowed."
                )

        return cleaned_data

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
            "username",
            "first_name",
            "last_name",
            "email",
            "student_id",
            "course",
            "year_level",
            "section",
            "password1",
            "password2",
        ]

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"]
        if StudentProfile.objects.filter(student_id=student_id).exists():
            raise forms.ValidationError("This student ID is already registered.")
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
            raise forms.ValidationError("This employee ID is already registered.")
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
            "username",
            "first_name",
            "last_name",
            "email",
            "student_id",
            "course",
            "year_level",
            "section",
            "password1",
            "password2",
        ]

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"]
        if StudentProfile.objects.filter(student_id=student_id).exists():
            raise forms.ValidationError("This student ID is already registered.")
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
            raise forms.ValidationError("This employee ID is already registered.")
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
        fields = ['submission_file']

        widgets = {
            'submission_file': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf'
            }),
        }

    def clean_submission_file(self):
        file = self.cleaned_data.get('submission_file')

        if file and not file.name.lower().endswith('.pdf'):
            raise forms.ValidationError("Only PDF files are allowed.")

        return file
