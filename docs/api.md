# OJT Manager JSON API

All endpoints require an authenticated session. Student and faculty APIs also enforce the corresponding profile role. POST requests require Django CSRF protection; browser clients send the rendered `csrfmiddlewaretoken` as `X-CSRFToken`.

## Student metrics

`GET /api/student/metrics/`

Returns approved hours, required hours, percentage completion (capped at 100), and approved daily hours for the last seven days.

```json
{
  "approved_hours": 12.0,
  "required_hours": 120.0,
  "progress_percent": 10.0,
  "labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
  "daily_hours": [0.0, 0.0, 12.0, 0.0, 0.0, 0.0, 0.0]
}
```

## Faculty student list

`GET /faculty-students.json?q=<search>&risk=all|at_risk|on_track`

Returns students assigned to the signed-in faculty advisor, approved/required hours, progress, and risk status. The at-risk rule is documented in the README.

## Faculty CSV report

`GET /faculty/reports/ojt-hours.csv`

Downloads a CSV summary of approved/required hours for internships assigned to the signed-in faculty advisor. User-controlled text cells are escaped against spreadsheet formula injection.

## Daily-log review

`POST /faculty-daily-logs/<log_id>/review/` form fields: `status` (`Approved`, `Revision`, or `Rejected`) and optional `faculty_feedback` (up to 2,000 characters).

## Milestone review

`POST /faculty-milestone-submissions/<submission_id>/review/` form fields: `status` (`Approved`, `Revision`, or `Rejected`), optional `score` (0-100), and optional `faculty_feedback` (up to 2,000 characters).

Review endpoints only return records belonging to an internship supervised by the current faculty user. Invalid data receives HTTP 400; inaccessible/missing records receive HTTP 404.

## Protected document downloads

- `GET /documents/weekly-report/<report_id>/`
- `GET /documents/milestone-submission/<submission_id>/`

Downloads are available only to the report owner, the assigned supervising faculty member, or a superuser. Files are served as attachments and are not exposed through the public development media URL.

## API rate limits and audit trail

Student/faculty JSON endpoints and faculty exports/review actions are rate-limited per authenticated user or unauthenticated IP address. The default is 120 requests per route per 60 seconds; throttled requests receive HTTP 429 and a `Retry-After` header. Successful faculty reviews and CSV exports are recorded in the `AuditLog` table with actor, IP address, action, target, and timestamp. Only superusers can view audit entries in Django Admin.
