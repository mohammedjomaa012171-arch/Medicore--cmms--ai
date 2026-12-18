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

- Python 3.10 or later
- Install QR dependency with `python -m pip install -r requirements.txt`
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

## QR labels and hospital print station

The QR print workflow records the signed-in requester, linked asset, department, quantity, urgency, approval, print status, printer operator, and reprint count in the audit log. Administrators approve/reject requests and record printing; approved requests expose an SVG QR for the shared hospital print station. Set `CMMS_PUBLIC_BASE_URL` to the stable URL reachable by staff phones so printed QR labels open the matching asset-filtered application URL. For a LAN-only hospital, use the stable internal HTTPS address. Install dependencies before running the app. The QR code is generated locally by Segno and does not call an external QR service.

Recommended procurement baseline: industrial PET/polyester stock, permanent acrylic adhesive, resin thermal-transfer ribbon, and optional protective laminate. Validate the chosen label/ribbon/adhesive combination on the actual device surfaces against the hospital's cleaning agents, disinfectants, moisture, heat, and abrasion before bulk procurement. Printer model, label dimensions, and material must be confirmed with a local supplier and sample testing; no single label is guaranteed compatible with every disinfectant.

The print station is a shared Windows workstation with a compatible thermal-transfer label printer. Staff submit requests from phones/PCs; the station operator reviews the queue, prints approved SVG labels from the browser, then records the print completion in MediCore. A production station should use a fixed internal URL and HTTPS; the default local HTTP URL is for controlled testing only.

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
