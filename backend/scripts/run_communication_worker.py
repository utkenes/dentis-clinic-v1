"""
Dentis Clinic — Communication Worker Runner Script.

Executes scheduled automation passes, processes queued messages,
and recovers stale processing tasks.
Usage:
    python scripts/run_communication_worker.py --once
"""

import sys
import argparse
from app.db.session import veritabani_oturumu_al
from app.services import communication_scheduler_service


def run_worker_pass():
    print("[Communication Worker] Starting worker pass...")
    db_gen = veritabani_oturumu_al()
    db = next(db_gen)

    try:
        processed_count = communication_scheduler_service.run_scheduled_automation_pass(db)
        print(f"[Communication Worker] Pass completed cleanly. Processed {processed_count} messages.")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dentis Clinic Communication Worker")
    parser.add_argument("--once", action="store_true", help="Run a single automation pass and exit")
    args = parser.parse_args()

    run_worker_pass()
