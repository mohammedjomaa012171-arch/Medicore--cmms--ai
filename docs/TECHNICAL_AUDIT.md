# MediCore Biomedical CMMS — Technical Audit

**Assessment date:** 2026-12-17

**Scope:** MVP source at `feat/biomedical-cmms-mvp` (`app.py`, `static/`, `tests/`, and setup documentation).

**Method:** Manual source and design review plus the repository's HTTP integration tests. This is not a penetration test, formal security assessment, or regulatory evaluation. Repository-level secret scanning, dependency advisory checks, CodeQL/SAST, and production-like load testing were not available/run.

## Executive summary

The MVP is a useful local prototype with a small dependency footprint. The reviewed implementation uses parameterized SQL, PBKDF2-SHA256 password hashes, HMAC-signed expiring session cookies, CSRF tokens, role checks at API boundaries, restrictive browser headers, and database transactions for work-order/stock consumption. It does not collect patient data, and maintenance recommendations are explicitly advisory.

**Do not deploy this version as a production hospital service.** The standard-library HTTP server, lack of authentication throttling and session revocation, and absence of operational database controls need resolution before a network deployment. The listed controls are design evidence only, not validation of a production deployment.

## Findings and recommended actions

| Priority | Finding | Impact | Recommended action |
| --- | --- | --- | --- |
| High | No login rate limit, progressive delay, or abuse monitoring. Password verification performs 600,000 PBKDF2 rounds per attempt. | Online password guessing and request-driven CPU exhaustion are possible if the login endpoint is exposed. | Add shared, production-grade rate limiting and alerting at the identity/reverse-proxy boundary; avoid permanent account lockouts that enable denial of service. |
| High | The built-in `http.server` is a development server. Loopback is the default, but operators can bind to other interfaces; TLS is not provided by the app. | A misconfigured network deployment can expose credentials and session cookies over cleartext HTTP and lacks production server controls. | Keep loopback as the default. For any shared deployment, use a maintained production WSGI/ASGI server behind TLS, set `CMMS_COOKIE_SECURE=1`, restrict ingress, and test proxy/header configuration. |
| Medium | Sessions are stateless signed cookies. Logout clears the current browser cookie but cannot revoke a copied cookie; the token remains valid for up to eight hours. | Stolen sessions and staff changes cannot be invalidated immediately through an application session-management control. | Add server-side session identifiers, revocation, shorter configurable lifetime, and account disable/password-reset workflows. |
| Medium | SQLite schema setup uses `CREATE TABLE IF NOT EXISTS` without a schema version or migration runner; no backup/restore workflow is included. | Future schema changes and operational data recovery are not managed. | Add versioned migrations, tested backups/restores, retention, and a documented recovery objective before production. |
| Medium | Audit rows are append-only by application convention, not tamper-evident. Read access and some authorization failures are not audited, and an operator with database access can alter the file. | Audit evidence may be incomplete or altered during incident review. | Define required audit events and retention; export to access-controlled, tamper-evident storage and monitor audit-write failures. |
| Medium | Automated tests exercise the HTTP API and static page response, but do not run the browser workflows or exhaustively test every role/route combination. | UI wiring, localization, and authorization regressions may escape the current test suite. | Add browser-level tests for each role and core asset/work-order/stock workflows, including Arabic RTL and read-only views. |
| Low | Reporting is aggregate-only and unbounded; there are no date filters, pagination, scheduled PM work-order creation, or asset editing/retirement flows. | Usability and performance will degrade as a real hospital inventory grows. | Add scoped pagination, time windows, indexed queries, and operationally approved lifecycle/scheduling workflows. |

## Positive controls observed

- Database access uses parameterized statements; stock deductions and work-order creation share one transaction.
- Password hashes are salted and compared with constant-time digest comparison.
- Session signatures and CSRF tokens use HMAC-safe comparisons; cookies are `HttpOnly`, `SameSite=Strict`, and optionally `Secure`.
- API routes enforce role permissions server-side; UI tab hiding is supplementary only.
- Dynamic text rendered into tables/options is escaped, and the Content Security Policy disallows inline scripts.
- No patient/clinical fields or autonomous equipment-control actions are present.
- The PM endpoint returns a maintenance due-date advisory with `advisory_only: true`; it does not call an AI provider.

## Validation evidence and limits

The focused suite currently covers authentication/CSRF, bootstrap, role restrictions, equipment, work-order completion, part consumption and rollback, stock adjustments, audit access, reports, and maintenance-only recommendations. CI is configured to repeat the suite on Python 3.12 and 3.14 and check browser JavaScript syntax.

This review did not validate the application against hospital infrastructure, identity providers, manufacturer service documentation, a production database, or regulatory requirements. Treat the priorities above as release gates for any non-local deployment.
