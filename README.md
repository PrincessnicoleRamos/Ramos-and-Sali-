# OJT Manager

OJT Manager is a Django application for student internship tracking and faculty review. It follows the ICT 07 Option C theme.

## Local setup (Windows PowerShell)

1. Install Python 3.10+ and MySQL or MariaDB 10.5+.
2. From the project root, create and activate a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`; set a private `SECRET_KEY` and the local database credentials. Do not commit `.env`.
4. Create the database configured by `DB_NAME` in MySQL, with `utf8mb4` character set and collation.
5. Apply migrations and create local sample data:

   ```powershell
   cd backend
   ..\venv\Scripts\python.exe manage.py migrate
   ..\venv\Scripts\python.exe manage.py seed_demo_data
   ..\venv\Scripts\python.exe manage.py runserver
   ```

6. Open <http://127.0.0.1:8000/>.

Choose exactly one demo-data method on a fresh database:

- Recommended: `..\venv\Scripts\python.exe manage.py seed_demo_data`. This creates demo users, OJT records, and example PDF files.
- Django fixture: `..\venv\Scripts\python.exe manage.py loaddata ..\database_seed.json`.
- MySQL/MariaDB SQL fixture: run `database_seed.sql` in MySQL Workbench or with the MySQL client after migrations. The SQL fixture creates relational demo records but does not create physical PDF files.

Do not load more than one seed method into the same database. Both the JSON fixture and SQL file use fixed demo IDs and are intended only for a fresh database.

The seed command is disabled unless `DEBUG=True`. It creates these **local-development-only** accounts:

| Role | Username | Password |
|---|---|---|
| Student trainee | `demo.student` | `DemoStudent2026!` |
| Faculty advisor | `demo.faculty` | `DemoFaculty2026!` |

Do not use these credentials in a deployed environment. The command creates a sample internship, approved and pending daily logs, a milestone submission, and a weekly PDF report.

## Implemented workflows

- Student registration with Django password hashing and a student profile.
- Student attendance clock-in/clock-out, daily logs, weekly PDF reports, and milestone PDF submissions.
- Faculty dashboards limited to assigned students; reviews for daily logs, weekly reports, and milestone submissions.
- Completion percentage based on faculty-approved daily-log hours.
- Fetch-powered student metrics and faculty search/risk filtering; Chart.js charts on both role dashboards.
- Server-side PDF extension, declared MIME type, file signature, and 5 MB size validation.
- CSRF protection for forms and fetch-based review requests; role checks return HTTP 403 for wrong-role access.
- Faculty-only CSV export of approved-hour summaries; CSV cells are protected against spreadsheet formula injection.
- API rate limiting and an audit log for faculty review and CSV export actions.

At-risk currently means an active internship with less than 50% of required hours approved. This is a demo rule and can be revised to match the team's evaluation policy.

The rate limit defaults to 120 requests per API route per user/IP in a 60-second window. Django's default local-memory cache is suitable for local development; production deployments with multiple workers should configure a shared cache backend. Audit entries are visible to superusers in Django Admin.

## Security and environment

Django's default password hasher uses salted PBKDF2. Keep secrets in `.env`, leave `.env` out of source control, and set `DEBUG=False` plus a production `ALLOWED_HOSTS` before deployment. The built-in development server is not a production server.

See [docs/srs.md](./docs/srs.md) for the full Software Requirements Specification, [docs/data-model.md](./docs/data-model.md) for normalization and indexing, [docs/api.md](./docs/api.md) for API routes, and [docs/deployment.md](./docs/deployment.md) for production readiness.

The full Software Requirements Specification is in `docs/srs.md`. Normalization and query-index rationale are in `docs/data-model.md`. This repository is a local-development project; it is not deployed to production. Before production use, configure a production database, HTTPS/domain, static and private media storage, backups, monitoring, and a shared cache backend. See the security notes above and do not use demo credentials in production.
