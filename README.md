# MediCore Biomedical CMMS

A lightweight Python/SQLite hospital biomedical CMMS prototype. It provides equipment registration, preventive/corrective work orders, maintenance history, department-scoped spare-parts stock, QR label requests and SVG generation, explainable rule-based equipment risk indicators, four staff roles, Arabic/English UI direction switching, signed sessions, CSRF protection, audit events, and maintenance-only recommendations.

> **Safety boundary:** Recommendations only help staff identify preventive maintenance due dates. They do not assess patients, prescribe treatment, or make clinical decisions. Qualified hospital staff remain responsible for maintenance and clinical safety decisions. Do not enter patient data.

## Architecture

This MVP is deliberately a single-process service:

```text
Browser (static HTML/CSS/JS, English LTR / Arabic RTL)
                 │ same-origin JSON over HTTP
Python standard-library HTTP server (app.py)
   ├── Authentication: PBKDF2-SHA256 password hashes, HMAC-signed 8-hour cookie, server-revocable sessions
   ├── Authorization: role-to-permission matrix plus server-side department scoping on data queries
   ├── Request integrity: pre-login and session CSRF tokens; restrictive headers
   ├── Maintenance domain: equipment, work orders, used parts, PM due advisories
   └── SQLite persistence: foreign keys, stock/work-order transactions, audit log
```

SQLite is appropriate for a local single-site demonstration and keeps setup simple. `app.py` owns HTTP/API and domain validation; `static/` is the bilingual presentation; `tests/` exercises the service over HTTP. Additive database migrations are versioned using SQLite's `user_version` and applied at startup. The data model separates users, active sessions, assets, work orders, parts, work-order part consumption, and append-only audit events. Logging out revokes the active server-side session; stock deductions and work-order creation share one SQLite transaction so a failed part issue cannot leave a partial work order.

Back up the SQLite database before deploying an application update that may apply a migration. Existing signed-in users must sign in again after the server-session migration because older cookies are not registered as active sessions.

| Role | MVP access |
| --- | --- |
| Administrator | All registered routes; create users; read audit events |
| Biomedical engineer | Equipment, work orders, spare parts, reports, maintenance advisories |
| Technician | Read equipment/parts; create and update work orders; maintenance advisories |
| Department head | Read equipment, work orders, and reports |

This is a foundation, not a production deployment. It does not use a predictive ML model or an external AI service. PM recommendations are due-date rules; the risk endpoint is a transparent maintenance-prioritization heuristic, not a probability of failure. Both are advisory and require qualified biomedical-engineer review.

## Requirements

- Python 3.10 or later
- Dependencies pinned in `requirements.txt` (currently `segno` for QR SVG generation)
- A stable random signing secret of at least 32 bytes

## Run on Windows (PowerShell)

From the repository folder:

```powershell
python -m pip install -r requirements.txt
$env:CMMS_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(48))"
$env:CMMS_ADMIN_USERNAME = "admin"
$env:CMMS_ADMIN_PASSWORD = "replace-this-with-a-long-unique-password"
python app.py
```

Open http://127.0.0.1:8000. Keep the signing key and administrator password private. The database is created at `cmms.sqlite3` unless `CMMS_DATABASE` is set.

## Run locally

```sh
export CMMS_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
export CMMS_ADMIN_USERNAME="admin"
export CMMS_ADMIN_PASSWORD="replace-this-with-a-long-unique-password"
python3 app.py
```

Open <http://127.0.0.1:8000>. On the first run, the app creates `cmms.sqlite3` and bootstraps the administrator from the environment variables. Once a user exists, the bootstrap credentials are ignored. Set `CMMS_DATABASE=/path/to/cmms.sqlite3` to choose another database, `PORT=8080` to choose another port, and `CMMS_HOST=0.0.0.0` only when a controlled network listener is required. Store the signing secret and administrator password in a secrets manager outside local development; never commit them.

The default listener is loopback-only. For TLS-terminated deployments, set `CMMS_COOKIE_SECURE=1`, configure the listener behind a TLS reverse proxy, and restrict network access. Do not expose the development server directly to the internet; use an appropriate production server before deployment.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The tests cover password hashing, authentication and CSRF enforcement, role access, asset registration, inventory consumption and rollback, audit events, downtime reporting, advisory-only PM recommendations, and verified database backup/restore. Tests use isolated temporary databases and an ephemeral HTTP port.

## Database backup and restore

Use the standard-library utility in [docs/DATABASE_BACKUP_RESTORE.md](docs/DATABASE_BACKUP_RESTORE.md) to create a consistent backup or restore a validated backup. Stop the CMMS server before restoring. Existing target databases are never overwritten without an explicit confirmation, and a safety backup is created before replacement.

## API outline

All API responses are JSON. Mutating authenticated requests require `X-CSRF-Token` from `GET /api/session`.

| Method / route | Purpose |
| --- | --- |
| `GET /api/csrf`, `POST /api/login`, `POST /api/logout`, `GET /api/session` | Authentication/session lifecycle |
| `GET/POST /api/users`, `PATCH /api/users/{username}` | Administrator lists users, creates accounts, and assigns staff departments |
| `GET/POST /api/assets` | Equipment register |
| `GET/POST /api/work-orders`, `PATCH /api/work-orders/{id}` | PM/CM work tracking, history, completion and downtime |
| `GET/POST /api/parts`, `PATCH /api/parts/{id}` | Department-scoped stock register, signed quantity adjustments, and administrator department assignment |
| `GET /api/reports` | Work-order totals, completion totals, kind breakdown, and downtime by asset |
| `GET /api/recommendations` | Department-scoped PM due-date advisories |
| `GET /api/ai/risk?asset_id={id}` | Department-scoped, explainable rule-based risk indicator (not predictive ML) |
| `GET/POST /api/qr-requests` | Department-scoped QR print queue and new label requests |
| `PATCH /api/qr-requests/{id}` | Administrator approval, printing, rejection, and completion workflow |
| `GET /api/qr-requests/{id}/svg` | Generate printable QR SVG after approval |
| `GET /api/audit` | Latest audit events (administrator only) |

To create a work order that consumes inventory, include `parts_used: [{"part_id": 1, "quantity": 1}]`; the browser form supports multiple selected parts. Part quantities cannot be negative. Completed work orders are final to preserve maintenance history; create a follow-up order for additional work. Asset and work-order creation are append-oriented in this starter; edits, retirement, attachments, notifications, scheduled job generation, and richer reporting are future work.

## Production follow-up

Non-administrator accounts are restricted to their assigned department on equipment, work orders, parts, reports, and maintenance advisories. Existing accounts and legacy parts receive an empty department during migration and must be assigned by an administrator before use. This is application-layer enforcement over SQLite, not database-native row-level security. See `docs/SECURITY_DEPARTMENT_AUTHORIZATION.md` for the security model and release gates. Before using this beyond a controlled prototype, add deployment-grade rate limiting and account recovery, stronger session lifecycle/rotation controls, TLS and operational secret management, backups and migrations, audit retention/immutability controls, monitoring, and a formal hospital security/privacy review. Confirm applicable regulatory and biomedical engineering requirements. This MVP is not certified clinical software.


## System administrator workspace

The administrator account opens the bilingual System administrator overview. It reads live equipment, work-order, inventory, user, report, preventive-maintenance advisory, and audit data from the current installation. Access is restricted in the interface and the underlying administrator-only APIs remain protected by server-side authorization. This is an installation-level operational dashboard, not a GitHub ownership identity or a hospital-wide multi-site console.

## QR label request and print-station workflow

An authorized staff member requests labels for an active asset and specifies quantity and priority. The signed-in username, department, asset, request time, and status are stored. An administrator approves or rejects the request, then records printing completion; approved labels can be opened as SVG for printing. Requests and label access are scoped to the user's department. The target label stock is durable synthetic PET with a permanent adhesive and resin thermal-transfer printing; compatibility with the facility's actual disinfectants, heat, moisture, and abrasion must be validated before procurement.

The Equipment screen also provides an in-app QR/barcode lookup. On supported browsers and secure connections, the camera scanner uses the native `BarcodeDetector` API without downloading a third-party library. It accepts QR codes and common linear barcode formats exposed by the browser, then resolves the scanned asset tag through the existing department-scoped assets API. Manual lookup accepts either an asset tag or a QR URL containing `asset_tag` and remains available when camera scanning is unsupported. Camera access normally requires HTTPS on a hospital LAN (or localhost); browser permission and physical-device testing are required before pilot use.

## Explainable equipment-risk indicator

`GET /api/ai/risk?asset_id={id}` combines the configured equipment risk level, overdue preventive maintenance, and recorded corrective work/downtime history from the preceding year. It returns contributing factors, data limitations, and a 0–100 prioritization indicator. The score is not a calibrated probability of failure, not a safety certification, and not an ML prediction. An authorized biomedical engineer must review the evidence and decide the action.

## AI architecture and technical governance

The current release is a rule-based CMMS MVP; it does not yet include a predictive AI model or an external AI service. The proposed modular architecture, recommendation lifecycle, explainability requirements, additive data model, and future API boundaries are documented in [docs/MEDICORE_AI_ARCHITECTURE.md](docs/MEDICORE_AI_ARCHITECTURE.md). The source-review findings and production-readiness priorities are documented in [docs/TECHNICAL_AUDIT.md](docs/TECHNICAL_AUDIT.md).

AI capabilities are planned as maintenance-only decision support for biomedical engineering staff. Recommendations must include evidence and limitations, remain reviewable by authorized staff, and never make clinical decisions or replace professional judgment. Do not enter patient data.

## Development checks

The GitHub Actions workflow installs the pinned runtime dependency, compiles the Python application and tests, runs the unittest suite on Python 3.10, 3.11, and 3.12, and checks browser JavaScript syntax with Node.js 20.

Run the same checks locally:

```sh
python3 -m py_compile app.py tests/test_app.py
python3 -m unittest discover -s tests -v
node --check static/app.js
```

New QR and risk endpoints are implemented in the current prototype. This repository remains separate from the Libre-based `Medicore-meme` fork; the full Libre-native integration described in the design documents is not yet implemented here.


## Compliance and verification baseline

MediCore includes a compliance-by-design documentation baseline covering intended scope, legal review questions, privacy and security controls, software lifecycle, verification planning, and AI governance. These documents are planning and evidence registers, not certificates, legal opinions, or proof of approval by Sudanese authorities. Review applicable requirements with qualified local authorities before hospital deployment. See `docs/compliance/`.


## Paginated management lists

Equipment, work orders, spare parts, staff accounts, and audit events use bounded pagination (default 50, maximum 100 records per page). Responses include `pagination.limit`, `pagination.offset`, `pagination.total`, and `pagination.has_more`; the browser provides previous/next navigation. Administrator overview loads all relevant pages when calculating exact counts and staff role distribution.
