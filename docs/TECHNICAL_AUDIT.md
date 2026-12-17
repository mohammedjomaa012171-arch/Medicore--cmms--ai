# MediCore Biomedical CMMS — Technical Audit

**Assessment date:** 2026-12-17

**Scope:** Current `main` implementation: `app.py`, SQLite schema and API, authentication/authorization, browser UI, existing integration tests, and setup guidance.

**Method:** Manual source/design review plus the existing HTTP integration tests. This is not a penetration test, formal security assessment, or regulatory evaluation. Repository-level secret scanning, dependency advisory checks, CodeQL/SAST, and production-like load testing were not available/run.

## Summary

The project is a small, dependency-free single-process prototype. Its baseline controls include PBKDF2-SHA256 password hashes, HMAC-signed expiring cookies, CSRF tokens, server-side role checks, security headers, parameterized SQL, and transactional work-order/stock consumption. The app binds to loopback by default. It contains no patient-data fields and its current PM reminder is a deterministic maintenance-only rule.

**Do not expose this version as a production hospital service.** The findings below prioritize authentication abuse controls, session lifecycle, the development HTTP server, data recovery, and audit integrity before network deployment.

## Findings

| Priority | Area | Finding and impact | Recommended mitigation |
| --- | --- | --- | --- |
| High | Authentication | Login has no throttling, progressive delay, or abuse monitoring. Password verification performs 600,000 PBKDF2 rounds per attempt; an exposed endpoint is susceptible to online guessing and request-driven CPU exhaustion. | Add shared rate limiting and alerting at a production identity/reverse-proxy boundary. Avoid permanent account lockouts that enable denial of service. |
| High | Deployment | Python's built-in `http.server` is not a production server and does not provide TLS. Loopback is the default, but `CMMS_HOST` can expose the service on a network. | Keep loopback for local use. For shared use, deploy behind TLS using a maintained production server, set `CMMS_COOKIE_SECURE=1`, restrict ingress, and test proxy/header behavior. |
| Medium | Sessions and account lifecycle | Sessions are stateless signed cookies with an eight-hour lifetime. Logout clears the current browser cookie but cannot revoke a copied token; the app has no user disable, password-reset, or session-revocation workflow. | Add server-side session identifiers/revocation and explicit staff deactivation/password-reset flows. Keep role and account-state checks server-side. |
| Medium | Database operations | `CREATE TABLE IF NOT EXISTS` is the only schema setup; there is no versioned migration, backup, or restore mechanism. SQLite is suitable for the local demo but has single-writer and operational limits. | Add ordered migrations, automated backup/restore drills, retention, recovery objectives, and an approved production datastore strategy before scale-out. |
| Medium | Auditability | Audit records are append-only by application convention, not tamper-evident. Read access and some authorization failures are not recorded; an operator with direct SQLite access can alter the database. | Define required security/business events and retention. Export to access-controlled tamper-evident storage and alert on audit-write failures. |
| Medium | Scale and reporting | Asset, part, and work-order list APIs return unbounded results; work-order listing also loads all part-consumption rows. Reports have no date range or pagination. | Add bounded pagination, query filters, indexes, and query-plan/load tests before growing the inventory. |
| Medium | Verification | HTTP API tests cover key flows, but browser workflows, the full role/route matrix, malformed-input fuzzing, and production configuration are not comprehensively tested. | Add browser tests for each role, including RTL, work-order/part flows, and forbidden routes; add security and load checks in a controlled environment. |
| Low | Data lifecycle | Equipment is append-oriented and work orders are terminal once completed; there are no asset edit/retire, correction, or migration workflows. | Define audited correction and lifecycle operations before importing authoritative hospital inventory. |

## Existing safeguards observed

- SQL statements use bound parameters; work-order creation and stock deductions share a transaction.
- Passwords are salted and hashed; digest comparisons and CSRF/session signature checks use constant-time comparison.
- Session cookies are `HttpOnly`, `SameSite=Strict`, and optionally `Secure`; API responses use `Cache-Control: no-store`.
- Authorization is checked on API routes; UI tab hiding is supplementary rather than the security boundary.
- Dynamic values rendered into tables/options are escaped; the Content Security Policy disallows inline scripts.
- No clinical/patient records, clinical recommendations, or autonomous equipment-control actions are present.

## Audit limits

The test suite passes locally on Python 3.12.3. The added CI matrix will validate Python 3.10, 3.12, and 3.14 when the workflow runs. No hospital identity provider, manufacturer service documentation, production data volume, regulatory requirement set, or external model provider was tested. Treat the High findings as deployment gates.
