from contextlib import redirect_stderr
from io import StringIO
import json
import sqlite3
import tempfile
import threading
import unittest
from datetime import date
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

import app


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
            db.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                ("engineer", app.hash_password("biomedical engineer password"), "biomedical_engineer", app.utc_now()),
            )
            db.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                ("technician", app.hash_password("technician account password"), "technician", app.utc_now()),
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

    def raw_request(self, method, path, body, cookie="", csrf="", content_type="application/json"):
        connection = HTTPConnection(self.host, self.port)
        headers = {"Content-Type": content_type}
        if cookie:
            headers["Cookie"] = cookie
        if csrf:
            headers["X-CSRF-Token"] = csrf
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        data = response.read()
        result = json.loads(data) if response.getheader("Content-Type", "").startswith("application/json") and data else None
        connection.close()
        return response.status, result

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

    def test_api_read_and_write_route_permissions_for_every_role(self):
        credentials = {
            "administrator": ("admin", "correct horse battery staple"),
            "biomedical_engineer": ("engineer", "biomedical engineer password"),
            "technician": ("technician", "technician account password"),
            "department_head": ("head", "department head password"),
        }
        read_permissions = {
            "/api/session": {"administrator", "biomedical_engineer", "technician", "department_head"},
            "/api/assets": {"administrator", "biomedical_engineer", "technician", "department_head"},
            "/api/work-orders": {"administrator", "biomedical_engineer", "technician", "department_head"},
            "/api/parts": {"administrator", "biomedical_engineer", "technician"},
            "/api/reports": {"administrator", "biomedical_engineer", "department_head"},
            "/api/recommendations": {"administrator", "biomedical_engineer", "technician"},
            "/api/users": {"administrator"},
            "/api/audit": {"administrator"},
        }
        write_permissions = {
            ("POST", "/api/users"): {"administrator"},
            ("POST", "/api/assets"): {"administrator", "biomedical_engineer"},
            ("POST", "/api/work-orders"): {"administrator", "biomedical_engineer", "technician"},
            ("POST", "/api/parts"): {"administrator", "biomedical_engineer"},
            ("PATCH", "/api/work-orders/not-an-id"): {"administrator", "biomedical_engineer", "technician"},
            ("PATCH", "/api/parts/not-an-id"): {"administrator", "biomedical_engineer"},
        }

        for role, (username, password) in credentials.items():
            cookie, csrf = self.authenticate(username, password)
            for path, allowed_roles in read_permissions.items():
                with self.subTest(role=role, method="GET", path=path):
                    status, _, _ = self.request("GET", path, cookie=cookie)
                    self.assertEqual(status, 200 if role in allowed_roles else 403)
            for (method, path), allowed_roles in write_permissions.items():
                with self.subTest(role=role, method=method, path=path):
                    status, _, _ = self.request(method, path, {}, cookie, csrf)
                    self.assertEqual(status, 400 if role in allowed_roles else 403)
            with self.subTest(role=role, method="POST", path="/api/logout"):
                status, _, _ = self.request("POST", "/api/logout", {}, cookie, csrf)
                self.assertEqual(status, 200)

    def test_request_validation_rejects_malformed_wrong_type_and_oversized_json(self):
        status, response = self.raw_request("POST", "/api/login", b"{")
        self.assertEqual(status, 400)
        self.assertIn("error", response)

        status, response = self.raw_request("POST", "/api/login", b"{}", content_type="text/plain")
        self.assertEqual(status, 400)
        self.assertIn("application/json", response["error"])

        status, response = self.raw_request("POST", "/api/login", b"[]")
        self.assertEqual(status, 400)
        self.assertIn("JSON body must be an object", response["error"])

        status, response = self.raw_request("POST", "/api/login", b"x" * 1_000_001)
        self.assertEqual(status, 400)
        self.assertIn("between 1 byte and 1 MB", response["error"])

    def test_mutation_validation_rejects_missing_oversized_and_unknown_resource_fields(self):
        cookie, csrf = self.authenticate()
        status, response, _ = self.request(
            "POST", "/api/assets", {"asset_tag": "MISSING"}, cookie, csrf
        )
        self.assertEqual(status, 400)
        self.assertIn("name is required", response["error"])

        status, response, _ = self.request(
            "POST", "/api/assets",
            {
                "asset_tag": "LONG-NAME",
                "name": "x" * 161,
                "category": "Monitor",
                "department": "Ward",
                "pm_interval_days": 30,
            },
            cookie, csrf,
        )
        self.assertEqual(status, 400)
        self.assertIn("name is required", response["error"])

        status, response, _ = self.request(
            "PATCH", "/api/work-orders/99999",
            {"status": "open", "downtime_minutes": 0},
            cookie, csrf,
        )
        self.assertEqual(status, 404)
        self.assertIn("Work order not found", response["error"])

        status, response, _ = self.request(
            "PATCH", "/api/parts/99999", {"quantity_delta": 1}, cookie, csrf
        )
        self.assertEqual(status, 404)
        self.assertIn("Part not found", response["error"])

    def test_database_failures_return_generic_error_without_details(self):
        cookie, _ = self.authenticate()
        logs = StringIO()
        with patch("app.connect_db", side_effect=sqlite3.OperationalError("private database path")):
            with redirect_stderr(logs):
                status, response, _ = self.request("GET", "/api/assets", cookie=cookie)
        self.assertEqual(status, 500)
        self.assertEqual(response, {"error": "Internal server error"})
        self.assertNotIn("private database path", logs.getvalue())
        self.assertIn("OperationalError", logs.getvalue())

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
