#!/usr/bin/env python3
"""Create and safely restore consistent SQLite backups for MediCore CMMS."""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


REQUIRED_TABLES = {"users", "assets", "work_orders", "parts", "audit_log"}


def _readonly_connection(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)


def validate_database(path: str | Path) -> None:
    database = Path(path).resolve()
    if not database.is_file():
        raise FileNotFoundError(f"Database file does not exist: {database}")
    with closing(_readonly_connection(database)) as connection:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            detail = integrity[0] if integrity else "no integrity result"
            raise ValueError(f"Database integrity check failed: {detail}")
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        missing = REQUIRED_TABLES - tables
        if missing:
            raise ValueError(
                "Database is missing required MediCore tables: "
                + ", ".join(sorted(missing))
            )


def _backup_to_new_file(source: Path, destination: Path) -> Path:
    source = source.resolve(strict=True)
    destination = destination.resolve()
    if source == destination:
        raise ValueError("Source and destination must be different files")
    if not destination.parent.is_dir():
        raise FileNotFoundError(f"Destination directory does not exist: {destination.parent}")
    validate_database(source)

    created_destination = False
    try:
        with destination.open("xb"):
            created_destination = True
        if os.name == "posix":
            os.chmod(destination, 0o600)
        with closing(_readonly_connection(source)) as source_connection:
            with closing(sqlite3.connect(destination)) as destination_connection:
                source_connection.backup(destination_connection)
        validate_database(destination)
        return destination
    except Exception:
        if created_destination:
            destination.unlink(missing_ok=True)
        raise


def _available_name(path: Path) -> Path:
    if not path.exists():
        return path
    suffix = 1
    while True:
        candidate = path.with_name(f"{path.stem}.{suffix}{path.suffix}")
        if not candidate.exists():
            return candidate
        suffix += 1


def default_backup_path(source: str | Path) -> Path:
    database = Path(source).resolve(strict=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidate = database.with_name(f"{database.name}.backup.{timestamp}.sqlite3")
    return _available_name(candidate)


def backup_database(source: str | Path, destination: str | Path | None = None) -> Path:
    source_path = Path(source).resolve(strict=True)
    destination_path = (
        Path(destination).resolve()
        if destination is not None
        else default_backup_path(source_path)
    )
    return _backup_to_new_file(source_path, destination_path)


def _pre_restore_backup_path(target: Path) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidate = target.with_name(f"{target.name}.pre-restore.{timestamp}.sqlite3")
    return _available_name(candidate)


def restore_database(
    source: str | Path,
    target: str | Path,
    *,
    confirm_overwrite: bool = False,
) -> Path | None:
    backup = Path(source).resolve(strict=True)
    database = Path(target).resolve()
    if backup == database:
        raise ValueError("Backup and target must be different files")
    if not database.parent.is_dir():
        raise FileNotFoundError(f"Target directory does not exist: {database.parent}")
    validate_database(backup)

    if database.exists() and not confirm_overwrite:
        raise PermissionError(
            "Target already exists; pass --confirm-overwrite to create a safety backup and restore"
        )
    if not database.exists() and (Path(f"{database}-wal").exists() or Path(f"{database}-shm").exists()):
        raise RuntimeError("SQLite sidecar files exist; stop the application and inspect the target before restoring")
    if database.exists() and (Path(f"{database}-wal").exists() or Path(f"{database}-shm").exists()):
        raise RuntimeError("SQLite sidecar files exist; stop the application and checkpoint the database before restoring")

    safety_backup = None
    if database.exists():
        safety_backup = backup_database(database, _pre_restore_backup_path(database))

    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{database.name}.restore-",
        suffix=".sqlite3",
        dir=database.parent,
    )
    os.close(file_descriptor)
    staged = Path(temporary_name)
    try:
        with closing(_readonly_connection(backup)) as source_connection:
            with closing(sqlite3.connect(staged)) as staged_connection:
                source_connection.backup(staged_connection)
        validate_database(staged)
        staged.replace(database)
    finally:
        staged.unlink(missing_ok=True)
    return safety_backup


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Safely back up or restore a MediCore SQLite database.")
    commands = parser.add_subparsers(dest="command", required=True)
    backup = commands.add_parser("backup", help="Create a new consistent backup without overwriting files.")
    backup.add_argument("database", type=Path, help="Path to the live CMMS SQLite database")
    backup.add_argument("--output", type=Path, help="Backup destination (default: timestamped beside the database)")
    restore = commands.add_parser("restore", help="Restore a validated backup to a database file.")
    restore.add_argument("backup", type=Path, help="Path to a validated backup file")
    restore.add_argument("database", type=Path, help="Target database path")
    restore.add_argument(
        "--confirm-overwrite",
        action="store_true",
        help="Required when replacing an existing target; a safety backup is created automatically",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "backup":
            created = backup_database(arguments.database, arguments.output)
            print(f"Backup created and verified: {created}")
        else:
            safety_backup = restore_database(
                arguments.backup,
                arguments.database,
                confirm_overwrite=arguments.confirm_overwrite,
            )
            if safety_backup:
                print(f"Previous database preserved at: {safety_backup}")
            print(f"Database restored and verified: {arguments.database.resolve()}")
    except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:
        print(f"Database operation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
