#!/usr/bin/env python3
"""Executa backup online consistente do banco SQLite do VERBUM."""
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from backend.db import VerbumDB


def main():
    db_path = os.environ.get("VERBUM_DB_PATH", os.path.join(ROOT, "backend", "data", "verbum.db"))
    backup_dir = os.environ.get("VERBUM_BACKUP_DIR", os.path.join(ROOT, "backend", "backups"))
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = os.path.join(backup_dir, f"verbum-backup-{ts}.db")
    db = VerbumDB(db_path)
    db.backup_to(dest)
    print(f"BACKUP_CREATED: {dest} ({os.path.getsize(dest)} bytes)")


if __name__ == "__main__":
    main()
