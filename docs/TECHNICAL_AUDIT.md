# MediCore CMMS — Technical Audit

**Audit basis:** focused source review of the current main branch. This is not a penetration test, formal verification, load test, or regulatory assessment.

## 1. Current product boundary

The repository contains a dependency-free Python HTTP application with a static bilingual browser interface and SQLite persistence. Its scope is biomedical equipment maintenance: asset registration, preventive/corrective work orders, spare-parts inventory and consumption, downtime/report summaries, user roles, audit events, and due-date maintenance advisories.

This is not a hospital information system, electronic medical record, clinical decision-support system, or certified medical device. Do not enter patient-identifiable or clinical information.

## 2. Existing strengths observed

- Parameterized SQL is used for database operations reviewed.
- SQLite foreign-key enforcement and relational constraints are defined.
- Work-order creation and associated stock deductions use a database transaction.
- Passwords use PBKDF2-HMAC-SHA256 with a random per-password salt.
- Session payloads are HMAC-SHA256 signed and signatures use constant-time comparison.
- Sessions expire, and authenticated requests re-check that the account exists.
- Role permissions are enforced in API handlers, not only by hiding UI controls.
- Authenticated state-changing requests require CSRF tokens.
- Baseline browser security headers and same-origin assets/API are used.
- Important domain actions are recorded in an audit table.
- Current recommendations are transparent due-date rules; no external AI model is called.
- Tests cover important authentication, authorization, inventory, audit, reporting, and recommendation flows.

## 3. Findings and limitations

### High priority before production

1. **Development HTTP server:** Python's built-in http.server is suitable for a controlled prototype, not a hardened public production deployment. Use a production-grade serving layer behind a correctly configured reverse proxy, after deployment review.
2. **No rate limiting or lockout:** login attempts are not rate-limited in the reviewed implementation. Add throttling, monitoring, and safe account recovery before exposure to untrusted networks.
3. **Session lifecycle:** cookies expire, but there is no server-side session registry or explicit revocation/rotation mechanism. Review logout invalidation, key rotation, concurrent sessions, and privilege-change handling.
4. **Secrets and transport:** a strong CMMS_SECRET_KEY, protected administrator credentials, TLS, secure cookie configuration, and restricted network access are prerequisites. Do not expose the development server directly to the public internet.
5. **Operational resilience:** tested backup/restore, database migrations, monitoring, log management, and recovery objectives are not yet a production operations package.
6. **Security validation:** functional tests do not replace dependency/security scanning, penetration testing, threat modelling, or independent review.

### Medium priority

- SQLite is appropriate for a local single-site MVP. For concurrent multi-user deployments, evaluate PostgreSQL, connection management, migrations, backup procedures, and transaction behaviour under load.
- Add pagination and bounded query windows for growing work-order, audit, asset, and inventory datasets.
- Define retention, export, access, and tamper-resistance requirements for audit events.
- Expand validation and tests for malformed JSON, field boundaries, database failures, every role/API combination, session expiry, logout, cookie flags, and concurrent requests.
- Add structured operational logging with request correlation; never log credentials, session tokens, or sensitive data.
- Add explicit password policy and administrator workflows for password changes, disabled accounts, and recovery.
- Document supported browsers, deployment topology, backup/restore, upgrades, and data ownership.

### Product and AI limitations

- Current recommendations are due-date advisories based on maintenance interval/date fields, not predictive failure models.
- The current schema does not capture sufficiently standardized failure modes, fault codes, condition measurements, parts lead times, or verified repair outcomes for reliable predictive analytics.
- No AI model, model lifecycle, calibrated confidence, feature store, or AI recommendation API is currently implemented.
- A future risk score must be advisory, evidence-backed, and human-reviewed; it is not a safety guarantee.

## 4. Data protection and safety

- Keep patient data and clinical records out of this product.
- Use named accounts and least privilege; avoid shared technician accounts.
- Protect backups and exports at rest and in transit.
- Define who can view, export, correct, and retain maintenance records.
- Preserve traceability for edits, status transitions, inventory adjustments, and AI recommendations.
- Require qualified biomedical engineering staff to review consequential maintenance actions.

## 5. Recommended delivery order

1. Harden deployment, TLS, secrets, rate limiting, account lifecycle, monitoring, and backup/restore.
2. Add schema migrations and evaluate PostgreSQL for multi-user deployment.
3. Improve validation, pagination, audit retention, and role/session test coverage.
4. Standardize maintenance data capture and equipment taxonomy before predictive analytics.
5. Introduce AI behind feature flags, initially in shadow/advisory mode, then validate against historical outcomes with biomedical engineering review.
6. Complete hospital security, privacy, operational, and applicable regulatory review before rollout.

## 6. Verification status

This is a source review. It does not claim that tests, load tests, penetration tests, or deployment checks have been executed by the author. The repository CI workflow added in this change will run Python compilation, the existing unittest suite, and JavaScript syntax validation on pushes and pull requests.
