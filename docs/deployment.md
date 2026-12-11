# Deployment Readiness

## Current status

The project is configured for local development and has not been deployed to a production host. No hosting provider, public domain, TLS certificate, production database, or production credentials have been selected.

## Production checklist

1. Select a supported host and production MySQL-compatible database; provision a least-privilege database user.
2. Set `DEBUG=False`, a unique secret `SECRET_KEY`, production `ALLOWED_HOSTS`, and the required CSRF trusted origins through protected environment configuration.
3. Enforce HTTPS and secure session/CSRF cookies at the application or trusted reverse-proxy layer.
4. Apply migrations through a controlled release process and run `python manage.py check --deploy`.
5. Collect and serve static assets with the hosting platform's production static-file service.
6. Store uploaded PDFs in private durable storage. Continue serving them only through the authorization-checked download views.
7. Configure a shared cache backend for rate limiting when more than one worker or application instance is used.
8. Configure database backups, log retention, monitoring, and an incident contact.
9. Run the test suite and verify student/faculty authorization, file downloads, PDF validation, CSRF, async dashboards, and responsive layouts against the production-like configuration.
10. Do not load demo seed data or use demo credentials in production.

The Django development server (`manage.py runserver`) is for local demonstration only. The production WSGI server and host-specific static/media configuration must be chosen with the deployment platform.
