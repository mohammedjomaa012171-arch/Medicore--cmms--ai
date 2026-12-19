#!/usr/bin/env python3
"""Small, dependency-free biomedical CMMS for a single hospital team."""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse


ROOT = Path(__file__).resolve().parent
SESSION_COOKIE = "cmms_session"
CSRF_COOKIE = "cmms_preflight"
SESSION_SECONDS = 8 * 60 * 60
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 100
MAX_PAGE_OFFSET = 1_000_000
PASSWORD_ITERATIONS = 600_000
ROLES = ("administrator", "biomedical_engineer", "technician", "department_head")
PERMISSIONS = {
    "administrator": {"*"},
    "biomedical_engineer": {"assets:read", "assets:write", "work_orders:read", "work_orders:write", "parts:read", "parts:write", "reports:read", "recommendations:read"},
    "technician": {"assets:read", "work_orders:read", "work_orders:write", "parts:read", "recommendations:read"},
    "department_head": {"assets:read", "work_orders:read", "reports:read"},
}


class AuthenticationError(PermissionError):
    """Authentication failed even if a signed but revoked cookie is present."""


MIGRATIONS = (
    (1, """
        CREATE TABLE IF NOT EXISTS sessions (
            session_hash TEXT PRIMARY KEY,
            username TEXT NOT NULL REFERENCES users(username) ON DELETE CASCADE,
            expires_at INTEGER NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at);
    """),
)


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('administrator','biomedical_engineer','technician','department_head')),
    department TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY,
    asset_tag TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    manufacturer TEXT NOT NULL DEFAULT '',
    model TEXT NOT NULL DEFAULT '',
    serial_number TEXT NOT NULL DEFAULT '',
    department TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    risk_level TEXT NOT NULL CHECK (risk_level IN ('low','medium','high')),
    last_maintenance_date TEXT,
    pm_interval_days INTEGER NOT NULL CHECK (pm_interval_days > 0),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS work_orders (
    id INTEGER PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    kind TEXT NOT NULL CHECK (kind IN ('preventive','corrective')),
    priority TEXT NOT NULL CHECK (priority IN ('low','medium','high','urgent')),
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','in_progress','completed','cancelled')),
    downtime_minutes INTEGER NOT NULL DEFAULT 0 CHECK (downtime_minutes >= 0),
    created_by TEXT NOT NULL REFERENCES users(username),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT
);
CREATE TABLE IF NOT EXISTS parts (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    quantity_on_hand INTEGER NOT NULL CHECK (quantity_on_hand >= 0),
    minimum_quantity INTEGER NOT NULL DEFAULT 0 CHECK (minimum_quantity >= 0),
    unit TEXT NOT NULL DEFAULT 'piece',
    department TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS work_order_parts (
    work_order_id INTEGER NOT NULL REFERENCES work_orders(id),
    part_id INTEGER NOT NULL REFERENCES parts(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (work_order_id, part_id)
);
CREATE TABLE IF NOT EXISTS qr_print_requests (
    id INTEGER PRIMARY KEY,
    asset_id INTEGER NOT NULL REFERENCES assets(id),
    requester TEXT NOT NULL REFERENCES users(username),
    department TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 100),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','printing','printed','rejected')),
    priority TEXT NOT NULL DEFAULT 'normal' CHECK (priority IN ('normal','urgent')),
    print_station TEXT NOT NULL DEFAULT 'Hospital Biomedical Print Station',
    label_material TEXT NOT NULL DEFAULT 'PET polyester, permanent acrylic adhesive',
    cleaning_compatibility TEXT NOT NULL DEFAULT 'Validate against hospital disinfectants before deployment',
    approved_by TEXT REFERENCES users(username),
    printed_by TEXT REFERENCES users(username),
    printed_at TEXT,
    reprint_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    actor TEXT,
    action TEXT NOT NULL,
    entity TEXT NOT NULL,
    entity_id TEXT,
    detail TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ClosingConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def connect_db(path: str) -> sqlite3.Connection:
    db = sqlite3.connect(path, factory=ClosingConnection)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize_database(path: str) -> None:
    with connect_db(path) as db:
        db.executescript(SCHEMA)
        user_columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
        if "department" not in user_columns:
            db.execute("ALTER TABLE users ADD COLUMN department TEXT NOT NULL DEFAULT ''")
        part_columns = {row["name"] for row in db.execute("PRAGMA table_info(parts)")}
        if "department" not in part_columns:
            db.execute("ALTER TABLE parts ADD COLUMN department TEXT NOT NULL DEFAULT ''")
        current_version = db.execute("PRAGMA user_version").fetchone()[0]
        for version, migration in MIGRATIONS:
            if version <= current_version:
                continue
            db.executescript("BEGIN IMMEDIATE;\n" + migration + f"\nPRAGMA user_version = {version};\nCOMMIT;")
            current_version = version


def parse_pagination(query: dict[str, list[str]]) -> tuple[int, int]:
    try:
        limit = int(query.get("limit", [str(DEFAULT_PAGE_SIZE)])[0])
        offset = int(query.get("offset", ["0"])[0])
    except (TypeError, ValueError, IndexError):
        raise ValueError("limit and offset must be integers") from None
    if limit < 1 or limit > MAX_PAGE_SIZE:
        raise ValueError(f"limit must be between 1 and {MAX_PAGE_SIZE}")
    if offset < 0:
        raise ValueError("offset must be zero or greater")
    if offset > MAX_PAGE_OFFSET:
        raise ValueError(f"offset must not exceed {MAX_PAGE_OFFSET}")
    return limit, offset


def pagination_metadata(limit: int, offset: int, total: int) -> dict[str, int | bool]:
    return {"limit": limit, "offset": offset, "total": total, "has_more": offset + limit < total}


def hash_session_id(session_id: str) -> str:
    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt, digest = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        calculated = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(calculated.hex(), digest)
    except (ValueError, TypeError):
        return False


def add_audit(db: sqlite3.Connection, actor: str | None, action: str, entity: str, entity_id: object = None, detail: dict | None = None) -> None:
    db.execute(
        "INSERT INTO audit_log(actor, action, entity, entity_id, detail, created_at) VALUES (?,?,?,?,?,?)",
        (actor, action, entity, str(entity_id) if entity_id is not None else None, json.dumps(detail or {}, separators=(",", ":")), utc_now()),
    )


def assess_equipment_risk(db: sqlite3.Connection, asset: sqlite3.Row, today: date | None = None) -> dict:
    """Return an explainable maintenance-risk indicator, never a failure probability."""
    today = today or date.today()
    score = {"low": 10, "medium": 20, "high": 30}[asset["risk_level"]]
    factors = [{"code": "asset_criticality", "weight": score,
                "detail": f"Configured equipment risk level: {asset['risk_level']}"}]
    missing = []
    last_maintenance = None
    if asset["last_maintenance_date"]:
        try:
            last_maintenance = date.fromisoformat(asset["last_maintenance_date"])
        except ValueError:
            missing.append("last_maintenance_date_invalid")
    else:
        missing.append("last_maintenance_date")
    if last_maintenance:
        due_date = last_maintenance + timedelta(days=asset["pm_interval_days"])
        overdue_days = max(0, (today - due_date).days)
        if overdue_days:
            points = min(30, max(5, overdue_days // 10))
            score += points
            factors.append({"code": "pm_overdue", "weight": points,
                            "detail": f"Preventive maintenance is {overdue_days} day(s) overdue."})
    window_start = (today - timedelta(days=365)).isoformat()
    history = db.execute(
        """SELECT SUM(CASE WHEN kind='corrective' THEN 1 ELSE 0 END) AS corrective_count,
                  COALESCE(SUM(downtime_minutes), 0) AS downtime_minutes, COUNT(*) AS order_count
           FROM work_orders WHERE asset_id=? AND date(created_at) >= ? AND status != 'cancelled'""",
        (asset["id"], window_start),
    ).fetchone()
    corrective_count = int(history["corrective_count"] or 0)
    downtime_minutes = int(history["downtime_minutes"] or 0)
    if history["order_count"] == 0:
        missing.append("maintenance_history")
    if corrective_count:
        points = min(25, corrective_count * 8)
        score += points
        factors.append({"code": "corrective_history", "weight": points,
                        "detail": f"{corrective_count} corrective work order(s) recorded in the last 365 days."})
    if downtime_minutes:
        points = min(15, downtime_minutes // 60)
        if points:
            score += points
            factors.append({"code": "recorded_downtime", "weight": points,
                            "detail": f"{downtime_minutes} minute(s) of recorded downtime in the last 365 days."})
    score = min(100, score)
    return {
        "asset_id": asset["id"], "asset_tag": asset["asset_tag"], "name": asset["name"],
        "indicator_score": score, "risk_band": "high" if score >= 65 else "medium" if score >= 35 else "low",
        "method_type": "transparent_rule_based_heuristic",
        "data_sufficiency": "limited" if missing else "maintenance_history_available",
        "missing_data": missing, "factors": factors, "window_days": 365,
        "is_failure_probability": False, "advisory_only": True,
        "limitations": [
            "This score is a prioritization indicator, not a probability of failure.",
            "It is based only on recorded CMMS fields and may be incomplete.",
            "A qualified biomedical engineer must verify equipment condition and decide the action.",
        ],
    }




def create_server(db_path: str, secret_key: bytes, cookie_secure: bool = False, host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        server_version = "MediCoreCMMS/0.1"
        sys_version = ""

        def log_message(self, fmt: str, *args: object) -> None:
            print(f"{self.address_string()} - {fmt % args}", file=sys.stderr)

        def send_json(self, status: int, payload: dict, cookies: list[str] | None = None) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_security_headers()
            for cookie in cookies or []:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(body)

        def send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Permissions-Policy", "camera=(self), microphone=()")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")

        def read_json(self) -> dict:
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Content-Type must be application/json")
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 1_000_000:
                raise ValueError("Request body must be between 1 byte and 1 MB")
            value = json.loads(self.rfile.read(length))
            if not isinstance(value, dict):
                raise ValueError("JSON body must be an object")
            return value

        def cookies(self) -> SimpleCookie:
            jar = SimpleCookie()
            jar.load(self.headers.get("Cookie", ""))
            return jar

        def encode_session(self, payload: dict) -> str:
            data = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).rstrip(b"=")
            signature = hmac.new(secret_key, data, hashlib.sha256).digest()
            return data.decode() + "." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode()

        def decode_session(self) -> dict | None:
            token = self.cookies().get(SESSION_COOKIE)
            if not token:
                return None
            try:
                encoded, signed = token.value.split(".", 1)
                expected = hmac.new(secret_key, encoded.encode(), hashlib.sha256).digest()
                supplied = base64.urlsafe_b64decode(signed + "=" * (-len(signed) % 4))
                if not hmac.compare_digest(expected, supplied):
                    return None
                payload = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
                if payload["expires"] < int(datetime.now(timezone.utc).timestamp()):
                    return None
                return payload
            except (ValueError, KeyError, TypeError, json.JSONDecodeError):
                return None

        def set_cookie(self, name: str, value: str, max_age: int, http_only: bool) -> str:
            cookie = f"{name}={value}; Path=/; Max-Age={max_age}; SameSite=Strict"
            if http_only:
                cookie += "; HttpOnly"
            if cookie_secure:
                cookie += "; Secure"
            return cookie

        def require_session(self, permission: str | None = None) -> tuple[dict, sqlite3.Row]:
            session = self.decode_session()
            session_id = session.get("session_id") if session else None
            if not session or not isinstance(session_id, str):
                raise AuthenticationError("Authentication required")
            with connect_db(db_path) as db:
                user = db.execute(
                    """SELECT u.username, u.role, u.department
                       FROM users u JOIN sessions s ON s.username = u.username
                       WHERE u.username = ? AND s.session_hash = ? AND s.expires_at > ?""",
                    (session["username"], hash_session_id(session_id), int(datetime.now(timezone.utc).timestamp())),
                ).fetchone()
            if not user:
                raise AuthenticationError("Authentication required")
            if permission:
                granted = PERMISSIONS[user["role"]]
                if "*" not in granted and permission not in granted:
                    raise PermissionError("Insufficient role permissions")
            if user["role"] != "administrator" and not user["department"].strip():
                raise PermissionError("Account is not assigned to a department")
            if self.command not in ("GET", "HEAD"):
                if not hmac.compare_digest(self.headers.get("X-CSRF-Token", ""), session.get("csrf", "")):
                    raise PermissionError("Invalid CSRF token")
            return session, user

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/api/csrf":
                token = secrets.token_urlsafe(32)
                self.send_json(200, {"csrf_token": token}, [self.set_cookie(CSRF_COOKIE, token, 300, True)])
                return
            if path == "/":
                self.send_file(ROOT / "static" / "index.html", "text/html; charset=utf-8")
                return
            if path in ("/app.js", "/styles.css"):
                content_type = "text/javascript; charset=utf-8" if path.endswith(".js") else "text/css; charset=utf-8"
                self.send_file(ROOT / "static" / path.lstrip("/"), content_type)
                return
            try:
                if path == "/api/session":
                    session, user = self.require_session()
                    self.send_json(200, {"username": user["username"], "role": user["role"], "department": user["department"], "csrf_token": session["csrf"]})
                elif path == "/api/assets":
                    _, user = self.require_session("assets:read")
                    query = parse_qs(urlparse(self.path).query)
                    limit, offset = parse_pagination(query)
                    filters: list[str] = []
                    params: list[object] = []
                    if user["role"] != "administrator":
                        filters.append("department=?")
                        params.append(user["department"])
                    if query.get("active") == ["true"]:
                        filters.append("active=1")
                    where = " WHERE " + " AND ".join(filters) if filters else ""
                    with connect_db(db_path) as db:
                        total = db.execute(f"SELECT COUNT(*) FROM assets{where}", params).fetchone()[0]
                        active_where = " WHERE active=1" if not params else " WHERE department=? AND active=1"
                        active_params = [] if not params else [user["department"]]
                        active_total = db.execute(f"SELECT COUNT(*) FROM assets{active_where}", active_params).fetchone()[0]
                        rows = db.execute(
                            f"SELECT * FROM assets{where} ORDER BY asset_tag LIMIT ? OFFSET ?",
                            [*params, limit, offset],
                        ).fetchall()
                    self.send_json(200, {
                        "assets": [dict(row) for row in rows],
                        "active_total": active_total,
                        "pagination": pagination_metadata(limit, offset, total),
                    })
                elif path == "/api/work-orders":
                    _, user = self.require_session("work_orders:read")
                    query = parse_qs(urlparse(self.path).query)
                    limit, offset = parse_pagination(query)
                    filters: list[str] = []
                    params: list[object] = []
                    if user["role"] != "administrator":
                        filters.append("a.department=?")
                        params.append(user["department"])
                    if query.get("asset_id"):
                        filters.append("w.asset_id=?")
                        params.append(query["asset_id"][0])
                    where = " WHERE " + " AND ".join(filters) if filters else ""
                    base_sql = " FROM work_orders w JOIN assets a ON a.id=w.asset_id"
                    with connect_db(db_path) as db:
                        total = db.execute("SELECT COUNT(*)" + base_sql + where, params).fetchone()[0]
                        open_total = db.execute(
                            "SELECT COUNT(*)" + base_sql + where + (" AND " if where else " WHERE ") + "w.status IN ('open','in_progress')",
                            params,
                        ).fetchone()[0]
                        rows = db.execute(
                            "SELECT w.*, a.asset_tag, a.name AS asset_name" + base_sql + where +
                            " ORDER BY w.created_at DESC, w.id DESC LIMIT ? OFFSET ?",
                            [*params, limit, offset],
                        ).fetchall()
                        order_ids = [row["id"] for row in rows]
                        if order_ids:
                            placeholders = ",".join("?" for _ in order_ids)
                            parts = db.execute(
                                f"""SELECT wp.work_order_id, p.sku, p.name, wp.quantity
                                    FROM work_order_parts wp JOIN parts p ON p.id=wp.part_id
                                    JOIN work_orders w ON w.id=wp.work_order_id
                                    JOIN assets a ON a.id=w.asset_id
                                    WHERE wp.work_order_id IN ({placeholders}) AND p.department=a.department""",
                                order_ids,
                            ).fetchall()
                        else:
                            parts = []
                    by_order: dict[int, list[dict]] = {}
                    for part in parts:
                        by_order.setdefault(part["work_order_id"], []).append({"sku": part["sku"], "name": part["name"], "quantity": part["quantity"]})
                    orders = [dict(row) | {"parts_used": by_order.get(row["id"], [])} for row in rows]
                    self.send_json(200, {
                        "work_orders": orders,
                        "open_total": open_total,
                        "pagination": pagination_metadata(limit, offset, total),
                    })
                elif path == "/api/parts":
                    _, user = self.require_session("parts:read")
                    query = parse_qs(urlparse(self.path).query)
                    limit, offset = parse_pagination(query)
                    where = "" if user["role"] == "administrator" else " WHERE department=?"
                    params = [] if user["role"] == "administrator" else [user["department"]]
                    with connect_db(db_path) as db:
                        total = db.execute(f"SELECT COUNT(*) FROM parts{where}", params).fetchone()[0]
                        low_stock_total = db.execute(
                            f"SELECT COUNT(*) FROM parts{where}{' AND ' if where else ' WHERE '}quantity_on_hand<=minimum_quantity",
                            params,
                        ).fetchone()[0]
                        rows = db.execute(
                            f"SELECT * FROM parts{where} ORDER BY name, id LIMIT ? OFFSET ?",
                            [*params, limit, offset],
                        ).fetchall()
                    self.send_json(200, {
                        "parts": [dict(row) for row in rows],
                        "low_stock_total": low_stock_total,
                        "pagination": pagination_metadata(limit, offset, total),
                    })
                elif path == "/api/reports":
                    _, user = self.require_session("reports:read")
                    with connect_db(db_path) as db:
                        where = "" if user["role"] == "administrator" else " WHERE a.department=?"
                        params = () if user["role"] == "administrator" else (user["department"],)
                        summary = db.execute(
                            """SELECT COUNT(*) AS work_orders,
                               COALESCE(SUM(CASE WHEN w.status='completed' THEN 1 ELSE 0 END),0) AS completed,
                               COALESCE(SUM(w.downtime_minutes),0) AS downtime_minutes
                               FROM work_orders w JOIN assets a ON a.id=w.asset_id""" + where, params
                        ).fetchone()
                        by_kind = db.execute(
                            "SELECT w.kind, COUNT(*) AS count FROM work_orders w JOIN assets a ON a.id=w.asset_id" + where + " GROUP BY w.kind", params
                        ).fetchall()
                        by_asset = db.execute(
                            """SELECT a.asset_tag, a.name, COUNT(w.id) AS work_orders,
                               COALESCE(SUM(w.downtime_minutes),0) AS downtime_minutes
                               FROM assets a LEFT JOIN work_orders w ON w.asset_id=a.id""" +
                               ("" if user["role"] == "administrator" else " WHERE a.department=?") +
                               " GROUP BY a.id ORDER BY downtime_minutes DESC, a.asset_tag", params
                        ).fetchall()
                    self.send_json(200, {
                        "summary": dict(summary),
                        "by_kind": {row["kind"]: row["count"] for row in by_kind},
                        "by_asset": [dict(row) for row in by_asset],
                    })
                elif path == "/api/recommendations":
                    _, user = self.require_session("recommendations:read")
                    today = date.today()
                    with connect_db(db_path) as db:
                        if user["role"] == "administrator":
                            assets = db.execute("SELECT * FROM assets WHERE active=1 ORDER BY asset_tag").fetchall()
                        else:
                            assets = db.execute("SELECT * FROM assets WHERE active=1 AND department=? ORDER BY asset_tag", (user["department"],)).fetchall()
                    items = []
                    for asset in assets:
                        last = date.fromisoformat(asset["last_maintenance_date"]) if asset["last_maintenance_date"] else None
                        due = (last + timedelta(days=asset["pm_interval_days"])) if last else today
                        if due <= today:
                            items.append({
                                "asset_id": asset["id"],
                                "asset_tag": asset["asset_tag"],
                                "name": asset["name"],
                                "due_date": due.isoformat(),
                                "status": "overdue" if due < today else "due",
                                "recommendation": "Review the preventive-maintenance checklist and schedule a qualified technician.",
                                "advisory_only": True,
                            })
                    self.send_json(200, {"recommendations": items, "scope": "maintenance scheduling only; not a clinical decision"})
                elif path == "/api/qr-requests":
                    _, user = self.require_session("assets:read")
                    with connect_db(db_path) as db:
                        if user["role"] == "administrator":
                            rows = db.execute(
                                """SELECT q.*, a.asset_tag, a.name AS asset_name
                                   FROM qr_print_requests q JOIN assets a ON a.id=q.asset_id
                                   ORDER BY CASE q.status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 WHEN 'printing' THEN 2 ELSE 3 END, q.created_at DESC
                                   LIMIT 200"""
                            ).fetchall()
                        else:
                            rows = db.execute(
                                """SELECT q.*, a.asset_tag, a.name AS asset_name
                                   FROM qr_print_requests q JOIN assets a ON a.id=q.asset_id
                                   WHERE q.department=? AND a.department=?
                                   ORDER BY CASE q.status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 WHEN 'printing' THEN 2 ELSE 3 END, q.created_at DESC
                                   LIMIT 200""",
                                (user["department"], user["department"]),
                            ).fetchall()
                    self.send_json(200, {"requests": [dict(row) for row in rows], "print_station": "Hospital Biomedical Print Station"})
                elif path.startswith("/api/qr-requests/") and path.endswith("/svg"):
                    _, user = self.require_session("assets:read")
                    request_id = int(path.split("/")[-2])
                    with connect_db(db_path) as db:
                        if user["role"] == "administrator":
                            row = db.execute(
                                """SELECT q.id, a.asset_tag, a.name FROM qr_print_requests q
                                   JOIN assets a ON a.id=q.asset_id
                                   WHERE q.id=? AND q.status IN ('approved','printing','printed')""",
                                (request_id,),
                            ).fetchone()
                        else:
                            row = db.execute(
                                """SELECT q.id, a.asset_tag, a.name FROM qr_print_requests q
                                   JOIN assets a ON a.id=q.asset_id
                                   WHERE q.id=? AND q.department=? AND a.department=?
                                     AND q.status IN ('approved','printing','printed')""",
                                (request_id, user["department"], user["department"]),
                            ).fetchone()
                    if not row:
                        raise LookupError("Approved QR print request not found")
                    try:
                        import segno
                    except ImportError:
                        raise ValueError("QR generation dependency missing. Install requirements.txt first.")
                    base_url = os.environ.get("CMMS_PUBLIC_BASE_URL", "").rstrip("/")
                    if not base_url:
                        base_url = f"http://{self.headers.get('Host', 'localhost')}"
                    target = f"{base_url}/?asset_tag={quote(str(row['asset_tag']), safe='')}"
                    qr = segno.make(target, error="m")
                    output = io.BytesIO()
                    qr.save(output, kind="svg", scale=6, border=2, dark="#102A3A", light="#FFFFFF")
                    body = output.getvalue()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_security_headers()
                    self.end_headers()
                    self.wfile.write(body)
                elif path == "/api/ai/risk":
                    _, user = self.require_session("recommendations:read")
                    query = parse_qs(urlparse(self.path).query)
                    try:
                        asset_id = int(query.get("asset_id", [""])[0])
                        if asset_id < 1:
                            raise ValueError
                    except ValueError:
                        raise ValueError("A positive asset_id is required")
                    with connect_db(db_path) as db:
                        if user["role"] == "administrator":
                            asset = db.execute("SELECT * FROM assets WHERE id=?", (asset_id,)).fetchone()
                        else:
                            asset = db.execute(
                                "SELECT * FROM assets WHERE id=? AND department=?",
                                (asset_id, user["department"]),
                            ).fetchone()
                        if asset is None:
                            self.send_json(404, {"error": "Equipment not found"})
                            return
                        assessment = assess_equipment_risk(db, asset)
                    self.send_json(200, {
                        "assessment": assessment,
                        "scope": "maintenance prioritization only; not a clinical or safety certification",
                    })
                elif path == "/api/audit":
                    _, user = self.require_session()
                    if user["role"] != "administrator":
                        raise PermissionError("Insufficient role permissions")
                    query = parse_qs(urlparse(self.path).query)
                    limit, offset = parse_pagination(query)
                    with connect_db(db_path) as db:
                        total = db.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
                        rows = db.execute(
                            "SELECT id, actor, action, entity, entity_id, detail, created_at FROM audit_log ORDER BY id DESC LIMIT ? OFFSET ?",
                            (limit, offset),
                        ).fetchall()
                    self.send_json(200, {"events": [dict(row) for row in rows], "pagination": pagination_metadata(limit, offset, total)})
                elif path == "/api/users":
                    _, user = self.require_session()
                    if user["role"] != "administrator":
                        raise PermissionError("Only administrators can list users")
                    query = parse_qs(urlparse(self.path).query)
                    limit, offset = parse_pagination(query)
                    with connect_db(db_path) as db:
                        total = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                        rows = db.execute(
                            "SELECT username, role, department, created_at FROM users ORDER BY username LIMIT ? OFFSET ?",
                            (limit, offset),
                        ).fetchall()
                    self.send_json(200, {"users": [dict(row) for row in rows], "pagination": pagination_metadata(limit, offset, total)})
                else:
                    self.send_json(404, {"error": "Not found"})
            except Exception as error:
                self.handle_error(error)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                if path == "/api/login":
                    body = self.read_json()
                    cookie = self.cookies().get(CSRF_COOKIE)
                    supplied = self.headers.get("X-CSRF-Token", "")
                    if not cookie or not hmac.compare_digest(cookie.value, supplied):
                        raise PermissionError("Invalid CSRF token")
                    username_value = body.get("username", "")
                    password_value = body.get("password", "")
                    if not isinstance(username_value, str) or not isinstance(password_value, str):
                        raise ValueError("Username and password must be text")
                    username = username_value.strip()
                    password = password_value
                    if not username or len(username) > 80 or len(password) > 256:
                        raise ValueError("Invalid username or password length")
                    with connect_db(db_path) as db:
                        user = db.execute("SELECT username, role, department, password_hash FROM users WHERE username=?", (username,)).fetchone()
                        if not user or not verify_password(password, user["password_hash"]):
                            add_audit(db, username or None, "login_failed", "authentication")
                            self.send_json(401, {"error": "Invalid username or password"})
                            return
                        csrf = secrets.token_urlsafe(32)
                        session_id = secrets.token_urlsafe(32)
                        expires_at = int(datetime.now(timezone.utc).timestamp()) + SESSION_SECONDS
                        session = self.encode_session({
                            "username": user["username"], "session_id": session_id,
                            "csrf": csrf, "expires": expires_at,
                        })
                        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (int(datetime.now(timezone.utc).timestamp()),))
                        db.execute(
                            "INSERT INTO sessions(session_hash, username, expires_at, created_at) VALUES (?,?,?,?)",
                            (hash_session_id(session_id), user["username"], expires_at, utc_now()),
                        )
                        add_audit(db, user["username"], "login", "authentication")
                    expires = self.set_cookie(SESSION_COOKIE, session, SESSION_SECONDS, True)
                    clear_preflight = self.set_cookie(CSRF_COOKIE, "", 0, True)
                    self.send_json(200, {"username": user["username"], "role": user["role"], "department": user["department"], "csrf_token": csrf}, [expires, clear_preflight])
                elif path == "/api/logout":
                    session, user = self.require_session()
                    with connect_db(db_path) as db:
                        db.execute("DELETE FROM sessions WHERE session_hash = ?", (hash_session_id(session["session_id"]),))
                        add_audit(db, user["username"], "logout", "authentication")
                    self.send_json(200, {"ok": True}, [self.set_cookie(SESSION_COOKIE, "", 0, True)])
                elif path == "/api/users":
                    _, user = self.require_session()
                    if user["role"] != "administrator":
                        raise PermissionError("Only administrators can manage users")
                    body = self.read_json()
                    username = self.required_text(body, "username", 80)
                    password = body.get("password")
                    if not isinstance(password, str) or not password or len(password) > 256:
                        raise ValueError("password is required and must be at most 256 characters")
                    role = body.get("role")
                    department = self.required_text(body, "department", 120) if role != "administrator" else (self.optional_text(body, "department", 120) or "*")
                    if len(password) < 12:
                        raise ValueError("Password must contain at least 12 characters")
                    if role not in ROLES:
                        raise ValueError("Invalid role")
                    with connect_db(db_path) as db:
                        db.execute(
                            "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                            (username, hash_password(password), role, department, utc_now()),
                        )
                        add_audit(db, user["username"], "create", "user", username, {"role": role})
                    self.send_json(201, {"username": username, "role": role, "department": department})
                elif path == "/api/qr-requests":
                    _, user = self.require_session("assets:read")
                    body = self.read_json()
                    asset_id = self.integer(body, "asset_id", minimum=1)
                    quantity = self.integer(body, "quantity", minimum=1)
                    if quantity > 100:
                        raise ValueError("quantity cannot exceed 100")
                    priority = body.get("priority", "normal")
                    if priority not in ("normal", "urgent"):
                        raise ValueError("Invalid print priority")
                    with connect_db(db_path) as db:
                        asset = db.execute(
                            "SELECT id, department, asset_tag FROM assets WHERE id=? AND active=1",
                            (asset_id,),
                        ).fetchone()
                        if not asset or (
                            user["role"] != "administrator"
                            and asset["department"] != user["department"]
                        ):
                            raise LookupError("Active asset not found in your department")
                        now = utc_now()
                        cursor = db.execute(
                            """INSERT INTO qr_print_requests
                               (asset_id,requester,department,quantity,priority,created_at,updated_at)
                               VALUES (?,?,?,?,?,?,?)""",
                            (asset_id, user["username"], asset["department"], quantity, priority, now, now),
                        )
                        request_id = cursor.lastrowid
                        add_audit(
                            db, user["username"], "request_print", "qr_print_request", request_id,
                            {"asset_tag": asset["asset_tag"], "quantity": quantity, "department": asset["department"]},
                        )
                    self.send_json(201, {"id": request_id, "status": "pending", "requester": user["username"]})
                elif path == "/api/assets":
                    _, user = self.require_session("assets:write")
                    body = self.read_json()
                    asset_tag = self.required_text(body, "asset_tag", 64)
                    name = self.required_text(body, "name", 160)
                    category = self.required_text(body, "category", 100)
                    requested_department = self.required_text(body, "department", 120)
                    department = requested_department if user["role"] == "administrator" else user["department"]
                    if user["role"] != "administrator" and requested_department != department:
                        raise PermissionError("Cannot create equipment outside your assigned department")
                    risk = body.get("risk_level", "medium")
                    interval = self.integer(body, "pm_interval_days", minimum=1)
                    if risk not in ("low", "medium", "high"):
                        raise ValueError("risk_level must be low, medium, or high")
                    last_date = body.get("last_maintenance_date") or None
                    if last_date:
                        if not isinstance(last_date, str):
                            raise ValueError("last_maintenance_date must be an ISO date")
                        date.fromisoformat(last_date)
                    with connect_db(db_path) as db:
                        cursor = db.execute(
                            """INSERT INTO assets(asset_tag,name,category,manufacturer,model,serial_number,department,location,risk_level,last_maintenance_date,pm_interval_days,created_at)
                            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (
                                asset_tag, name, category,
                                self.optional_text(body, "manufacturer", 160),
                                self.optional_text(body, "model", 120),
                                self.optional_text(body, "serial_number", 120),
                                department,
                                self.optional_text(body, "location", 160),
                                risk, last_date, interval, utc_now(),
                            ),
                        )
                        asset_id = cursor.lastrowid
                        add_audit(db, user["username"], "create", "asset", asset_id, {"asset_tag": asset_tag})
                    self.send_json(201, {"id": asset_id, "asset_tag": asset_tag})
                elif path == "/api/work-orders":
                    _, user = self.require_session("work_orders:write")
                    body = self.read_json()
                    asset_id = self.integer(body, "asset_id", minimum=1)
                    kind = body.get("kind")
                    priority = body.get("priority", "medium")
                    if kind not in ("preventive", "corrective"):
                        raise ValueError("kind must be preventive or corrective")
                    if priority not in ("low", "medium", "high", "urgent"):
                        raise ValueError("Invalid priority")
                    description = self.required_text(body, "description", 2000)
                    used_parts = body.get("parts_used", [])
                    if not isinstance(used_parts, list):
                        raise ValueError("parts_used must be a list")
                    with connect_db(db_path) as db:
                        asset = db.execute("SELECT id, department FROM assets WHERE id=? AND active=1", (asset_id,)).fetchone()
                        if not asset or (user["role"] != "administrator" and asset["department"] != user["department"]):
                            raise LookupError("Active asset not found in your department")
                        now = utc_now()
                        cursor = db.execute(
                            "INSERT INTO work_orders(asset_id,kind,priority,description,created_by,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
                            (asset_id, kind, priority, description, user["username"], now, now),
                        )
                        order_id = cursor.lastrowid
                        for item in used_parts:
                            if not isinstance(item, dict):
                                raise ValueError("Each parts_used item must be an object")
                            part_id = item.get("part_id")
                            quantity = item.get("quantity")
                            if (
                                isinstance(part_id, bool) or not isinstance(part_id, int)
                                or isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1
                            ):
                                raise ValueError("Each part requires integer part_id and positive quantity")
                            updated = db.execute("UPDATE parts SET quantity_on_hand=quantity_on_hand-? WHERE id=? AND quantity_on_hand>=? AND department=?", (quantity, part_id, quantity, asset["department"]))
                            if updated.rowcount != 1:
                                raise ValueError(f"Part {part_id} does not exist or has insufficient stock")
                            db.execute("INSERT INTO work_order_parts(work_order_id,part_id,quantity) VALUES (?,?,?)", (order_id, part_id, quantity))
                        add_audit(db, user["username"], "create", "work_order", order_id, {"kind": kind, "asset_id": asset_id, "parts_used": used_parts})
                    self.send_json(201, {"id": order_id, "status": "open"})
                elif path == "/api/parts":
                    _, user = self.require_session("parts:write")
                    body = self.read_json()
                    sku = self.required_text(body, "sku", 64)
                    name = self.required_text(body, "name", 160)
                    quantity = self.integer(body, "quantity_on_hand", minimum=0)
                    minimum = self.integer(body, "minimum_quantity", minimum=0, default=0)
                    part_department = self.required_text(body, "department", 120) if user["role"] == "administrator" else user["department"]
                    with connect_db(db_path) as db:
                        cursor = db.execute(
                            "INSERT INTO parts(sku,name,quantity_on_hand,minimum_quantity,unit,department,created_at) VALUES (?,?,?,?,?,?,?)",
                            (sku, name, quantity, minimum, self.optional_text(body, "unit", 40) or "piece", part_department, utc_now()),
                        )
                        part_id = cursor.lastrowid
                        add_audit(db, user["username"], "create", "part", part_id, {"sku": sku})
                    self.send_json(201, {"id": part_id, "sku": sku})
                else:
                    self.send_json(404, {"error": "Not found"})
            except Exception as error:
                self.handle_error(error)

        def do_PATCH(self) -> None:
            path = urlparse(self.path).path
            try:
                if path.startswith("/api/users/"):
                    _, actor = self.require_session()
                    if actor["role"] != "administrator":
                        raise PermissionError("Only administrators can manage users")
                    username = path.rsplit("/", 1)[1]
                    body = self.read_json()
                    department = self.required_text(body, "department", 120)
                    with connect_db(db_path) as db:
                        target = db.execute("SELECT role FROM users WHERE username=?", (username,)).fetchone()
                        if not target:
                            raise LookupError("User not found")
                        role = body.get("role", target["role"])
                        if role not in ROLES:
                            raise ValueError("Invalid role")
                        if role == "administrator" and department == "":
                            department = "*"
                        db.execute("UPDATE users SET department=?, role=? WHERE username=?", (department, role, username))
                        add_audit(db, actor["username"], "assign_department", "user", username, {"department": department, "role": role})
                    self.send_json(200, {"username": username, "role": role, "department": department})
                elif path.startswith("/api/qr-requests/"):
                    _, user = self.require_session()
                    request_id = int(path.rsplit("/", 1)[1])
                    body = self.read_json()
                    action = body.get("action")
                    if user["role"] != "administrator":
                        raise PermissionError("Only an administrator can approve or complete QR printing")
                    with connect_db(db_path) as db:
                        item = db.execute("SELECT * FROM qr_print_requests WHERE id=?", (request_id,)).fetchone()
                        if not item:
                            raise LookupError("QR print request not found")
                        now = utc_now()
                        if action == "approve" and item["status"] == "pending":
                            db.execute(
                                "UPDATE qr_print_requests SET status='approved', approved_by=?, updated_at=? WHERE id=?",
                                (user["username"], now, request_id),
                            )
                        elif action == "start" and item["status"] == "approved":
                            db.execute(
                                "UPDATE qr_print_requests SET status='printing', updated_at=? WHERE id=?",
                                (now, request_id),
                            )
                        elif action == "printed" and item["status"] in ("approved", "printing", "printed"):
                            reprints = item["reprint_count"] + (1 if item["status"] == "printed" else 0)
                            db.execute(
                                """UPDATE qr_print_requests SET status='printed', printed_by=?, printed_at=?,
                                   reprint_count=?, updated_at=? WHERE id=?""",
                                (user["username"], now, reprints, now, request_id),
                            )
                        elif action == "reject" and item["status"] == "pending":
                            db.execute(
                                "UPDATE qr_print_requests SET status='rejected', approved_by=?, updated_at=? WHERE id=?",
                                (user["username"], now, request_id),
                            )
                        else:
                            raise ValueError("Action is not valid for the current request status")
                        add_audit(
                            db, user["username"], action, "qr_print_request", request_id,
                            {"previous_status": item["status"]},
                        )
                    self.send_json(200, {"id": request_id, "action": action})
                elif path.startswith("/api/work-orders/"):
                    _, user = self.require_session("work_orders:write")
                    order_id = int(path.rsplit("/", 1)[1])
                    body = self.read_json()
                    status = body.get("status")
                    if status not in ("open", "in_progress", "completed", "cancelled"):
                        raise ValueError("Invalid work-order status")
                    downtime = self.integer(body, "downtime_minutes", minimum=0, default=0)
                    with connect_db(db_path) as db:
                        order = db.execute("SELECT w.status, w.kind, w.asset_id, a.department FROM work_orders w JOIN assets a ON a.id=w.asset_id WHERE w.id=?", (order_id,)).fetchone()
                        if not order or (user["role"] != "administrator" and order["department"] != user["department"]):
                            raise LookupError("Work order not found")
                        if order["status"] == "completed":
                            raise ValueError("Completed work orders are final; create a follow-up order for further work")
                        completed_at = utc_now() if status == "completed" else None
                        db.execute(
                            "UPDATE work_orders SET status=?, downtime_minutes=?, updated_at=?, completed_at=? WHERE id=?",
                            (status, downtime, utc_now(), completed_at, order_id),
                        )
                        if status == "completed" and order["status"] != "completed" and order["kind"] == "preventive":
                            db.execute("UPDATE assets SET last_maintenance_date=? WHERE id=?", (date.today().isoformat(), order["asset_id"]))
                        add_audit(db, user["username"], "update_status", "work_order", order_id, {"from": order["status"], "to": status, "downtime_minutes": downtime})
                    self.send_json(200, {"id": order_id, "status": status})
                elif path.startswith("/api/parts/"):
                    _, user = self.require_session("parts:write")
                    part_id = int(path.rsplit("/", 1)[1])
                    body = self.read_json()
                    delta = self.integer(body, "quantity_delta", default=0)
                    department_change = self.required_text(body, "department", 120) if user["role"] == "administrator" and "department" in body else None
                    if delta == 0 and department_change is None:
                        raise ValueError("Provide a non-zero quantity_delta or an administrator department assignment")
                    with connect_db(db_path) as db:
                        if user["role"] != "administrator" and not db.execute("SELECT id FROM parts WHERE id=? AND department=?", (part_id, user["department"])).fetchone():
                            raise LookupError("Part not found")
                        if department_change is not None:
                            changed = db.execute("UPDATE parts SET department=? WHERE id=?", (department_change, part_id))
                            if changed.rowcount != 1:
                                raise LookupError("Part not found")
                            add_audit(db, user["username"], "assign_department", "part", part_id, {"department": department_change})
                        if delta:
                            result = db.execute("UPDATE parts SET quantity_on_hand=quantity_on_hand+? WHERE id=? AND quantity_on_hand+?>=0 AND department=?", (delta, part_id, delta, user["department"])) if user["role"] != "administrator" else db.execute("UPDATE parts SET quantity_on_hand=quantity_on_hand+? WHERE id=? AND quantity_on_hand+?>=0", (delta, part_id, delta))
                            if result.rowcount != 1:
                                if not db.execute("SELECT id FROM parts WHERE id=?", (part_id,)).fetchone():
                                    raise LookupError("Part not found")
                                raise ValueError("Stock quantity cannot become negative")
                            add_audit(db, user["username"], "adjust_stock", "part", part_id, {"delta": delta})
                        row = db.execute("SELECT quantity_on_hand, department FROM parts WHERE id=?", (part_id,)).fetchone()
                    self.send_json(200, {"id": part_id, "quantity_on_hand": row["quantity_on_hand"], "department": row["department"]})
                else:
                    self.send_json(404, {"error": "Not found"})
            except Exception as error:
                self.handle_error(error)

        def required_text(self, body: dict, key: str, limit: int) -> str:
            value = body.get(key)
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
                raise ValueError(f"{key} is required and must be at most {limit} characters")
            return value.strip()

        def optional_text(self, body: dict, key: str, limit: int) -> str:
            value = body.get(key, "")
            if not isinstance(value, str) or len(value) > limit:
                raise ValueError(f"{key} must be text with at most {limit} characters")
            return value.strip()

        def integer(self, body: dict, key: str, minimum: int | None = None, default: int | None = None, nonzero: bool = False) -> int:
            value = body.get(key, default)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{key} must be an integer")
            if minimum is not None and value < minimum:
                raise ValueError(f"{key} must be at least {minimum}")
            if nonzero and value == 0:
                raise ValueError(f"{key} cannot be zero")
            return value

        def send_file(self, path: Path, content_type: str) -> None:
            try:
                body = path.read_bytes()
            except FileNotFoundError:
                self.send_json(404, {"error": "Not found"})
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_security_headers()
            self.end_headers()
            self.wfile.write(body)

        def handle_error(self, error: Exception) -> None:
            if isinstance(error, AuthenticationError):
                status = 401
            elif isinstance(error, PermissionError):
                status = 403 if self.decode_session() else 401
            elif isinstance(error, LookupError):
                status = 404
            elif isinstance(error, sqlite3.IntegrityError):
                status = 409
            elif isinstance(error, (ValueError, TypeError, json.JSONDecodeError)):
                status = 400
            else:
                print(f"Request failed: {type(error).__name__}", file=sys.stderr)
                self.send_json(500, {"error": "Internal server error"})
                return
            self.send_json(status, {"error": str(error)})

    return ThreadingHTTPServer((host, port), Handler)


def ensure_initial_admin(db_path: str, username: str | None, password: str | None) -> None:
    with connect_db(db_path) as db:
        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count:
            return
        if not username or not username.strip() or len(username.strip()) > 80 or not password or len(password) < 12:
            raise SystemExit(
                "No users exist. Set CMMS_ADMIN_USERNAME and CMMS_ADMIN_PASSWORD "
                "(at least 12 characters) to create the initial administrator."
            )
        db.execute(
            "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
            (username.strip(), hash_password(password), "administrator", "*", utc_now()),
        )
        add_audit(db, username.strip(), "bootstrap", "user", username.strip(), {"role": "administrator"})


def main() -> None:
    secret = os.environ.get("CMMS_SECRET_KEY", "").encode()
    if len(secret) < 32:
        raise SystemExit("Set CMMS_SECRET_KEY to a stable, random value of at least 32 bytes.")
    db_path = os.environ.get("CMMS_DATABASE", str(ROOT / "cmms.sqlite3"))
    initialize_database(db_path)
    ensure_initial_admin(db_path, os.environ.get("CMMS_ADMIN_USERNAME"), os.environ.get("CMMS_ADMIN_PASSWORD"))
    server = create_server(
        db_path,
        secret,
        os.environ.get("CMMS_COOKIE_SECURE") == "1",
        os.environ.get("CMMS_HOST", "127.0.0.1"),
        int(os.environ.get("PORT", "8000")),
    )
    print(f"MediCore Biomedical CMMS listening on http://127.0.0.1:{server.server_address[1]}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
