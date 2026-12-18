#!/usr/bin/env python3
"""Small, dependency-free biomedical CMMS for a single hospital team."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent
SESSION_COOKIE = "cmms_session"
CSRF_COOKIE = "cmms_preflight"
SESSION_SECONDS = 8 * 60 * 60
PASSWORD_ITERATIONS = 600_000
ROLES = ("administrator", "biomedical_engineer", "technician", "department_head")
PERMISSIONS = {
    "administrator": {"*"},
    "biomedical_engineer": {"assets:read", "assets:write", "work_orders:read", "work_orders:write", "parts:read", "parts:write", "reports:read", "recommendations:read"},
    "technician": {"assets:read", "work_orders:read", "work_orders:write", "parts:read", "recommendations:read"},
    "department_head": {"assets:read", "work_orders:read", "reports:read"},
}


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('administrator','biomedical_engineer','technician','department_head')),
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
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS work_order_parts (
    work_order_id INTEGER NOT NULL REFERENCES work_orders(id),
    part_id INTEGER NOT NULL REFERENCES parts(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (work_order_id, part_id)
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
CREATE TABLE IF NOT EXISTS user_sessions (
    session_id_hash TEXT PRIMARY KEY,
    username TEXT NOT NULL REFERENCES users(username),
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT
);
CREATE INDEX IF NOT EXISTS user_sessions_user_active ON user_sessions(username, revoked_at, expires_at);
CREATE TABLE IF NOT EXISTS login_attempts (
    client_hash TEXT NOT NULL,
    attempted_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS login_attempts_client_time ON login_attempts(client_hash, attempted_at);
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
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > 2:
            raise RuntimeError(f"Database schema version {version} is newer than this application supports")
        db.executescript(SCHEMA)
        if version < 2:
            db.execute("PRAGMA user_version = 2")


class RateLimitExceeded(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = max(1, retry_after)
        super().__init__("Too many sign-in attempts. Try again later.")


class AuthenticationRequired(PermissionError):
    pass


class LoginRateLimiter:
    def __init__(self, db_path: str, secret_key: bytes, max_attempts: int = 5, window_seconds: int = 900):
        self.db_path = db_path
        self.secret_key = secret_key
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds

    def record_attempt(self, client: str) -> None:
        client_hash = hmac.new(self.secret_key, client.encode(), hashlib.sha256).hexdigest()
        now = datetime.now(timezone.utc)
        now_text = now.isoformat(timespec="seconds")
        cutoff = (now - timedelta(seconds=self.window_seconds)).isoformat(timespec="seconds")
        with connect_db(self.db_path) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM login_attempts WHERE attempted_at < ?", (cutoff,))
            row = db.execute(
                "SELECT COUNT(*) AS count, MIN(attempted_at) AS oldest FROM login_attempts WHERE client_hash=?",
                (client_hash,),
            ).fetchone()
            if row["count"] >= self.max_attempts:
                oldest = datetime.fromisoformat(row["oldest"])
                retry_after = int(self.window_seconds - (now - oldest).total_seconds())
                raise RateLimitExceeded(retry_after)
            db.execute("INSERT INTO login_attempts(client_hash,attempted_at) VALUES (?,?)", (client_hash, now_text))

    def reset(self, client: str) -> None:
        client_hash = hmac.new(self.secret_key, client.encode(), hashlib.sha256).hexdigest()
        with connect_db(self.db_path) as db:
            db.execute("DELETE FROM login_attempts WHERE client_hash=?", (client_hash,))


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


def create_server(db_path: str, secret_key: bytes, cookie_secure: bool = False, host: str = "127.0.0.1", port: int = 8000, login_rate_limiter: LoginRateLimiter | None = None) -> ThreadingHTTPServer:
    rate_limiter = login_rate_limiter or LoginRateLimiter(db_path, secret_key)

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
                if not isinstance(payload.get("sid"), str):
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
            if not session:
                raise AuthenticationRequired("Authentication required")
            session_id_hash = hashlib.sha256(session["sid"].encode()).hexdigest()
            with connect_db(db_path) as db:
                user = db.execute(
                    """SELECT u.username, u.role FROM users u
                       JOIN user_sessions s ON s.username=u.username
                       WHERE u.username=? AND s.session_id_hash=?
                         AND s.revoked_at IS NULL AND s.expires_at>?""",
                    (session["username"], session_id_hash, utc_now()),
                ).fetchone()
            if not user:
                raise AuthenticationRequired("Authentication required")
            if permission:
                granted = PERMISSIONS[user["role"]]
                if "*" not in granted and permission not in granted:
                    self.record_authorization_denial(user["username"], "permission_denied")
                    raise PermissionError("Insufficient role permissions")
            if self.command not in ("GET", "HEAD"):
                if not hmac.compare_digest(self.headers.get("X-CSRF-Token", ""), session.get("csrf", "")):
                    self.record_authorization_denial(user["username"], "csrf_rejected")
                    raise PermissionError("Invalid CSRF token")
            return session, user

        def record_authorization_denial(self, username: str, reason: str) -> None:
            with connect_db(db_path) as db:
                add_audit(
                    db, username, reason, "authorization",
                    detail={"method": self.command, "path": urlparse(self.path).path},
                )

        def page_options(self, query: dict[str, list[str]]) -> tuple[int, int] | None:
            if "limit" not in query and "offset" not in query:
                return None
            try:
                limit = int(query.get("limit", ["100"])[0])
                offset = int(query.get("offset", ["0"])[0])
            except ValueError as error:
                raise ValueError("limit and offset must be integers") from error
            if not 1 <= limit <= 200 or offset < 0:
                raise ValueError("limit must be 1..200 and offset must be non-negative")
            return limit, offset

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
                    self.send_json(200, {"username": user["username"], "role": user["role"], "csrf_token": session["csrf"]})
                elif path == "/api/assets":
                    self.require_session("assets:read")
                    query = parse_qs(urlparse(self.path).query)
                    page = self.page_options(query)
                    where = " WHERE active=1" if query.get("active") == ["true"] else ""
                    sql = "SELECT * FROM assets" + where + " ORDER BY asset_tag"
                    params: list[int] = []
                    if page:
                        sql += " LIMIT ? OFFSET ?"
                        params.extend(page)
                    with connect_db(db_path) as db:
                        rows = db.execute(sql, params).fetchall()
                        total = db.execute("SELECT COUNT(*) FROM assets" + where).fetchone()[0] if page else None
                    assets = [dict(row) for row in rows]
                    result = {"assets": assets}
                    if page:
                        limit, offset = page
                        result.update({"total_count": total, "next_offset": offset + limit if offset + limit < total else None})
                    self.send_json(200, result)
                elif path == "/api/work-orders":
                    self.require_session("work_orders:read")
                    query = parse_qs(urlparse(self.path).query)
                    sql = "SELECT w.*, a.asset_tag, a.name AS asset_name FROM work_orders w JOIN assets a ON a.id=w.asset_id"
                    params: list[object] = []
                    if query.get("asset_id"):
                        sql += " WHERE w.asset_id=?"
                        params.append(query["asset_id"][0])
                    sql += " ORDER BY w.created_at DESC, w.id DESC"
                    page = self.page_options(query)
                    if page:
                        sql += " LIMIT ? OFFSET ?"
                        params.extend(page)
                    with connect_db(db_path) as db:
                        rows = db.execute(sql, params).fetchall()
                        if page:
                            count_sql = "SELECT COUNT(*) FROM work_orders w"
                            if query.get("asset_id"):
                                count_sql += " WHERE w.asset_id=?"
                            total = db.execute(count_sql, params[:1] if query.get("asset_id") else []).fetchone()[0]
                        else:
                            total = None
                        order_ids = [row["id"] for row in rows]
                        if order_ids:
                            placeholders = ",".join("?" for _ in order_ids)
                            parts = db.execute(
                                f"""SELECT wp.work_order_id, p.sku, p.name, wp.quantity
                                    FROM work_order_parts wp JOIN parts p ON p.id=wp.part_id
                                    WHERE wp.work_order_id IN ({placeholders})""",
                                order_ids,
                            ).fetchall()
                        else:
                            parts = []
                    by_order: dict[int, list[dict]] = {}
                    for part in parts:
                        by_order.setdefault(part["work_order_id"], []).append({"sku": part["sku"], "name": part["name"], "quantity": part["quantity"]})
                    orders = [dict(row) | {"parts_used": by_order.get(row["id"], [])} for row in rows]
                    result = {"work_orders": orders}
                    if page:
                        limit, offset = page
                        result.update({"total_count": total, "next_offset": offset + limit if offset + limit < total else None})
                    self.send_json(200, result)
                elif path == "/api/parts":
                    self.require_session("parts:read")
                    query = parse_qs(urlparse(self.path).query)
                    page = self.page_options(query)
                    sql = "SELECT * FROM parts ORDER BY name, id"
                    if page:
                        sql += " LIMIT ? OFFSET ?"
                    with connect_db(db_path) as db:
                        rows = db.execute(sql, page or []).fetchall()
                        total = db.execute("SELECT COUNT(*) FROM parts").fetchone()[0] if page else None
                    result = {"parts": [dict(row) for row in rows]}
                    if page:
                        limit, offset = page
                        result.update({"total_count": total, "next_offset": offset + limit if offset + limit < total else None})
                    self.send_json(200, result)
                elif path == "/api/reports":
                    self.require_session("reports:read")
                    with connect_db(db_path) as db:
                        summary = db.execute(
                            """SELECT COUNT(*) AS work_orders,
                               COALESCE(SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END),0) AS completed,
                               COALESCE(SUM(downtime_minutes),0) AS downtime_minutes
                               FROM work_orders"""
                        ).fetchone()
                        by_kind = db.execute("SELECT kind, COUNT(*) AS count FROM work_orders GROUP BY kind").fetchall()
                        by_asset = db.execute(
                            """SELECT a.asset_tag, a.name, COUNT(w.id) AS work_orders,
                               COALESCE(SUM(w.downtime_minutes),0) AS downtime_minutes
                               FROM assets a LEFT JOIN work_orders w ON w.asset_id=a.id
                               GROUP BY a.id ORDER BY downtime_minutes DESC, a.asset_tag"""
                        ).fetchall()
                    self.send_json(200, {
                        "summary": dict(summary),
                        "by_kind": {row["kind"]: row["count"] for row in by_kind},
                        "by_asset": [dict(row) for row in by_asset],
                    })
                elif path == "/api/recommendations":
                    self.require_session("recommendations:read")
                    query = parse_qs(urlparse(self.path).query)
                    page = self.page_options(query)
                    today = date.today()
                    with connect_db(db_path) as db:
                        assets = db.execute("SELECT * FROM assets WHERE active=1 ORDER BY asset_tag").fetchall()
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
                    result = {"recommendations": items, "scope": "maintenance scheduling only; not a clinical decision"}
                    if page:
                        limit, offset = page
                        result.update({
                            "recommendations": items[offset:offset + limit],
                            "total_count": len(items),
                            "next_offset": offset + limit if offset + limit < len(items) else None,
                        })
                    self.send_json(200, result)
                elif path == "/api/audit":
                    _, user = self.require_session()
                    if user["role"] != "administrator":
                        self.record_authorization_denial(user["username"], "permission_denied")
                        raise PermissionError("Insufficient role permissions")
                    with connect_db(db_path) as db:
                        rows = db.execute("SELECT id, actor, action, entity, entity_id, detail, created_at FROM audit_log ORDER BY id DESC LIMIT 200").fetchall()
                    self.send_json(200, {"events": [dict(row) for row in rows]})
                elif path == "/api/users":
                    _, user = self.require_session()
                    if user["role"] != "administrator":
                        self.record_authorization_denial(user["username"], "permission_denied")
                        raise PermissionError("Only administrators can list users")
                    with connect_db(db_path) as db:
                        rows = db.execute("SELECT username, role, created_at FROM users ORDER BY username").fetchall()
                    self.send_json(200, {"users": [dict(row) for row in rows]})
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
                    client_ip = self.client_address[0]
                    rate_limiter.record_attempt(client_ip)
                    with connect_db(db_path) as db:
                        now = datetime.now(timezone.utc)
                        expires_at = (now + timedelta(seconds=SESSION_SECONDS)).isoformat(timespec="seconds")
                        db.execute(
                            "DELETE FROM user_sessions WHERE expires_at < ? OR revoked_at < ?",
                            (now.isoformat(timespec="seconds"), (now - timedelta(days=30)).isoformat(timespec="seconds")),
                        )
                        user = db.execute("SELECT username, role, password_hash FROM users WHERE username=?", (username,)).fetchone()
                        if not user or not verify_password(password, user["password_hash"]):
                            add_audit(db, username or None, "login_failed", "authentication")
                            self.send_json(401, {"error": "Invalid username or password"})
                            return
                        csrf = secrets.token_urlsafe(32)
                        session_id = secrets.token_urlsafe(32)
                        session = self.encode_session({
                            "username": user["username"],
                            "csrf": csrf,
                            "expires": int(now.timestamp()) + SESSION_SECONDS,
                            "sid": session_id,
                        })
                        db.execute(
                            "INSERT INTO user_sessions(session_id_hash,username,created_at,expires_at) VALUES (?,?,?,?)",
                            (hashlib.sha256(session_id.encode()).hexdigest(), user["username"], now.isoformat(timespec="seconds"), expires_at),
                        )
                        add_audit(db, user["username"], "login", "authentication")
                    rate_limiter.reset(client_ip)
                    expires = self.set_cookie(SESSION_COOKIE, session, SESSION_SECONDS, True)
                    clear_preflight = self.set_cookie(CSRF_COOKIE, "", 0, True)
                    self.send_json(200, {"username": user["username"], "role": user["role"], "csrf_token": csrf}, [expires, clear_preflight])
                elif path == "/api/logout":
                    session, user = self.require_session()
                    with connect_db(db_path) as db:
                        db.execute(
                            "UPDATE user_sessions SET revoked_at=? WHERE session_id_hash=? AND revoked_at IS NULL",
                            (utc_now(), hashlib.sha256(session["sid"].encode()).hexdigest()),
                        )
                        add_audit(db, user["username"], "logout", "authentication")
                    self.send_json(200, {"ok": True}, [self.set_cookie(SESSION_COOKIE, "", 0, True)])
                elif path == "/api/users":
                    _, user = self.require_session()
                    if user["role"] != "administrator":
                        self.record_authorization_denial(user["username"], "permission_denied")
                        raise PermissionError("Only administrators can manage users")
                    body = self.read_json()
                    username = self.required_text(body, "username", 80)
                    password = body.get("password")
                    if not isinstance(password, str) or not password or len(password) > 256:
                        raise ValueError("password is required and must be at most 256 characters")
                    role = body.get("role")
                    if len(password) < 12:
                        raise ValueError("Password must contain at least 12 characters")
                    if role not in ROLES:
                        raise ValueError("Invalid role")
                    with connect_db(db_path) as db:
                        db.execute(
                            "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                            (username, hash_password(password), role, utc_now()),
                        )
                        add_audit(db, user["username"], "create", "user", username, {"role": role})
                    self.send_json(201, {"username": username, "role": role})
                elif path == "/api/assets":
                    _, user = self.require_session("assets:write")
                    body = self.read_json()
                    asset_tag = self.required_text(body, "asset_tag", 64)
                    name = self.required_text(body, "name", 160)
                    category = self.required_text(body, "category", 100)
                    department = self.required_text(body, "department", 120)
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
                        if not db.execute("SELECT id FROM assets WHERE id=? AND active=1", (asset_id,)).fetchone():
                            raise LookupError("Active asset not found")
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
                            updated = db.execute("UPDATE parts SET quantity_on_hand=quantity_on_hand-? WHERE id=? AND quantity_on_hand>=?", (quantity, part_id, quantity))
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
                    with connect_db(db_path) as db:
                        cursor = db.execute(
                            "INSERT INTO parts(sku,name,quantity_on_hand,minimum_quantity,unit,created_at) VALUES (?,?,?,?,?,?)",
                            (sku, name, quantity, minimum, self.optional_text(body, "unit", 40) or "piece", utc_now()),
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
                if path.startswith("/api/work-orders/"):
                    _, user = self.require_session("work_orders:write")
                    order_id = int(path.rsplit("/", 1)[1])
                    body = self.read_json()
                    status = body.get("status")
                    if status not in ("open", "in_progress", "completed", "cancelled"):
                        raise ValueError("Invalid work-order status")
                    downtime = self.integer(body, "downtime_minutes", minimum=0, default=0)
                    with connect_db(db_path) as db:
                        order = db.execute("SELECT status, kind, asset_id FROM work_orders WHERE id=?", (order_id,)).fetchone()
                        if not order:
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
                    delta = self.integer(body, "quantity_delta", nonzero=True)
                    with connect_db(db_path) as db:
                        result = db.execute("UPDATE parts SET quantity_on_hand=quantity_on_hand+? WHERE id=? AND quantity_on_hand+?>=0", (delta, part_id, delta))
                        if result.rowcount != 1:
                            if not db.execute("SELECT id FROM parts WHERE id=?", (part_id,)).fetchone():
                                raise LookupError("Part not found")
                            raise ValueError("Stock quantity cannot become negative")
                        row = db.execute("SELECT quantity_on_hand FROM parts WHERE id=?", (part_id,)).fetchone()
                        add_audit(db, user["username"], "adjust_stock", "part", part_id, {"delta": delta, "quantity_on_hand": row["quantity_on_hand"]})
                    self.send_json(200, {"id": part_id, "quantity_on_hand": row["quantity_on_hand"]})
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
            if isinstance(error, RateLimitExceeded):
                self.send_response(429)
                self.send_header("Retry-After", str(error.retry_after))
                self.send_header("Cache-Control", "no-store")
                body = json.dumps({"error": str(error)}).encode()
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_security_headers()
                self.end_headers()
                self.wfile.write(body)
                return
            if isinstance(error, AuthenticationRequired):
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
                print(f"Request failed: {error}", file=sys.stderr)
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
            "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
            (username.strip(), hash_password(password), "administrator", utc_now()),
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
