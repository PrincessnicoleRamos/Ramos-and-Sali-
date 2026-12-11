# OJT Manager Software Requirements Specification

## 1. Introduction

### 1.1 Purpose

This specification defines the functional and quality requirements for OJT Manager, an internship tracking and evaluation system for ICT 07 Option C. It is intended for the student development team, faculty reviewers, testers, and project assessors.

### 1.2 Scope

OJT Manager provides a web portal for students to record internship attendance, submit daily work logs and PDF reports, submit milestone evidence, and monitor faculty-approved hours. Faculty advisors use the portal to review student records, provide feedback, grade milestone submissions, monitor progress risk, and export hours summaries.

The application is implemented with Django, Django ORM, MySQL-compatible storage, HTML, Bootstrap 5, and vanilla JavaScript. Production hosting and third-party identity providers are outside the current implementation scope.

### 1.3 Definitions

- **OJT:** On-the-job training or internship.
- **Student:** Authenticated trainee with a `StudentProfile`.
- **Faculty:** Authenticated advisor with a `FacultyProfile`.
- **Approved hours:** Hours recorded in daily logs and approved by a faculty advisor.
- **At risk:** An active internship with less than 50% of its required hours approved.

## 2. Overall Description

### 2.1 User classes

| User class | Capabilities |
|---|---|
| Student trainee | Manage attendance, submit daily logs, weekly PDF reports, and milestone files; view review feedback and approved-hour progress. |
| Faculty advisor | View assigned students, review logs and weekly reports, grade milestone submissions, filter students by risk, and export assigned-student hours. |
| Superuser / administrator | Manage accounts and system data through Django Admin; view audit records. |

Faculty accounts are provisioned by an administrator. Public registration creates student accounts only.

### 2.2 Operating environment

- Python 3.10 or later and Django 5.2.
- MySQL or compatible MariaDB database.
- Modern browsers with JavaScript enabled.
- Bootstrap 5.3, vanilla JavaScript `fetch()`, and Chart.js.

### 2.3 Constraints and assumptions

- A student has at most one internship record.
- Every faculty review is limited to internships assigned to that faculty member.
- Student completion is calculated from approved daily-log hours; pending, revision, or rejected hours do not count.
- PDF submissions are limited to 5 MB and checked for file extension, declared MIME type, and PDF signature.
- Demo users and sample records are for local testing only.

## 3. Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | The system shall allow a student to register with a unique student ID and a password validated by Django's password validators. |
| FR-02 | The system shall authenticate users with Django sessions and provide a CSRF-protected logout action. |
| FR-03 | The system shall restrict student and faculty routes by role; unauthenticated users shall be redirected to sign-in and authenticated wrong-role requests shall receive HTTP 403. |
| FR-04 | A student shall record one attendance record per internship per date, with time-in and time-out actions. |
| FR-05 | A student shall submit a daily log containing date, completed tasks, challenges, learnings, and hours worked. |
| FR-06 | A student shall submit a weekly report PDF with a reporting period. The server shall reject invalid date ranges and invalid or oversized files. |
| FR-07 | A student shall submit PDF evidence for assigned milestones and view submission status, score, and faculty feedback. |
| FR-08 | Faculty shall approve, request revision, or reject assigned students' daily logs and weekly reports, with optional feedback. |
| FR-09 | Faculty shall approve, request revision, or reject assigned milestone submissions and may enter a score from 0 to 100 and feedback. |
| FR-10 | The system shall calculate approved hours and capped percentage completion using database ORM aggregation. |
| FR-11 | The student dashboard shall retrieve metrics asynchronously and render an interactive Chart.js visualization. |
| FR-12 | The faculty dashboard shall asynchronously search and filter assigned students by progress-risk status and render an interactive Chart.js visualization. |
| FR-13 | Faculty review forms shall submit through `fetch()` with a valid CSRF token and update review status without a full page reload. |
| FR-14 | Students and assigned faculty shall download protected report files only when authorized. |
| FR-15 | Faculty shall export an assigned-student approved-hours summary as CSV. Exported text cells shall be protected against spreadsheet formula injection. |
| FR-16 | The system shall rate-limit selected API and review routes and record successful faculty review/export actions in an audit table. |

## 4. External Interface Requirements

### 4.1 User interface

- Pages shall use responsive Bootstrap 5 layouts and support mobile, tablet, and desktop viewport sizes.
- Forms shall provide browser-side validation and server-side validation.
- Dynamic status and dashboard updates shall provide visible success or error feedback.
- Tables shall remain usable on narrow screens without causing document-level horizontal overflow.

### 4.2 Software interfaces

- Django views expose authenticated JSON endpoints for student metrics and faculty student filtering.
- HTML forms and JavaScript clients use Django CSRF tokens for state-changing requests.
- Chart.js consumes JSON metrics returned by the application.
- The database is accessed through Django ORM queries and migrations.

## 5. Non-Functional Requirements

### 5.1 Security

- Passwords shall be stored using Django's salted PBKDF2 password hasher.
- CSRF middleware shall protect state-changing form and fetch requests.
- Django template autoescaping shall remain enabled; JavaScript-generated text shall be inserted as text, not executable HTML.
- Role checks shall enforce least-privilege access and return HTTP 403 for authenticated users with the wrong role.
- Uploaded files shall be validated and served only through authorization-checked download views.
- Secrets shall be loaded from `.env`; `.env` shall not be committed.

### 5.2 Data integrity

- Relational data shall use primary keys, foreign keys, unique constraints, and query-oriented indexes.
- Models shall separate user identity, student/faculty profiles, internships, attendance, logs, reports, milestones, submissions, and audit records.
- ORM queries shall be used instead of concatenated raw SQL.

### 5.3 Reliability and maintainability

- Invalid data shall be rejected with clear validation feedback.
- Schema changes shall be represented by Django migrations.
- Automated tests shall cover authorization, core review workflows, file validation, metrics, and extra-credit behavior.
- Production deployments shall use a shared cache for rate limiting when multiple application workers are used.

## 6. Use Cases

### UC-01: Student records attendance

1. Student signs in and opens Attendance.
2. Student records time-in and later records time-out.
3. The server validates the action and persists the record for that internship and date.

### UC-02: Student submits daily work

1. Student completes the daily-log form.
2. The browser validates required fields and the server validates submitted values.
3. The log is saved as pending review.

### UC-03: Faculty reviews a daily log

1. Faculty opens Daily Log Reviews for assigned students.
2. Faculty selects a decision and optionally enters feedback.
3. The browser sends the form with CSRF protection.
4. The server authorizes the assigned record, saves the review, and records an audit event.

### UC-04: Student uploads a report or milestone

1. Student chooses a PDF and submits the form.
2. The server checks extension, MIME type, signature, and size.
3. The file is stored and linked to the student's internship or assigned milestone.

### UC-05: Faculty monitors student risk

1. Faculty dashboard requests the assigned-student JSON endpoint.
2. Faculty searches or chooses a risk filter.
3. The page refreshes its table and chart data asynchronously.

## 7. Acceptance Criteria

1. Student and faculty demo accounts can sign in and see role-appropriate navigation.
2. A student cannot access faculty-only routes; a faculty member cannot access student-only routes.
3. Pending or rejected daily-log hours do not increase student completion.
4. Invalid PDF signatures, unsupported types, and files over 5 MB are rejected.
5. Faculty review actions update the record asynchronously and create an audit entry.
6. Student metrics and faculty risk filters return valid JSON and update their dashboards.
7. Page-level horizontal overflow is absent at approximately 375 px, 768 px, and 1200 px viewports.
8. Django tests, system checks, and migration checks pass before submission.

## 8. Requirements Traceability

| Specification area | OJT Manager evidence |
|---|---|
| Student / faculty roles | `backend/app/middleware.py`, `backend/app/views.py` |
| OJT logs, attendance, reports, milestones | `backend/app/models.py`, student templates |
| Async features and charts | `static/js/student-dashboard.js`, `static/js/faculty-dashboard.js`, `static/js/faculty-reviews.js` |
| Data model and normalization | `docs/erd.mmd`, `docs/data-model.md` |
| API details | `docs/api.md` |
| Setup and demo accounts | `README.md`, `database_seed.json`, `database_seed.sql` |
| Security and tests | `backend/config/settings.py`, `backend/app/tests.py` |

## 9. Deferred / Deployment-Specific Work

- Production hosting, domain, TLS certificate, production database credentials, backups, and monitoring must be selected and configured for the deployment target.
- The optional real-time notification option is not implemented. The project already implements two extra-credit options: CSV reporting and rate limiting/audit logging.
