# OJT Manager System Requirements

See [srs.md](./srs.md) for the full Software Requirements Specification and acceptance criteria, and [data-model.md](./data-model.md) for the normalization and index rationale.

## Purpose and roles

OJT Manager supports internship hour tracking, student progress documentation, and supervisor evaluation.

- **Student trainee:** record attendance, submit daily logs, upload weekly PDF reports, submit milestone files, and track approved hours.
- **Faculty advisor:** see assigned students, review daily logs and weekly reports, grade milestone submissions, and identify students below the progress threshold.

## Core functional requirements

1. A student can register with a unique student ID and receives a student profile.
2. Faculty and students can authenticate with Django's session system.
3. Student pages are limited to student profiles; faculty review pages are limited to faculty profiles and their assigned internships. Authenticated wrong-role requests return HTTP 403.
4. Students can record attendance, daily activities, weekly reports, and milestone files.
5. Faculty can approve, request revision, or reject daily logs, reports, and milestone submissions, including feedback and milestone scores.
6. Only approved daily-log hours count toward OJT completion.
7. Student metrics and faculty search/risk tables load asynchronously from JSON endpoints.
8. Uploaded PDF files are restricted by extension, declared MIME type, PDF signature, and a 5 MB maximum size.

## Non-functional requirements

- Django ORM relationships and constraints protect relational integrity; passwords use Django's salted PBKDF2 hasher.
- Django template autoescaping and CSRF middleware remain enabled.
- Pages use Bootstrap 5 and responsive layout patterns.
- Credentials and deployment secrets are read from `.env`; do not commit `.env`.
- Demo seed data is for local development only and is disabled when `DEBUG=False`.

## Scope notes

The current at-risk rule is an active internship with less than 50% of required hours approved. Rate limiting, audit-log tables, PDF/CSV export, and real-time notifications are optional extra-credit items, not prerequisites for the required workflows.
