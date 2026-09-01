"""
Cross-platform PostgreSQL Database Restore Script.
Usage: python scripts/restore_db.py --file ./backups/dentis_clinic_backup_20260901.sql
"""

import os
import sys
import argparse
import subprocess

def main():
    parser = argparse.ArgumentParser(description="Dentis Clinic PostgreSQL Restore")
    parser.add_argument("--file", required=True, help="Path to .sql dump file to restore")
    args = parser.parse_args()

    if not os.path.exists(args.file):
        print(f"ERROR: Specified backup file '{args.file}' does not exist.")
        sys.exit(1)

    db_user = os.environ.get("POSTGRES_USER", "postgres")
    db_password = os.environ.get("POSTGRES_PASSWORD", "postgres")
    db_host = os.environ.get("POSTGRES_HOST", "localhost")
    db_port = os.environ.get("POSTGRES_PORT", "5432")
    db_name = os.environ.get("POSTGRES_DB", "dentis_clinic")

    cmd = [
        "pg_restore",
        "-h", db_host,
        "-p", db_port,
        "-U", db_user,
        "-d", db_name,
        "--clean",
        "--if-exists",
        "-v",
        args.file,
    ]

    env = os.environ.copy()
    env["PGPASSWORD"] = db_password

    print(f"Starting PostgreSQL database restore from {args.file} into '{db_name}'...")
    try:
        res = subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
        print(f"SUCCESS: Database restored successfully from {args.file}.")
    except FileNotFoundError:
        print("pg_restore binary not found in PATH. In Docker, run:")
        print(f"docker exec -i dentis-postgres pg_restore -U {db_user} -d {db_name} --clean --if-exists < {args.file}")
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Restore failed: {e.stderr}")
        sys.exit(1)

if __name__ == "__main__":
    main()
