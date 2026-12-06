import argparse
import os
import sqlite3
import sys

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


def get_database_path():
    return Path(
        os.environ.get(
            "DATABASE_PATH",
            str(BASE_DIR / "instance" / "finance.db")
        )
    )


def get_backup_directory():
    return Path(
        os.environ.get(
            "BACKUP_DIR",
            str(BASE_DIR / "backups")
        )
    )


# Создание резервной копии
def create_backup():

    database = get_database_path()
    backup_directory = get_backup_directory()

    if not database.exists():
        raise FileNotFoundError(
            f"Database not found: {database}"
        )

    backup_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    backup_file = (
        backup_directory /
        f"finance_{timestamp}.sqlite3"
    )

    with closing(sqlite3.connect(database)) as source:

        with closing(sqlite3.connect(backup_file)) as destination:

            source.backup(destination)

    # Проверка целостности копии
    with closing(sqlite3.connect(backup_file)) as connection:

        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

    if result != "ok":
        backup_file.unlink(missing_ok=True)
        raise RuntimeError("Backup integrity check failed")

    print(f"Backup created: {backup_file}")
    print("Integrity check: OK")

    return backup_file


# Восстановление данных
def restore_backup(backup_file):

    backup_file = Path(backup_file)
    database = get_database_path()

    if not backup_file.is_file():
        raise FileNotFoundError(
            f"Backup not found: {backup_file}"
        )

    database.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_database = database.with_name(
        database.name + ".restore_tmp"
    )

    temporary_database.unlink(missing_ok=True)

    with closing(sqlite3.connect(backup_file)) as source:

        with closing(
            sqlite3.connect(temporary_database)
        ) as destination:

            source.backup(destination)

    with closing(
        sqlite3.connect(temporary_database)
    ) as connection:

        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

    if result != "ok":
        temporary_database.unlink(missing_ok=True)
        raise RuntimeError("Restored database is invalid")

    os.replace(temporary_database, database)

    print("Database restored successfully")
    print("Integrity check: OK")


def main():

    parser = argparse.ArgumentParser(
        description="Finance Tracker backup utility"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    subparsers.add_parser(
        "backup",
        help="Create database backup"
    )

    restore_parser = subparsers.add_parser(
        "restore",
        help="Restore database from backup"
    )

    restore_parser.add_argument(
        "file",
        help="Path to backup file"
    )

    args = parser.parse_args()

    try:

        if args.command == "backup":
            create_backup()

        elif args.command == "restore":
            restore_backup(args.file)

    except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:

        print(f"Backup error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
