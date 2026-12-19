# Server-side authorization and department isolation

## Status
This branch adds database-backed department assignment and enforces department scoping in the HTTP handlers. It is an implementation milestone, not a production security certification.

## Enforcement model
- The signed session identifies the account; every authenticated request reloads the current role and department from the users table. Role/department values in browser input are never trusted.
- Administrators have cross-department access.
- Every non-administrator must have a non-empty department assignment. Unassigned accounts fail closed.
- Asset reads and writes are constrained to the assigned department.
- Work orders inherit their scope from the linked asset; list, create, and status-update handlers enforce that relationship.
- Parts have an owning department. Non-admin list and quantity-adjustment operations are scoped; consumption during work-order creation must use stock belonging to the asset's department.
- Reports and preventive-maintenance recommendations are restricted to assets in the user's department.
- User management and audit-log access remain administrator-only. Administrators can assign departments to existing accounts with `PATCH /api/users/{username}` and reassign legacy spare parts with `PATCH /api/parts/{id}` using a department field.
- Mutating requests continue to require the session CSRF token.

## API route and role matrix

The table describes the current server-side authorization in `app.py`. “Allowed” means the role passes the route permission gate; the record must still exist and be within that user's department. Every non-administrator account without a department assignment is denied before business logic is reached.

| Method and route | Authorization | Administrator | Biomedical engineer | Technician | Department head | Additional server-side scope |
|---|---|---:|---:|---:|---:|---|
| `GET /api/csrf` | Public pre-login | Public | Public | Public | Public | Issues short-lived pre-login CSRF token |
| `GET /api/session` | Valid authenticated session | Allow | Allow | Allow | Allow | Session must be active and not expired/revoked |
| `POST /api/login` | Public + pre-login CSRF | Public | Public | Public | Public | Requires matching pre-login CSRF cookie/header |
| `POST /api/logout` | Valid session + CSRF | Allow | Allow | Allow | Allow | Revokes current server-side session |
| `GET /api/assets` | `assets:read` | Allow | Allow | Allow | Allow | Non-admin: assigned department only |
| `POST /api/assets` | `assets:write` | Allow | Allow | Deny | Deny | Non-admin engineer can create only in assigned department |
| `GET /api/work-orders` | `work_orders:read` | Allow | Allow | Allow | Allow | Scope inherited from linked asset department |
| `POST /api/work-orders` | `work_orders:write` | Allow | Allow | Allow | Deny | Linked asset and consumed parts must be in scope |
| `PATCH /api/work-orders/{id}` | `work_orders:write` | Allow | Allow | Allow | Deny | Only in-scope order; completed orders are final |
| `GET /api/parts` | `parts:read` | Allow | Allow | Allow | Deny | Non-admin: assigned department only |
| `POST /api/parts` | `parts:write` | Allow | Allow | Deny | Deny | Stock creation |
| `PATCH /api/parts/{id}` | `parts:write` | Allow | Allow | Deny | Deny | Quantity adjustment; admin may assign department |
| `GET /api/reports` | `reports:read` | Allow | Allow | Deny | Allow | Non-admin: assigned department only |
| `GET /api/recommendations` | `recommendations:read` | Allow | Allow | Allow | Deny | Maintenance due-date advisories only |
| `GET /api/ai/risk` | `recommendations:read` | Allow | Allow | Allow | Deny | Explainable heuristic; not predictive ML or a failure probability |
| `GET /api/qr-requests` | `assets:read` | Allow | Allow | Allow | Allow | Non-admin: assigned department only |
| `POST /api/qr-requests` | `assets:read` | Allow | Allow | Allow | Allow | Active asset must belong to user's department |
| `GET /api/qr-requests/{id}/svg` | `assets:read` | Allow | Allow | Allow | Allow | Only approved/printing/printed requests in scope |
| `PATCH /api/qr-requests/{id}` | Administrator-only | Allow | Deny | Deny | Deny | Approval, reject, printing and print confirmation |
| `GET /api/users`, `POST /api/users` | Administrator-only | Allow | Deny | Deny | Deny | Account management |
| `PATCH /api/users/{username}` | Administrator-only | Allow | Deny | Deny | Deny | Role/department assignment |
| `GET /api/audit` | Administrator-only | Allow | Deny | Deny | Deny | Audit history |

Static UI files (`/`, `/app.js`, `/styles.css`) are public. All authenticated mutating routes require the session CSRF token. A UI-hidden button is not a security boundary; authorization is enforced in the server handler.

## Database migration
The startup initializer adds `users.department` and `parts.department` using additive SQLite ALTER TABLE operations when missing. Existing non-admin accounts receive an empty department and are deliberately denied API access until an administrator assigns them to a department. Existing parts also receive an empty department and must be assigned through the administrator-only parts PATCH route before use by department staff. Existing asset department values are preserved.

## Required validation before multi-department pilot
1. Run `python -m unittest discover -s tests -v` on Windows and confirm every test passes.
2. Run the GitHub Actions matrix for supported Python versions.
3. Verify every API route with administrator, biomedical engineer, technician, department head, unassigned account, and unauthenticated requests.
4. Verify cross-department IDOR attempts for assets, work orders, parts, reports, and recommendations return no foreign data (404/403 as appropriate).
5. Review legacy database migration against a copy of the hospital dataset and verify department assignments before enabling staff accounts.
6. Perform independent security review and test backups/restore before production.

## Important limitations
This milestone does not provide row-level security inside SQLite itself; access control is enforced by application SQL and route guards. Every new route and every new database query must use the same authorization boundary. The current application remains a single-hospital service; hospital/tenant isolation, rate limiting, password reset, session revocation, deployment hardening, and immutable audit retention remain separate release gates. Do not treat a passing unit-test suite as a penetration test or regulatory approval.
