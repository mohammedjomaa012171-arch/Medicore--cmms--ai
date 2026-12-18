#!/usr/bin/env python3
"""Create a consistent SQLite backup and verify it before publishing the file."""

from __future__ import annotations

import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def backup_database(source_path: str | Path, destination_path: str | Path) -> None:
    source = Path(source_path).resolve()
    destination = Path(destination_path).resolve()
    if source == destination:
        raise ValueError("Source and destination must be different files")
    if not source.is_file():
        raise FileNotFoundError(source)
    if not destination.parent.is_dir():
        raise FileNotFoundError(destination.parent)

    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    os.close(descriptor)
    try:
        with closing(sqlite3.connect(source)) as source_db, closing(sqlite3.connect(temporary_name)) as backup_db:
            source_db.backup(backup_db)
            result = backup_db.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise sqlite3.DatabaseError(f"Backup integrity check failed: {result}")
        os.replace(temporary_name, destination)
    finally:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Path to the live CMMS SQLite database")
    parser.add_argument("destination", help="Destination path for the verified backup")
    args = parser.parse_args()
    backup_database(args.source, args.destination)
    print(f"Verified SQLite backup written to {Path(args.destination).resolve()}")


if __name__ == "__main__":
    main()
