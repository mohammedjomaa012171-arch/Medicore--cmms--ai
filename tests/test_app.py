from contextlib import redirect_stderr
from io import StringIO
import json
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch
from datetime import date
from http.client import HTTPConnection
from pathlib import Path

import app


class CMMSTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.temp_dir.name) / "test.sqlite3")
        app.initialize_database(cls.db_path)
        with app.connect_db(cls.db_path) as db:
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("admin", app.hash_password("correct horse battery staple"), "administrator", "*", app.utc_now()),
            )
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("head", app.hash_password("department head password"), "department_head", "Ward", app.utc_now()),
            )
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("engineer", app.hash_password("biomedical engineer password"), "biomedical_engineer", "Ward", app.utc_now()),
            )
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("technician", app.hash_password("technician account password"), "technician", "Ward", app.utc_now()),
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

    def test_system_administrator_workspace_is_admin_only_and_preserves_integrated_sections(self):
        source = (Path(__file__).parent.parent / "static" / "app.js").read_text(encoding="utf-8")
        page = (Path(__file__).parent.parent / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('if (tab === "founder")', source)
        self.assertIn('user.role !== "administrator"', source)
        self.assertIn("role_distribution", source)
        self.assertIn('data-tab="founder"', page)
        self.assertIn('<nav class="tabs">\n        <button data-tab="founder"', page)
        self.assertNotIn('<nav class="tabs">\\n', page)
        self.assertIn('data-tab="qr"', page)
        self.assertIn('/api/ai/risk', source)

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

    def test_role_permission_matrix_for_every_read_api(self):
        with app.connect_db(self.db_path) as db:
            db.execute(
                "INSERT OR IGNORE INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("matrix-biomed", app.hash_password("matrix biomedical password"), "biomedical_engineer", "Ward", app.utc_now()),
            )
            db.execute(
                "INSERT OR IGNORE INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("matrix-tech", app.hash_password("matrix technician password"), "technician", "Ward", app.utc_now()),
            )
        cases = [
            ("matrix-biomed", "matrix biomedical password", {
                "/api/assets": 200, "/api/work-orders": 200, "/api/parts": 200,
                "/api/reports": 200, "/api/recommendations": 200, "/api/audit": 403, "/api/users": 403,
            }),
            ("matrix-tech", "matrix technician password", {
                "/api/assets": 200, "/api/work-orders": 200, "/api/parts": 200,
                "/api/reports": 403, "/api/recommendations": 200, "/api/audit": 403, "/api/users": 403,
            }),
            ("head", "department head password", {
                "/api/assets": 200, "/api/work-orders": 200, "/api/parts": 403,
                "/api/reports": 200, "/api/recommendations": 403, "/api/audit": 403, "/api/users": 403,
            }),
            ("admin", "correct horse battery staple", {
                "/api/assets": 200, "/api/work-orders": 200, "/api/parts": 200,
                "/api/reports": 200, "/api/recommendations": 200, "/api/audit": 200, "/api/users": 200,
            }),
        ]
        for username, password, expected in cases:
            with self.subTest(role=username):
                cookie, _ = self.authenticate(username, password)
                for path, status_expected in expected.items():
                    status, _, _ = self.request("GET", path, cookie=cookie)
                    self.assertEqual(status, status_expected, f"{username} -> {path}")

    def test_legacy_database_migration_adds_department_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "legacy.sqlite3")
            with app.connect_db(path) as db:
                db.execute("CREATE TABLE users (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL, created_at TEXT NOT NULL)")
                db.execute("CREATE TABLE parts (id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, name TEXT NOT NULL, quantity_on_hand INTEGER NOT NULL, minimum_quantity INTEGER NOT NULL DEFAULT 0, unit TEXT NOT NULL DEFAULT 'piece', created_at TEXT NOT NULL)")
                db.execute("INSERT INTO users VALUES ('old-user','hash','technician','2025-01-01')")
                db.execute("INSERT INTO parts(sku,name,quantity_on_hand,created_at) VALUES ('OLD-1','Old part',1,'2025-01-01')")
            app.initialize_database(path)
            with app.connect_db(path) as db:
                user = db.execute("SELECT department FROM users WHERE username='old-user'").fetchone()
                part = db.execute("SELECT department FROM parts WHERE sku='OLD-1'").fetchone()
            self.assertEqual(user["department"], "")
            self.assertEqual(part["department"], "")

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

    def test_department_head_cannot_read_other_department_assets_or_orders(self):
        admin_cookie, admin_csrf = self.authenticate()
        status, _, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "ICU-ONLY", "name": "ICU Monitor", "category": "Monitor", "department": "ICU", "pm_interval_days": 30},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        head_cookie, _ = self.authenticate("head", "department head password")
        status, assets, _ = self.request("GET", "/api/assets", cookie=head_cookie)
        self.assertEqual(status, 200)
        self.assertFalse(any(asset["asset_tag"] == "ICU-ONLY" for asset in assets["assets"]))
        status, orders, _ = self.request("GET", "/api/work-orders", cookie=head_cookie)
        self.assertEqual(status, 200)
        self.assertFalse(any(order.get("asset_tag") == "ICU-ONLY" for order in orders["work_orders"]))

    def test_cross_department_reads_and_mutations_are_blocked(self):
        admin_cookie, admin_csrf = self.authenticate()
        status, asset, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "ICU-SECURE", "name": "ICU Ventilator", "category": "Ventilator", "department": "ICU", "pm_interval_days": 30},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        status, part, _ = self.request(
            "POST", "/api/parts",
            {"sku": "ICU-FILTER", "name": "Ventilator filter", "quantity_on_hand": 4, "department": "ICU"},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        status, order, _ = self.request(
            "POST", "/api/work-orders",
            {"asset_id": asset["id"], "kind": "corrective", "description": "ICU service"},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        status, ward_asset, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "WARD-SECURE", "name": "Ward Monitor", "category": "Monitor", "department": "Ward", "pm_interval_days": 30},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        status, ward_order, _ = self.request(
            "POST", "/api/work-orders",
            {"asset_id": ward_asset["id"], "kind": "corrective", "description": "Ward repair"},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        # Simulate a legacy/inconsistent relationship to prove the read path never exposes a foreign part.
        with app.connect_db(self.db_path) as db:
            db.execute(
                "INSERT INTO work_order_parts(work_order_id,part_id,quantity) VALUES (?,?,?)",
                (ward_order["id"], part["id"], 1),
            )

        with app.connect_db(self.db_path) as db:
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("ward-biomed", app.hash_password("ward biomedical account password"), "biomedical_engineer", "Ward", app.utc_now()),
            )
        head_cookie, head_csrf = self.authenticate("head", "department head password")
        biomed_cookie, biomed_csrf = self.authenticate("ward-biomed", "ward biomedical account password")
        for path, key, collection in (
            ("/api/assets", "assets", "asset_tag"),
            ("/api/work-orders", "work_orders", "asset_tag"),
        ):
            status, payload, _ = self.request("GET", path, cookie=head_cookie)
            self.assertEqual(status, 200)
            self.assertFalse(any(
                row.get(collection) in ("ICU-SECURE", "ICU-FILTER")
                for row in payload[key]
            ))
        status, _, _ = self.request("GET", "/api/parts", cookie=head_cookie)
        self.assertEqual(status, 403)
        status, ward_orders, _ = self.request("GET", "/api/work-orders", cookie=biomed_cookie)
        self.assertEqual(status, 200)
        ward_visible = next(row for row in ward_orders["work_orders"] if row["id"] == ward_order["id"])
        self.assertEqual(ward_visible["parts_used"], [])
        status, scoped_parts, _ = self.request("GET", "/api/parts", cookie=biomed_cookie)
        self.assertEqual(status, 200)
        self.assertFalse(any(row["sku"] == "ICU-FILTER" for row in scoped_parts["parts"]))
        status, recommendations, _ = self.request("GET", "/api/recommendations", cookie=biomed_cookie)
        self.assertEqual(status, 200)
        self.assertFalse(any(row["asset_tag"] == "ICU-SECURE" for row in recommendations["recommendations"]))
        status, report, _ = self.request("GET", "/api/reports", cookie=head_cookie)
        self.assertEqual(status, 200)
        self.assertFalse(any(row["asset_tag"] == "ICU-SECURE" for row in report["by_asset"]))
        status, _, _ = self.request(
            "PATCH", f"/api/work-orders/{order['id']}",
            {"status": "in_progress", "downtime_minutes": 0}, biomed_cookie, biomed_csrf,
        )
        self.assertEqual(status, 404)
        status, _, _ = self.request(
            "PATCH", f"/api/parts/{part['id']}",
            {"quantity_delta": 1}, biomed_cookie, biomed_csrf,
        )
        self.assertEqual(status, 404)

    def test_administrator_can_assign_department_to_legacy_user_and_part(self):
        with app.connect_db(self.db_path) as db:
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("legacy-tech", app.hash_password("legacy technician password"), "technician", "", app.utc_now()),
            )
            db.execute(
                "INSERT INTO parts(sku,name,quantity_on_hand,department,created_at) VALUES (?,?,?,?,?)",
                ("LEGACY-PART", "Legacy part", 2, "", app.utc_now()),
            )
            legacy_part_id = db.execute("SELECT id FROM parts WHERE sku='LEGACY-PART'").fetchone()["id"]
        admin_cookie, admin_csrf = self.authenticate()
        status, updated_user, _ = self.request(
            "PATCH", "/api/users/legacy-tech", {"department": "Ward"}, admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated_user["department"], "Ward")
        status, updated_part, _ = self.request(
            "PATCH", f"/api/parts/{legacy_part_id}", {"department": "Ward"}, admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 200)
        self.assertEqual(updated_part["department"], "Ward")
        legacy_cookie, _ = self.authenticate("legacy-tech", "legacy technician password")
        status, assets, _ = self.request("GET", "/api/assets", cookie=legacy_cookie)
        self.assertEqual(status, 200)

    def test_unassigned_non_admin_account_fails_closed(self):
        with app.connect_db(self.db_path) as db:
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("unassigned", app.hash_password("unassigned account password"), "technician", "", app.utc_now()),
            )
        cookie, _ = self.authenticate("unassigned", "unassigned account password")
        status, _, _ = self.request("GET", "/api/assets", cookie=cookie)
        self.assertEqual(status, 403)

    def test_work_order_inventory_audit_and_downtime_report(self):
        cookie, csrf = self.authenticate()
        status, asset, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "C1", "name": "Infusion pump", "category": "Pump", "department": "Ward", "pm_interval_days": 30},
            cookie, csrf,
        )
        self.assertEqual(status, 201)
        asset_id = asset["id"]
        _, part, _ = self.request("POST", "/api/parts", {"sku": "FUSE-1", "name": "Fuse", "quantity_on_hand": 3, "minimum_quantity": 1, "department": "Ward"}, cookie, csrf)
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
            {"username": "biomed-1", "password": "biomedical team password", "role": "biomedical_engineer", "department": "Ward"},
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
        _, part, _ = self.request("POST", "/api/parts", {"sku": "ROLLBACK-PART", "name": "Test part", "quantity_on_hand": 1, "department": "Ward"}, cookie, csrf)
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



    def test_qr_print_request_records_requester_and_admin_workflow(self):
        cookie, csrf = self.authenticate()
        asset_id = self.create_asset(cookie, csrf, "QR-001")
        status, request, _ = self.request(
            "POST", "/api/qr-requests",
            {"asset_id": asset_id, "quantity": 3, "priority": "urgent"},
            cookie, csrf,
        )
        self.assertEqual(status, 201)
        self.assertEqual(request["requester"], "admin")
        status, queue, _ = self.request("GET", "/api/qr-requests", cookie=cookie)
        self.assertEqual(status, 200)
        item = next(row for row in queue["requests"] if row["id"] == request["id"])
        self.assertEqual(item["requester"], "admin")
        self.assertEqual(item["department"], "Ward")
        self.assertEqual(item["quantity"], 3)
        self.assertEqual(item["status"], "pending")
        for action in ("approve", "start", "printed"):
            status, _, _ = self.request(
                "PATCH", "/api/qr-requests/" + str(request["id"]),
                {"action": action}, cookie, csrf,
            )
            self.assertEqual(status, 200, action)
        status, queue, _ = self.request("GET", "/api/qr-requests", cookie=cookie)
        item = next(row for row in queue["requests"] if row["id"] == request["id"])
        self.assertEqual(item["status"], "printed")
        self.assertEqual(item["printed_by"], "admin")
        self.assertEqual(item["reprint_count"], 0)

        connection = HTTPConnection(self.host, self.port)
        connection.request(
            "GET", "/api/qr-requests/" + str(request["id"]) + "/svg",
            headers={"Cookie": cookie},
        )
        response = connection.getresponse()
        svg = response.read().decode("utf-8")
        self.assertEqual(response.status, 200)
        self.assertIn("image/svg+xml", response.getheader("Content-Type", ""))
        self.assertIn("<svg", svg)
        connection.close()

    def test_qr_requests_and_printable_labels_are_department_scoped(self):
        admin_cookie, admin_csrf = self.authenticate()
        status, asset, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "ICU-QR-PRIVATE", "name": "ICU Ventilator", "category": "Ventilator",
             "department": "ICU", "risk_level": "high", "pm_interval_days": 30},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        status, request, _ = self.request(
            "POST", "/api/qr-requests",
            {"asset_id": asset["id"], "quantity": 2, "priority": "normal"},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)

        head_cookie, head_csrf = self.authenticate("head", "department head password")
        status, queue, _ = self.request("GET", "/api/qr-requests", cookie=head_cookie)
        self.assertEqual(status, 200)
        self.assertFalse(any(row["id"] == request["id"] for row in queue["requests"]))

        status, _, _ = self.request(
            "POST", "/api/qr-requests",
            {"asset_id": asset["id"], "quantity": 1, "priority": "normal"},
            head_cookie, head_csrf,
        )
        self.assertEqual(status, 404)
        status, _, _ = self.request(
            "GET", "/api/qr-requests/" + str(request["id"]) + "/svg",
            cookie=head_cookie,
        )
        self.assertEqual(status, 404)

    def test_equipment_risk_indicator_is_explainable_and_department_scoped(self):
        admin_cookie, admin_csrf = self.authenticate()
        status, asset, _ = self.request(
            "POST", "/api/assets",
            {"asset_tag": "ICU-RISK-PRIVATE", "name": "ICU Ventilator", "category": "Ventilator",
             "department": "ICU", "risk_level": "high", "pm_interval_days": 30},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        with app.connect_db(self.db_path) as db:
            db.execute(
                "UPDATE assets SET last_maintenance_date='2020-01-01' WHERE id=?",
                (asset["id"],),
            )
        status, _, _ = self.request(
            "POST", "/api/work-orders",
            {"asset_id": asset["id"], "kind": "corrective", "description": "Unplanned repair"},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)

        status, result, _ = self.request(
            "GET", "/api/ai/risk?asset_id=" + str(asset["id"]),
            cookie=admin_cookie,
        )
        self.assertEqual(status, 200)
        assessment = result["assessment"]
        self.assertEqual(assessment["method_type"], "transparent_rule_based_heuristic")
        self.assertFalse(assessment["is_failure_probability"])
        self.assertTrue(assessment["advisory_only"])
        self.assertEqual(assessment["risk_band"], "high")
        self.assertTrue(any(factor["code"] == "pm_overdue" for factor in assessment["factors"]))
        self.assertTrue(any(factor["code"] == "corrective_history" for factor in assessment["factors"]))

        head_cookie, _ = self.authenticate("head", "department head password")
        status, _, _ = self.request(
            "GET", "/api/ai/risk?asset_id=" + str(asset["id"]),
            cookie=head_cookie,
        )
        self.assertEqual(status, 403)  # The department-head role has no recommendations:read permission.
        with app.connect_db(self.db_path) as db:
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("icu-biomed", app.hash_password("icu biomedical password"), "biomedical_engineer", "ICU", app.utc_now()),
            )
        icu_cookie, _ = self.authenticate("icu-biomed", "icu biomedical password")
        status, _, _ = self.request(
            "GET", "/api/ai/risk?asset_id=" + str(asset["id"]),
            cookie=icu_cookie,
        )
        self.assertEqual(status, 200)

        with app.connect_db(self.db_path) as db:
            db.execute(
                "INSERT INTO users(username,password_hash,role,department,created_at) VALUES (?,?,?,?,?)",
                ("risk-ward-biomed", app.hash_password("risk ward biomedical password"), "biomedical_engineer", "Ward", app.utc_now()),
            )
        ward_cookie, _ = self.authenticate("risk-ward-biomed", "risk ward biomedical password")
        status, _, _ = self.request(
            "GET", "/api/ai/risk?asset_id=" + str(asset["id"]),
            cookie=ward_cookie,
        )
        self.assertEqual(status, 404)

        status, _, _ = self.request(
            "GET", "/api/ai/risk?asset_id=not-a-number",
            cookie=icu_cookie,
        )
        self.assertEqual(status, 400)

    def test_database_migrations_are_versioned_idempotent_and_preserve_users(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "migration.sqlite3")
            app.initialize_database(path)
            with app.connect_db(path) as db:
                db.execute(
                    "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                    ("existing-admin", app.hash_password("existing administrator password"), "administrator", app.utc_now()),
                )
                db.execute("DROP TABLE sessions")
                db.execute("PRAGMA user_version = 0")

            app.initialize_database(path)
            app.initialize_database(path)
            with app.connect_db(path) as db:
                version = db.execute("PRAGMA user_version").fetchone()[0]
                user = db.execute("SELECT username FROM users WHERE username='existing-admin'").fetchone()
                session_table = db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='sessions'"
                ).fetchone()
            self.assertEqual(version, 1)
            self.assertEqual(user["username"], "existing-admin")
            self.assertIsNotNone(session_table)


    def test_logout_revokes_the_server_side_session(self):
        cookie, csrf = self.authenticate()
        status, _, _ = self.request("GET", "/api/assets", cookie=cookie)
        self.assertEqual(status, 200)

        status, _, _ = self.request("POST", "/api/logout", {}, cookie, csrf)
        self.assertEqual(status, 200)
        status, response, _ = self.request("GET", "/api/assets", cookie=cookie)
        self.assertEqual(status, 401)
        self.assertEqual(response["error"], "Authentication required")


    def test_expired_server_side_session_is_rejected(self):
        cookie, _ = self.authenticate()
        with app.connect_db(self.db_path) as db:
            db.execute("UPDATE sessions SET expires_at=0 WHERE username='admin'")
        status, response, _ = self.request("GET", "/api/assets", cookie=cookie)
        self.assertEqual(status, 401)
        self.assertEqual(response["error"], "Authentication required")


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


    def test_qr_and_ai_routes_follow_complete_role_matrix(self):
        admin_cookie, admin_csrf = self.authenticate()
        asset_id = self.create_asset(admin_cookie, admin_csrf, "AUTH-MATRIX-QR")

        status, created, _ = self.request(
            "POST", "/api/qr-requests",
            {"asset_id": asset_id, "quantity": 1, "priority": "normal"},
            admin_cookie, admin_csrf,
        )
        self.assertEqual(status, 201)
        request_id = created["id"]

        credentials = {
            "administrator": ("admin", "correct horse battery staple"),
            "biomedical_engineer": ("engineer", "biomedical engineer password"),
            "technician": ("technician", "technician account password"),
            "department_head": ("head", "department head password"),
        }
        risk_allowed = {"administrator", "biomedical_engineer", "technician"}

        for role, (username, password) in credentials.items():
            cookie, csrf = self.authenticate(username, password)
            with self.subTest(role=role, route="GET /api/qr-requests"):
                status, _, _ = self.request("GET", "/api/qr-requests", cookie=cookie)
                self.assertEqual(status, 200)
            with self.subTest(role=role, route="GET /api/ai/risk"):
                status, _, _ = self.request(
                    "GET", "/api/ai/risk?asset_id=" + str(asset_id), cookie=cookie
                )
                self.assertEqual(status, 200 if role in risk_allowed else 403)
            with self.subTest(role=role, route="POST /api/qr-requests"):
                status, _, _ = self.request(
                    "POST", "/api/qr-requests",
                    {"asset_id": asset_id, "quantity": 1, "priority": "normal"},
                    cookie, csrf,
                )
                self.assertEqual(status, 201)
            with self.subTest(role=role, route="PATCH /api/qr-requests/{id}"):
                status, _, _ = self.request(
                    "PATCH", "/api/qr-requests/" + str(request_id),
                    {"action": "approve"}, cookie, csrf,
                )
                self.assertEqual(status, 200 if role == "administrator" else 403)
            with self.subTest(role=role, route="PATCH /api/users/{username}"):
                status, _, _ = self.request(
                    "PATCH", "/api/users/engineer",
                    {"department": "Ward"}, cookie, csrf,
                )
                self.assertEqual(status, 200 if role == "administrator" else 403)
            with self.subTest(role=role, route="GET /api/qr-requests/{id}/svg"):
                connection = HTTPConnection(self.host, self.port)
                connection.request(
                    "GET", "/api/qr-requests/" + str(request_id) + "/svg",
                    headers={"Cookie": cookie},
                )
                response = connection.getresponse()
                svg = response.read()
                content_type = response.getheader("Content-Type", "")
                connection.close()
                self.assertEqual(response.status, 200)
                self.assertIn("image/svg+xml", content_type)
                self.assertIn(b"<svg", svg)

        unauthenticated_gets = (
            "/api/session", "/api/assets", "/api/work-orders", "/api/parts",
            "/api/reports", "/api/recommendations", "/api/qr-requests",
            "/api/ai/risk?asset_id=" + str(asset_id), "/api/users", "/api/audit",
            "/api/qr-requests/" + str(request_id) + "/svg",
        )
        for path in unauthenticated_gets:
            with self.subTest(method="GET", path=path, authentication="missing"):
                status, _, _ = self.request("GET", path)
                self.assertEqual(status, 401)

        unauthenticated_writes = (
            ("POST", "/api/logout"), ("POST", "/api/users"), ("POST", "/api/assets"),
            ("POST", "/api/work-orders"), ("POST", "/api/parts"),
            ("POST", "/api/qr-requests"),
            ("PATCH", "/api/users/engineer"),
            ("PATCH", "/api/qr-requests/" + str(request_id)),
            ("PATCH", "/api/work-orders/1"), ("PATCH", "/api/parts/1"),
        )
        for method, path in unauthenticated_writes:
            with self.subTest(method=method, path=path, authentication="missing"):
                status, _, _ = self.request(method, path, {})
                self.assertEqual(status, 401)

        for method, path, payload in (
            ("GET", "/api/qr-requests", None),
            ("GET", "/api/ai/risk?asset_id=" + str(asset_id), None),
            ("POST", "/api/qr-requests", {"asset_id": asset_id, "quantity": 1, "priority": "normal"}),
            ("PATCH", "/api/qr-requests/" + str(request_id), {"action": "approve"}),
        ):
            with self.subTest(method=method, path=path, authentication="missing"):
                status, _, _ = self.request(method, path, payload)
                self.assertEqual(status, 401)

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


    def test_management_lists_return_bounded_pages_and_total_metadata(self):
        cookie, csrf = self.authenticate()
        asset_ids = [
            self.create_asset(cookie, csrf, "PAGE-A"),
            self.create_asset(cookie, csrf, "PAGE-B"),
        ]
        _, part_a, _ = self.request(
            "POST", "/api/parts",
            {"sku": "PAGE-PART-A", "name": "Page part A", "quantity_on_hand": 2, "department": "Ward"},
            cookie, csrf,
        )
        _, part_b, _ = self.request(
            "POST", "/api/parts",
            {"sku": "PAGE-PART-B", "name": "Page part B", "quantity_on_hand": 2, "department": "Ward"},
            cookie, csrf,
        )
        for asset_id in asset_ids:
            status, _, _ = self.request(
                "POST", "/api/work-orders",
                {"asset_id": asset_id, "kind": "corrective", "description": "Pagination test"},
                cookie, csrf,
            )
            self.assertEqual(status, 201)
        with app.connect_db(self.db_path) as db:
            db.execute("UPDATE assets SET active=0 WHERE id=?", (asset_ids[1],))

        pages = [
            ("/api/assets", "assets", "asset_tag", False),
            ("/api/work-orders", "work_orders", "id", True),
            ("/api/parts", "parts", "name", False),
            ("/api/users", "users", "username", False),
            ("/api/audit", "events", "id", True),
        ]
        for path, key, unique_field, descending in pages:
            with self.subTest(path=path):
                first_status, first, _ = self.request("GET", f"{path}?limit=1&offset=0", cookie=cookie)
                second_status, second, _ = self.request("GET", f"{path}?limit=1&offset=1", cookie=cookie)
                self.assertEqual(first_status, 200)
                self.assertEqual(second_status, 200)
                self.assertEqual(first["pagination"]["limit"], 1)
                self.assertEqual(first["pagination"]["offset"], 0)
                self.assertGreater(first["pagination"]["total"], 1)
                self.assertTrue(first["pagination"]["has_more"])
                self.assertEqual(second["pagination"]["offset"], 1)
                if descending:
                    self.assertGreater(first[key][0][unique_field], second[key][0][unique_field])
                else:
                    self.assertLess(first[key][0][unique_field], second[key][0][unique_field])

        default_page = self.request("GET", "/api/assets", cookie=cookie)[1]["pagination"]
        self.assertEqual(default_page["limit"], app.DEFAULT_PAGE_SIZE)
        status, active_assets, _ = self.request(
            "GET", "/api/assets?active=true&limit=100", cookie=cookie
        )
        self.assertEqual(status, 200)
        self.assertNotIn(asset_ids[1], [asset["id"] for asset in active_assets["assets"]])
        with app.connect_db(self.db_path) as db:
            active_count = db.execute("SELECT COUNT(*) FROM assets WHERE active=1").fetchone()[0]
        self.assertEqual(active_assets["pagination"]["total"], active_count)
        parts_page = self.request("GET", "/api/parts?limit=100", cookie=cookie)[1]["parts"]
        self.assertIn(part_a["id"], [part["id"] for part in parts_page])
        self.assertIn(part_b["id"], [part["id"] for part in parts_page])


    def test_pagination_rejects_invalid_limits_and_offsets(self):
        cookie, _ = self.authenticate()
        for query in ("limit=0", "limit=101", "limit=invalid", "offset=-1", "offset=invalid", "offset=1000001"):
            with self.subTest(query=query):
                status, response, _ = self.request("GET", f"/api/assets?{query}", cookie=cookie)
                self.assertEqual(status, 400)
                self.assertIn("error", response)


if __name__ == "__main__":
    unittest.main()
