import os
import stat
import sqlite3
import tempfile
from contextlib import closing
import unittest
from pathlib import Path

import app
from scripts.backup_restore import backup_database, restore_database, validate_database


class DatabaseBackupRestoreTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.source = self.root / "source.sqlite3"
        self.target = self.root / "target.sqlite3"
        app.initialize_database(str(self.source))
        with app.connect_db(str(self.source)) as database:
            database.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                ("backup-user", app.hash_password("backup user password"), "administrator", app.utc_now()),
            )

    def tearDown(self):
        self.temp_dir.cleanup()

    def user_names(self, path):
        with app.connect_db(str(path)) as database:
            return [
                row["username"]
                for row in database.execute("SELECT username FROM users ORDER BY username")
            ]

    def test_backup_is_consistent_and_never_overwrites_destination(self):
        backup = backup_database(self.source, self.target)
        self.assertEqual(self.user_names(backup), ["backup-user"])
        validate_database(backup)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o600)
        with self.assertRaises(FileExistsError):
            backup_database(self.source, self.target)
        self.assertEqual(self.user_names(self.target), ["backup-user"])

    def test_restore_requires_confirmation_and_preserves_existing_database(self):
        backup = backup_database(self.source, self.root / "backup.sqlite3")
        with app.connect_db(str(self.target)) as database:
            database.executescript(app.SCHEMA)
            database.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES (?,?,?,?)",
                ("target-user", app.hash_password("target user password"), "administrator", app.utc_now()),
            )

        with self.assertRaises(PermissionError):
            restore_database(backup, self.target)
        self.assertEqual(self.user_names(self.target), ["target-user"])

        safety_backup = restore_database(backup, self.target, confirm_overwrite=True)
        self.assertIsNotNone(safety_backup)
        self.assertEqual(self.user_names(safety_backup), ["target-user"])
        self.assertEqual(self.user_names(self.target), ["backup-user"])
        validate_database(self.target)

    def test_restore_to_new_target_and_reject_unrelated_or_corrupt_sources(self):
        backup = backup_database(self.source, self.root / "backup.sqlite3")
        restored = self.root / "new-target.sqlite3"
        self.assertIsNone(restore_database(backup, restored))
        self.assertEqual(self.user_names(restored), ["backup-user"])

        unrelated = self.root / "unrelated.sqlite3"
        with closing(sqlite3.connect(unrelated)) as connection:
            connection.execute("CREATE TABLE unrelated (value TEXT)")
        with self.assertRaises(ValueError):
            validate_database(unrelated)
        with self.assertRaises(ValueError):
            restore_database(unrelated, restored, confirm_overwrite=True)
        self.assertEqual(self.user_names(restored), ["backup-user"])

        corrupt = self.root / "corrupt.sqlite3"
        corrupt.write_bytes(b"not a SQLite database")
        with self.assertRaises(sqlite3.DatabaseError):
            validate_database(corrupt)

    def test_restore_refuses_sqlite_sidecar_files(self):
        backup = backup_database(self.source, self.root / "backup.sqlite3")
        self.target.touch()
        Path(f"{self.target}-wal").touch()
        with self.assertRaises(RuntimeError):
            restore_database(backup, self.target, confirm_overwrite=True)
        self.assertTrue(self.target.exists())


if __name__ == "__main__":
    unittest.main()
