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
