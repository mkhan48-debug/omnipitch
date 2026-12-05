#!/usr/bin/env python3
"""Create PostgreSQL backups or verify restore into an explicit disposable database."""

from __future__ import annotations

import argparse
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    backup = subparsers.add_parser("backup")
    backup.add_argument("--database-url", required=True)
    backup.add_argument("--output-dir", type=Path, required=True)
    verify = subparsers.add_parser("verify")
    verify.add_argument("backup", type=Path)
    verify.add_argument("--target-database-url", required=True, help="must name a dedicated empty restore-test database")
    args = parser.parse_args()
    if args.command == "backup":
        args.output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        destination = (args.output_dir / f"omnipitch-{timestamp}.dump").resolve()
        subprocess.run(["pg_dump", "--format=custom", "--no-owner", "--file", str(destination), args.database_url], check=True)
        os.chmod(destination, 0o600)
        print(destination)
        return
    if not args.backup.is_file():
        raise SystemExit("Backup file does not exist")
    if "restore" not in args.target_database_url.lower() and "test" not in args.target_database_url.lower():
        raise SystemExit("Refusing restore verification: target database name must contain 'restore' or 'test'")
    subprocess.run(["pg_restore", "--exit-on-error", "--no-owner", "--dbname", args.target_database_url, str(args.backup.resolve())], check=True)
    print("restore verification completed")


if __name__ == "__main__":
    main()
