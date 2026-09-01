"""
Cross-platform PostgreSQL Database Backup Script.
Usage: python scripts/backup_db.py [--output-dir ./backups]
"""

import os
import sys
import argparse
from datetime import datetime
import subprocess

def main():
    parser = argparse.ArgumentParser(description="Dentis Clinic PostgreSQL Backup")
    parser.add_argument("--output-dir", default="./backups", help="Directory to store backup dumps")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"dentis_clinic_backup_{timestamp}.sql"
    output_path = os.path.join(args.output_dir, backup_filename)

    db_user = os.environ.get("POSTGRES_USER", "postgres")
    db_password = os.environ.get("POSTGRES_PASSWORD", "postgres")
    db_host = os.environ.get("POSTGRES_HOST", "localhost")
    db_port = os.environ.get("POSTGRES_PORT", "5432")
    db_name = os.environ.get("POSTGRES_DB", "dentis_clinic")

    cmd = [
        "pg_dump",
        "-h", db_host,
        "-p", db_port,
        "-U", db_user,
        "-F", "c",
        "-b",
        "-v",
        "-f", output_path,
        db_name,
    ]

    env = os.environ.copy()
    env["PGPASSWORD"] = db_password

    print(f"Starting PostgreSQL database backup to {output_path}...")
    try:
        res = subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
        print(f"SUCCESS: Backup completed. Backup file created at: {output_path}")
    except FileNotFoundError:
        print("pg_dump binary not found in PATH. In Docker, run:")
        print(f"docker exec -t dentis-postgres pg_dump -U {db_user} -F c {db_name} > {output_path}")
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Backup failed: {e.stderr}")
        sys.exit(1)

if __name__ == "__main__":
    main()
