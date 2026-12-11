# Data Model, Normalization, and Indexing

## Relational design and 3NF

The schema separates facts by entity so attributes are stored with the entity they describe:

- `auth_user` contains login identity, names, email, and hashed credentials.
- `StudentProfile` and `FacultyProfile` contain role-specific IDs and academic/department details. Their one-to-one user foreign keys avoid duplicating identity data.
- `Internship` stores the student's placement and assigned supervisor. `student` is one-to-one, while `faculty_supervisor` references the faculty profile.
- `AttendanceRecord`, `DailyLog`, and `WeeklyReport` each reference an internship; student and company details are not repeated on those rows.
- `Milestone` references an internship. `MilestoneSubmission` references a milestone and its reviewing faculty member.
- `AuditLog` references the acting user and stores action metadata separately from business records.

For each table, non-key attributes describe the row identified by its primary key. Role-specific attributes are not stored in `auth_user`; internship details are not repeated across logs; and submissions reference milestones rather than copying milestone and internship columns. These separations avoid partial and transitive dependencies and provide a 3NF relational structure. Django's built-in user/auth tables are part of the schema.

## Integrity constraints

- Student ID and employee ID are unique.
- Student and internship are one-to-one.
- Attendance has a unique `(internship, date)` constraint.
- Relationships use explicit Django foreign keys with defined deletion behavior.
- Worked hours and milestone scores have non-negative / bounded validators.

## Index strategy

Django automatically indexes foreign-key columns unless `db_index=False` is specified. The models additionally declare indexes for the common review and aggregation paths:

| Index | Query supported |
|---|---|
| `AttendanceRecord` unique `(internship, date)` | Find or enforce one attendance row per internship/day. |
| `DailyLog (internship, status, date)` | Aggregate approved hours and retrieve recent approved logs for a student's internship. |
| `WeeklyReport (internship, status, submitted_at)` | Find pending reports and retrieve a student's reports in submission order. |
| `MilestoneSubmission (milestone, status)` | Find and count pending submissions for a milestone. |
| `AuditLog (action, created_at)` and indexed timestamp | Filter audit events by action and time and show newest events first. |

These are ordinary B-tree indexes created through Django migrations. Additional indexes should be added only when query plans and production data show a need; indexing every field increases write and storage costs.

## Schema evolution

The current schema is defined by `backend/app/models.py` and the Django migrations in `backend/app/migrations/`. Run `python manage.py makemigrations --check --dry-run` to detect model changes that have not been captured in a migration.
