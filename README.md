# MediCore Biomedical CMMS

A small, dependency-free starter application for hospital biomedical equipment maintenance. It provides an equipment register, preventive/corrective work orders, maintenance history, spare-parts stock, downtime summaries, four staff roles, Arabic/English UI direction switching, signed sessions, CSRF protection, audit events, and maintenance-only recommendations.

> **Safety boundary:** Recommendations only help staff identify preventive maintenance due dates. They do not assess patients, prescribe treatment, or make clinical decisions. Qualified hospital staff remain responsible for maintenance and clinical safety decisions. Do not enter patient data.

## Architecture

This MVP is deliberately a single-process service:

```text
Browser (static HTML/CSS/JS, English LTR / Arabic RTL)
                 │ same-origin JSON over HTTP
Python standard-library HTTP server (app.py)
   ├── Authentication: PBKDF2-SHA256 password hashes, HMAC-signed 8-hour cookie
   ├── Authorization: role-to-permission matrix enforced on each API route
   ├── Request integrity: pre-login and session CSRF tokens; restrictive headers
   ├── Maintenance domain: equipment, work orders, used parts, PM due advisories
   └── SQLite persistence: foreign keys, stock/work-order transactions, audit log
```

SQLite is appropriate for a local single-site demonstration and keeps setup simple. `app.py` owns HTTP/API and domain validation; `static/` is the bilingual presentation; `tests/` exercises the service over HTTP. The data model separates users, assets, work orders, parts, work-order part consumption, and append-only audit events. Stock deductions and work-order creation share one SQLite transaction so a failed part issue cannot leave a partial work order.

| Role | MVP access |
| --- | --- |
| Administrator | All registered routes; create users; read audit events |
| Biomedical engineer | Equipment, work orders, spare parts, reports, maintenance advisories |
| Technician | Read equipment/parts; create and update work orders; maintenance advisories |
| Department head | Read equipment, work orders, and reports |

This is a foundation, not a production deployment. It intentionally has no external AI model or network dependency. PM recommendations are transparent due-date rules and always marked advisory.

## Requirements

- Python 3.10 or later (no third-party packages)
- A stable random signing secret of at least 32 bytes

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

The tests cover password hashing, authentication and CSRF enforcement, role access, asset registration, inventory consumption and rollback, audit events, downtime reporting, and advisory-only PM recommendations. Tests use an isolated temporary database and an ephemeral HTTP port.

## API outline

All API responses are JSON. Mutating authenticated requests require `X-CSRF-Token` from `GET /api/session`.

| Method / route | Purpose |
| --- | --- |
| `GET /api/csrf`, `POST /api/login`, `POST /api/logout`, `GET /api/session` | Authentication/session lifecycle |
| `GET/POST /api/users` | Administrator lists users and creates accounts for the supported roles |
| `GET/POST /api/assets` | Equipment register |
| `GET/POST /api/work-orders`, `PATCH /api/work-orders/{id}` | PM/CM work tracking, history, completion and downtime |
| `GET/POST /api/parts`, `PATCH /api/parts/{id}` | Stock register and signed quantity adjustments |
| `GET /api/reports` | Work-order totals, completion totals, kind breakdown, and downtime by asset |
| `GET /api/recommendations` | PM due-date maintenance advisories only |
| `GET /api/audit` | Latest audit events (administrator only) |

To create a work order that consumes inventory, include `parts_used: [{"part_id": 1, "quantity": 1}]`; the browser form supports multiple selected parts. Part quantities cannot be negative. Completed work orders are final to preserve maintenance history; create a follow-up order for additional work. Asset and work-order creation are append-oriented in this starter; edits, retirement, attachments, notifications, scheduled job generation, and richer reporting are future work.

## Production follow-up

Before using this beyond a controlled prototype, add deployment-grade rate limiting and account recovery, stronger session lifecycle/rotation controls, TLS and operational secret management, backups and migrations, audit retention/immutability controls, richer authorization tests, monitoring, and a formal hospital security/privacy review. Confirm applicable regulatory and biomedical engineering requirements. This MVP is not certified clinical software.


## AI architecture and technical governance

The current release is a rule-based CMMS MVP; it does not yet include a predictive AI model or an external AI service. The proposed modular architecture, recommendation lifecycle, explainability requirements, additive data model, and future API boundaries are documented in [docs/MEDICORE_AI_ARCHITECTURE.md](docs/MEDICORE_AI_ARCHITECTURE.md). The source-review findings and production-readiness priorities are documented in [docs/TECHNICAL_AUDIT.md](docs/TECHNICAL_AUDIT.md).

AI capabilities are planned as maintenance-only decision support for biomedical engineering staff. Recommendations must include evidence and limitations, remain reviewable by authorized staff, and never make clinical decisions or replace professional judgment. Do not enter patient data.

## Development checks

The GitHub Actions workflow runs on pushes and pull requests. It compiles the Python application and tests, runs the unittest suite on Python 3.10, 3.11, and 3.12, and checks browser JavaScript syntax with Node.js 20.

Run the same checks locally:

```sh
python3 -m py_compile app.py tests/test_app.py
python3 -m unittest discover -s tests -v
node --check static/app.js
```

No existing runtime dependencies or API routes are changed by the architecture documentation and CI additions.


## Rule-based equipment risk indicators

The first advisory risk endpoint is available at `GET /api/ai/risk?asset_id={id}` for roles with `recommendations:read` permission. It combines the configured equipment risk level, preventive-maintenance overdue duration, and recorded corrective work orders/downtime from the preceding 365 days. The bilingual UI displays contributing factors and limitations for each active asset.

The 0–100 indicator is a transparent prioritization heuristic, **not** a probability of failure, safety certification, or predictive ML output. Missing maintenance dates/history are disclosed as limited data. A qualified biomedical engineer must verify equipment condition and decide the response. No autonomous maintenance or clinical action is performed.
