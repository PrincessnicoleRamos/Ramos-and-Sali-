-- OJT Manager demo seed for MySQL/MariaDB.
-- Run only after `python manage.py migrate` on a fresh database.
-- Choose this OR database_seed.json OR `manage.py seed_demo_data`; do not combine them.
-- The seed command is recommended when sample PDF files are needed.

SET NAMES utf8mb4;
START TRANSACTION;

INSERT INTO auth_user (
    id, password, last_login, is_superuser, username, first_name, last_name,
    email, is_staff, is_active, date_joined
) VALUES
(
    90001,
    'pbkdf2_sha256$1000000$8zdrF0BQmd4SIjPGPxyqxk$f+8zzZbtOyDMkIZihfM+Mu233QDcQZOXfQWenaDwPZo=',
    NULL, 0, 'demo.student', 'Demo', 'Student',
    'demo.student@example.test', 0, 1, '2026-12-11 00:00:00'
),
(
    90002,
    'pbkdf2_sha256$1000000$DBTYQYv2cP3t9zR8mO6xm9$ImxDpMx/MDJTseamSUa4sfHyyxmVIKyJ5CRdXFe13vU=',
    NULL, 0, 'demo.faculty', 'Demo', 'Faculty',
    'demo.faculty@example.test', 0, 1, '2026-12-11 00:00:00'
);

INSERT INTO app_studentprofile (
    id, user_id, student_id, course, year_level, section
) VALUES (
    90001, 90001, 'DEMO-2026', 'BS Computer Science', 4, '4BSCS'
);

INSERT INTO app_facultyprofile (
    id, user_id, employee_id, department
) VALUES (
    90002, 90002, 'FAC-DEMO-01', 'Computer Science'
);

INSERT INTO app_internship (
    id, company_name, company_address, required_hours, start_date, end_date,
    status, faculty_supervisor_id, student_id
) VALUES (
    90003, 'Example Technology Co.', 'Demo address', 120.00,
    '2026-11-11', '2027-02-11', 'Active', 90002, 90001
);

INSERT INTO app_dailylog (
    id, date, tasks_completed, challenges, learnings, hours_worked, status,
    faculty_feedback, reviewed_by_id, internship_id
) VALUES
(
    90004, '2026-12-09',
    'Completed onboarding and initial project tasks.',
    '', 'Reviewed the team''s development workflow.', 12.00,
    'Approved', '', 90002, 90003
),
(
    90005, '2026-12-10',
    'Prepared a progress update for the supervisor.',
    'Waiting for access to a test environment.',
    'Practiced writing clear technical updates.', 6.00,
    'Pending', '', NULL, 90003
);

INSERT INTO app_milestone (
    id, internship_id, title, description, due_date
) VALUES (
    90006, 90003, 'Demo progress report',
    'Submit a short PDF summary of OJT progress.', '2026-12-25'
);

COMMIT;
