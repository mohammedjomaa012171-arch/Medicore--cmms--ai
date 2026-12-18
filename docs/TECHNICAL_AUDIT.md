# MediCore Biomedical CMMS — Technical Audit

**Assessment date:** 2026-12-17

**Scope:** CMMS application, SQLite schema and API, authentication/authorization, browser UI, integration tests, and setup guidance, including application-level remediations in the current feature branch.

**Method:** Manual source/design review plus the existing HTTP integration tests. This is not a penetration test, formal security assessment, or regulatory evaluation. Repository-level secret scanning, dependency advisory checks, CodeQL/SAST, and production-like load testing were not available/run.

## Summary

The project is a small, dependency-free single-process prototype. Its baseline controls include PBKDF2-SHA256 password hashes, HMAC-signed expiring cookies, CSRF tokens, server-side role checks, security headers, parameterized SQL, and transactional work-order/stock consumption. The app binds to loopback by default. It contains no patient-data fields and its current PM reminder is a deterministic maintenance-only rule.

**Do not expose this version as a production hospital service.** Application-level mitigations below are defense in depth; network deployment, audit integrity, and operational recovery still require environment-specific controls.

## Findings

| Priority | Area | Finding and impact | Recommended mitigation |
| --- | --- | --- | --- |
| High | Authentication | The app now applies a bounded per-IP sliding-window limit persisted in SQLite (default 5 attempts/15 minutes, client address stored only as a keyed hash), shared by workers using the same database. It does not coordinate across separate databases or provide alerting; PBKDF2 performs 600,000 rounds per attempt. | Keep edge rate limiting/monitoring at the production identity or reverse-proxy boundary. Account for proxy/NAT client-IP behavior and SQLite write contention; this app-level control is defense in depth, not a perimeter service. |
| High | Deployment | Python's built-in `http.server` is not a production server and does not provide TLS. Loopback is the default, but `CMMS_HOST` can expose the service on a network. | Keep loopback for local use. For shared use, deploy behind TLS using a maintained production server, set `CMMS_COOKIE_SECURE=1`, restrict ingress, and test proxy/header behavior. |
| Medium | Sessions and account lifecycle | Sessions now carry a random server-side session identifier; only its hash is stored, and logout revokes it. There are still no user disable/password-reset workflows or bulk revocation when staff access changes. | Add account lifecycle workflows that revoke all of a user's active sessions; preserve expiry and server-side role checks. |
| Medium | Database operations | A schema version and additive session table now initialize old databases, and `tools/backup_db.py` creates an integrity-checked online backup. This is not a full migration framework or recovery program; SQLite remains single-writer. | Add ordered migrations, scheduled off-host backup retention, restore drills, recovery objectives, and a production datastore decision before scale-out. |
| Medium | Auditability | Authenticated permission/CSRF denials are now recorded. Audit rows remain append-only by application convention, not tamper-evident; reads and unauthenticated denials are not comprehensively logged, and a DB operator can alter the file. | Export required events to access-controlled tamper-evident storage; define retention, read-event policy, and monitoring for audit-write failures. |
| Medium | Scale and reporting | Asset/part/work-order APIs now offer opt-in `limit`/`offset` pagination (max 200); legacy requests without pagination still return all rows. Reports and browser screens are not fully paginated or date-filtered. | Migrate clients to bounded requests, add UI navigation/report filters, indexes, and query-plan/load tests. |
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

The test suite exercises API authentication/roles, login throttling, session revocation, schema versioning, backup integrity, list pagination, work-order/inventory flows, and recommendations. No browser automation, hospital identity provider, manufacturer service documentation, production data volume, regulatory requirement set, multi-process rate-limit behavior, or external model provider was tested. The development HTTP server and lack of TLS remain deployment gates.
