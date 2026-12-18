# SQLite backup and restore

The CMMS database contains user account hashes, equipment and maintenance records, inventory, and audit history. Store backup files in a directory restricted to authorized administrators, protect them with the same controls as the live database, and never commit real database or backup files.

## Create a verified backup

Run from the repository root with Python 3.10 or later:

```powershell
py scripts\backup_restore.py backup path\to\cmms.sqlite3
```

The utility creates a timestamped backup beside the database, uses SQLite's online backup API for a consistent snapshot, verifies database integrity and required MediCore tables, and refuses to overwrite an existing file. To choose another destination:

```powershell
py scripts\backup_restore.py backup path\to\cmms.sqlite3 --output D:\MediCoreBackups\cmms.sqlite3
```

Create and protect the destination directory before running the command. On POSIX systems, newly created backups are restricted to the current user (`0600`); on Windows, the backup inherits the destination directory's access-control permissions.

## Restore a backup

1. Stop the MediCore server and ensure no other process is writing to the database.
2. Keep the backup file and target database on a local filesystem with enough free space for the staged copy and safety backup.
3. Run restore, supplying the explicit overwrite confirmation:

```powershell
py scripts\backup_restore.py restore path\to\verified-backup.sqlite3 path\to\cmms.sqlite3 --confirm-overwrite
```

The utility validates the source, stages and verifies a copy in the target directory, and atomically replaces the target. If a target already exists, it first creates a timestamped `.pre-restore` safety backup; it does not delete or overwrite that backup. If the operation fails before replacement, the original target remains in place. Existing `-wal` or `-shm` sidecar files block restoration and must be investigated rather than deleted by the tool. A missing target can be restored without `--confirm-overwrite`.

Run the test suite after a restore:

```powershell
py -m unittest discover -s tests -v
```

## Limits

This utility does not schedule backups, copy them off-device, encrypt them, or prove that a hospital can recover within a required recovery-time objective. Administrators must define retention, off-site protection, access controls, and regularly perform a restore drill on a separate copy. Do not restore production data into a development environment containing broader user access.
