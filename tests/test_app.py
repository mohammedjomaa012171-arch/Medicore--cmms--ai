import json
import tempfile
import threading
import unittest
from datetime import date
from http.client import HTTPConnection
from pathlib import Path

import app
from tools.backup_db import backup_database


class CMMSTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.temp_dir.name) / "test.sqlite3")
        app.initialize_database(cls.db_path)
        with app.connect_db(cls.db_path) as db:
            db.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                ("admin", app.hash_password("correct horse battery staple"), "administrator", app.utc_now()),
            )
            db.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                ("head", app.hash_password("department head password"), "department_head", app.utc_now()),
            )
        cls.server = app.create_server(cls.db_path, b"test-signing-key-with-at-least-32-bytes", port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.host, cls.port = cls.server.server_address

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        cls.temp_dir.cleanup()

    def request(self, method, path, body=None, cookie="", csrf="", content_type="application/json"):
        connection = HTTPConnection(self.host, self.port)
        headers = {}
        if body is not None:
            headers["Content-Type"] = content_type
        if cookie:
            headers["Cookie"] = cookie
        if csrf:
            headers["X-CSRF-Token"] = csrf
        connection.request(method, path, json.dumps(body) if body is not None else None, headers)
        response = connection.getresponse()
        data = response.read()
        result = json.loads(data) if response.getheader("Content-Type", "").startswith("application/json") and data else None
        cookies = response.headers.get_all("Set-Cookie") or []
        connection.close()
        return response.status, result, cookies

    def authenticate(self, username="admin", password="correct horse battery staple"):
        status, challenge, cookies = self.request("GET", "/api/csrf")
        self.assertEqual(status, 200)
        preflight_cookie = cookies[0].split(";", 1)[0]
        status, session, cookies = self.request("POST", "/api/login", {"username": username, "password": password}, preflight_cookie, challenge["csrf_token"])
        self.assertEqual(status, 200)
        session_cookie = next(cookie.split(";", 1)[0] for cookie in cookies if cookie.startswith("cmms_session="))
        return session_cookie, session["csrf_token"]

    def create_asset(self, cookie, csrf, tag="TEST"):
        status, response, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": tag, "name": "Test equipment", "category": "Monitor", "department": "Ward", "pm_interval_days": 30},
            cookie, csrf,
        )
        self.assertEqual(status, 201)
        return response["id"]

    def test_password_hash_is_not_plaintext_and_verifies(self):
        stored = app.hash_password("correct horse battery staple")
        self.assertNotIn("correct horse battery staple", stored)
        self.assertTrue(app.verify_password("correct horse battery staple", stored))
        self.assertFalse(app.verify_password("wrong password", stored))

    def test_login_rate_limiter_throttles_and_resets(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "attempts.sqlite3")
            app.initialize_database(path)
            limiter = app.LoginRateLimiter(path, b"rate-test-key-which-is-long-enough", max_attempts=2, window_seconds=60)
            limiter.record_attempt("127.0.0.1")
            limiter.record_attempt("127.0.0.1")
            with self.assertRaises(app.RateLimitExceeded) as error:
                limiter.record_attempt("127.0.0.1")
            self.assertGreater(error.exception.retry_after, 0)
            limiter.reset("127.0.0.1")
            limiter.record_attempt("127.0.0.1")

    def test_login_endpoint_returns_429_and_retry_after(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "rate-limit.sqlite3")
            app.initialize_database(path)
            server = app.create_server(
                path, b"rate-limit-test-signing-key-at-least-32-bytes",
                port=0,
                login_rate_limiter=app.LoginRateLimiter(
                    path, b"rate-limit-test-signing-key-at-least-32-bytes",
                    max_attempts=2, window_seconds=60,
                ),
            )
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                statuses = []
                retry_after = None
                for _ in range(3):
                    connection = HTTPConnection(*server.server_address)
                    connection.request("GET", "/api/csrf")
                    challenge = connection.getresponse()
                    token = json.loads(challenge.read())["csrf_token"]
                    preflight = challenge.headers.get("Set-Cookie").split(";", 1)[0]
                    connection.request(
                        "POST", "/api/login",
                        json.dumps({"username": "unknown", "password": "no-matching-account"}),
                        {"Content-Type": "application/json", "Cookie": preflight, "X-CSRF-Token": token},
                    )
                    response = connection.getresponse()
                    response.read()
                    statuses.append(response.status)
                    retry_after = response.headers.get("Retry-After") or retry_after
                    connection.close()
                self.assertEqual(statuses, [401, 401, 429])
                self.assertIsNotNone(retry_after)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)

    def test_logout_revokes_the_server_side_session(self):
        cookie, csrf = self.authenticate()
        status, _, _ = self.request("POST", "/api/logout", {}, cookie, csrf)
        self.assertEqual(status, 200)
        status, _, _ = self.request("GET", "/api/session", cookie=cookie)
        self.assertEqual(status, 401)

    def test_first_run_requires_and_creates_secure_admin_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "bootstrap.sqlite3")
            app.initialize_database(path)
            with self.assertRaises(SystemExit):
                app.ensure_initial_admin(path, None, None)
            app.ensure_initial_admin(path, "initial-admin", "a unique long bootstrap password")
            with app.connect_db(path) as db:
                user = db.execute("SELECT role, password_hash FROM users WHERE username='initial-admin'").fetchone()
            self.assertEqual(user["role"], "administrator")
            self.assertTrue(app.verify_password("a unique long bootstrap password", user["password_hash"]))

    def test_homepage_serves_static_ui_with_security_headers(self):
        connection = HTTPConnection(self.host, self.port)
        connection.request("GET", "/")
        response = connection.getresponse()
        page = response.read().decode()
        self.assertEqual(response.status, 200)
        self.assertIn('lang="en" dir="ltr"', page)
        self.assertIn("Content-Security-Policy", response.headers)
        connection.close()

    def test_requires_authentication_and_protects_mutations_with_csrf(self):
        status, body, _ = self.request("GET", "/api/assets")
        self.assertEqual(status, 401)
        cookie, csrf = self.authenticate()
        status, _, _ = self.request("POST", "/api/assets", {"asset_tag": "A1"}, cookie)
        self.assertEqual(status, 403)
        status, body, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "A1", "name": "Ventilator", "category": "Life support", "department": "ICU", "pm_interval_days": 90},
            cookie, csrf,
        )
        self.assertEqual(status, 201, body)

    def test_department_head_is_read_only_for_reports_and_assets(self):
        cookie, csrf = self.authenticate("head", "department head password")
        status, _, _ = self.request("GET", "/api/reports", cookie=cookie)
        self.assertEqual(status, 200)
        status, _, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "B1", "name": "Monitor", "category": "Monitor", "department": "Ward", "pm_interval_days": 30},
            cookie, csrf,
        )
        self.assertEqual(status, 403)
        status, _, _ = self.request("GET", "/api/users", cookie=cookie)
        self.assertEqual(status, 403)
        admin_cookie, _ = self.authenticate()
        status, audit, _ = self.request("GET", "/api/audit", cookie=admin_cookie)
        self.assertEqual(status, 200)
        self.assertTrue(any(event["actor"] == "head" and event["action"] == "permission_denied" for event in audit["events"]))

    def test_database_initialization_sets_schema_version_and_sessions_table(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "versioned.sqlite3")
            app.initialize_database(path)
            with app.connect_db(path) as db:
                version = db.execute("PRAGMA user_version").fetchone()[0]
                sessions = db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='user_sessions'"
                ).fetchone()
                attempts = db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='login_attempts'"
                ).fetchone()
            self.assertEqual(version, 2)
            self.assertIsNotNone(sessions)
            self.assertIsNotNone(attempts)

    def test_database_upgrades_schema_version_one_additively(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "upgrade.sqlite3")
            app.initialize_database(path)
            with app.connect_db(path) as db:
                db.execute("DROP TABLE login_attempts")
                db.execute("PRAGMA user_version = 1")
            app.initialize_database(path)
            with app.connect_db(path) as db:
                version = db.execute("PRAGMA user_version").fetchone()[0]
                attempts = db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='login_attempts'"
                ).fetchone()
            self.assertEqual(version, 2)
            self.assertIsNotNone(attempts)

    def test_database_rejects_a_newer_unknown_schema_version(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "future.sqlite3")
            with app.connect_db(path) as db:
                db.execute("PRAGMA user_version = 999")
            with self.assertRaises(RuntimeError):
                app.initialize_database(path)

    def test_backup_utility_creates_an_integrity_checked_database_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.sqlite3"
            target = Path(directory) / "backups" / "copy.sqlite3"
            target.parent.mkdir()
            app.initialize_database(str(source))
            with app.connect_db(str(source)) as db:
                db.execute(
                    "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                    ("backup-user", app.hash_password("backup test password"), "administrator", app.utc_now()),
                )
            backup_database(source, target)
            with app.connect_db(str(target)) as backup:
                integrity = backup.execute("PRAGMA integrity_check").fetchone()[0]
                user = backup.execute("SELECT username FROM users WHERE username='backup-user'").fetchone()
            self.assertEqual(integrity, "ok")
            self.assertIsNotNone(user)

    def test_work_order_inventory_audit_and_downtime_report(self):
        cookie, csrf = self.authenticate()
        status, asset, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "C1", "name": "Infusion pump", "category": "Pump", "department": "Ward", "pm_interval_days": 30},
            cookie, csrf,
        )
        self.assertEqual(status, 201)
        asset_id = asset["id"]
        _, part, _ = self.request("POST", "/api/parts", {"sku": "FUSE-1", "name": "Fuse", "quantity_on_hand": 3, "minimum_quantity": 1}, cookie, csrf)
        status, order, _ = self.request(
            "POST", "/api/work-orders",
            {"asset_id": asset_id, "kind": "corrective", "description": "Replace fuse", "parts_used": [{"part_id": part["id"], "quantity": 1}]},
            cookie, csrf,
        )
        self.assertEqual(status, 201)
        status, _, _ = self.request("PATCH", f"/api/work-orders/{order['id']}", {"status": "completed", "downtime_minutes": 45}, cookie, csrf)
        self.assertEqual(status, 200)
        _, inventory, _ = self.request("GET", "/api/parts", cookie=cookie)
        self.assertEqual(inventory["parts"][0]["quantity_on_hand"], 2)
        status, adjusted, _ = self.request("PATCH", f"/api/parts/{part['id']}", {"quantity_delta": 5}, cookie, csrf)
        self.assertEqual(status, 200)
        self.assertEqual(adjusted["quantity_on_hand"], 7)
        status, _, _ = self.request("PATCH", f"/api/parts/{part['id']}", {"quantity_delta": -100}, cookie, csrf)
        self.assertEqual(status, 400)
        _, report, _ = self.request("GET", "/api/reports", cookie=cookie)
        self.assertEqual(report["summary"]["downtime_minutes"], 45)
        self.assertTrue(any(item["asset_tag"] == "C1" and item["downtime_minutes"] == 45 for item in report["by_asset"]))
        _, audit, _ = self.request("GET", "/api/audit", cookie=cookie)
        self.assertGreaterEqual(len(audit["events"]), 5)

    def test_administrator_can_create_staff_accounts(self):
        cookie, csrf = self.authenticate()
        status, result, _ = self.request(
            "POST", "/api/users",
            {"username": "biomed-1", "password": "biomedical team password", "role": "biomedical_engineer"},
            cookie, csrf,
        )
        self.assertEqual(status, 201)
        self.assertEqual(result["role"], "biomedical_engineer")
        status, users, _ = self.request("GET", "/api/users", cookie=cookie)
        self.assertEqual(status, 200)
        self.assertTrue(any(user["username"] == "biomed-1" for user in users["users"]))

    def test_insufficient_parts_roll_back_work_order(self):
        cookie, csrf = self.authenticate()
        asset_id = self.create_asset(cookie, csrf, "ROLLBACK")
        _, part, _ = self.request("POST", "/api/parts", {"sku": "ROLLBACK-PART", "name": "Test part", "quantity_on_hand": 1}, cookie, csrf)
        status, _, _ = self.request(
            "POST", "/api/work-orders",
            {"asset_id": asset_id, "kind": "corrective", "description": "Insufficient parts", "parts_used": [{"part_id": part["id"], "quantity": 100}]},
            cookie, csrf,
        )
        self.assertEqual(status, 400)
        _, orders, _ = self.request("GET", "/api/work-orders", cookie=cookie)
        self.assertFalse(any(order["description"] == "Insufficient parts" for order in orders["work_orders"]))

    def test_recommendations_are_explicitly_advisory(self):
        cookie, csrf = self.authenticate()
        asset_id = self.create_asset(cookie, csrf, "ADVISORY")
        with app.connect_db(self.db_path) as db:
            db.execute("UPDATE assets SET last_maintenance_date='2020-01-01' WHERE id=?", (asset_id,))
        _, response, _ = self.request("GET", "/api/recommendations", cookie=cookie)
        self.assertTrue(any(item["asset_id"] == asset_id and item["advisory_only"] for item in response["recommendations"]))
        self.assertIn("not a clinical decision", response["scope"])

    def test_asset_and_work_order_lists_support_opt_in_pagination(self):
        cookie, csrf = self.authenticate()
        first_asset = self.create_asset(cookie, csrf, "PAGE-1")
        second_asset = self.create_asset(cookie, csrf, "PAGE-2")
        status, first_page, _ = self.request("GET", "/api/assets?limit=1&offset=0", cookie=cookie)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(first_page["total_count"], 2)
        self.assertEqual(first_page["next_offset"], 1)
        status, second_page, _ = self.request("GET", "/api/assets?limit=1&offset=1", cookie=cookie)
        self.assertEqual(status, 200)
        self.assertNotEqual(first_page["assets"][0]["id"], second_page["assets"][0]["id"])
        status, _, _ = self.request("GET", "/api/assets?limit=201", cookie=cookie)
        self.assertEqual(status, 400)

        for asset_id, description in ((first_asset, "page order one"), (second_asset, "page order two")):
            self.request(
                "POST", "/api/work-orders",
                {"asset_id": asset_id, "kind": "corrective", "description": description},
                cookie, csrf,
            )
        status, page, _ = self.request("GET", "/api/work-orders?limit=1&offset=0", cookie=cookie)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(page["total_count"], 2)
        self.assertEqual(len(page["work_orders"]), 1)

        self.request("POST", "/api/parts", {"sku": "PAGE-PART-1", "name": "Page part A", "quantity_on_hand": 1}, cookie, csrf)
        self.request("POST", "/api/parts", {"sku": "PAGE-PART-2", "name": "Page part B", "quantity_on_hand": 1}, cookie, csrf)
        status, parts_page, _ = self.request("GET", "/api/parts?limit=1&offset=0", cookie=cookie)
        self.assertEqual(status, 200)
        self.assertGreaterEqual(parts_page["total_count"], 2)
        self.assertEqual(len(parts_page["parts"]), 1)

        status, recommendations_page, _ = self.request(
            "GET", "/api/recommendations?limit=1&offset=0", cookie=cookie,
        )
        self.assertEqual(status, 200)
        self.assertEqual(len(recommendations_page["recommendations"]), 1)
        self.assertGreaterEqual(recommendations_page["total_count"], 1)

    def test_completing_preventive_work_order_resets_pm_due_date(self):
        cookie, csrf = self.authenticate()
        asset_id = self.create_asset(cookie, csrf, "PM-RESET")
        with app.connect_db(self.db_path) as db:
            db.execute("UPDATE assets SET last_maintenance_date='2020-01-01' WHERE id=?", (asset_id,))
        _, order, _ = self.request(
            "POST", "/api/work-orders",
            {"asset_id": asset_id, "kind": "preventive", "description": "Routine inspection"},
            cookie, csrf,
        )
        status, _, _ = self.request(
            "PATCH", f"/api/work-orders/{order['id']}",
            {"status": "completed", "downtime_minutes": 0},
            cookie, csrf,
        )
        self.assertEqual(status, 200)
        status, _, _ = self.request(
            "PATCH", f"/api/work-orders/{order['id']}",
            {"status": "in_progress", "downtime_minutes": 0},
            cookie, csrf,
        )
        self.assertEqual(status, 400)
        status, _, _ = self.request(
            "PATCH", f"/api/work-orders/{order['id']}",
            {"status": "completed", "downtime_minutes": 99},
            cookie, csrf,
        )
        self.assertEqual(status, 400)
        with app.connect_db(self.db_path) as db:
            asset = db.execute("SELECT last_maintenance_date FROM assets WHERE id=?", (asset_id,)).fetchone()
            order_state = db.execute("SELECT status, downtime_minutes FROM work_orders WHERE id=?", (order["id"],)).fetchone()
        self.assertEqual(asset["last_maintenance_date"], date.today().isoformat())
        self.assertEqual(order_state["status"], "completed")
        self.assertEqual(order_state["downtime_minutes"], 0)
        _, recommendations, _ = self.request("GET", "/api/recommendations", cookie=cookie)
        self.assertFalse(any(item["asset_id"] == asset_id for item in recommendations["recommendations"]))


if __name__ == "__main__":
    unittest.main()
