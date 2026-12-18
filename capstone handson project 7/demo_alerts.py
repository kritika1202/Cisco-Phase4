"""Back up SQLite and add or remove only the explicitly marked demo alerts."""

import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


MARKERS = tuple(f"[NetPulse H7 demo {number}] simulated alert" for number in range(1, 5))


def run(database: Path, action: str) -> tuple[Path, int]:
    if not database.is_file():
        raise FileNotFoundError(f"Database does not exist: {database}")
    backup = database.with_name(f"{database.name}.backup-{uuid4().hex}")
    with sqlite3.connect(database) as source, sqlite3.connect(backup) as destination:
        source.backup(destination)

    with sqlite3.connect(database) as connection:
        connection.execute("BEGIN IMMEDIATE")
        if action == "seed":
            devices = [row[0] for row in connection.execute(
                "SELECT device_id FROM devices ORDER BY device_id LIMIT 2"
            )]
            if not devices:
                raise ValueError("At least one existing device is required; run seed.py first.")
            inserted = 0
            for index, marker in enumerate(MARKERS):
                if index >= 2 and len(devices) < 2:
                    continue
                exists = connection.execute(
                    "SELECT 1 FROM alerts WHERE message = ?", (marker,),
                ).fetchone()
                if not exists:
                    connection.execute(
                        "INSERT INTO alerts (device_id, message, timestamp) VALUES (?, ?, ?)",
                        (devices[index // 2], marker,
                         datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")),
                    )
                    inserted += 1
            return backup, inserted
        if action == "cleanup":
            placeholders = ",".join("?" for _ in MARKERS)
            cursor = connection.execute(
                f"DELETE FROM alerts WHERE message IN ({placeholders})", MARKERS,
            )
            return backup, cursor.rowcount
        raise ValueError(f"Unknown action: {action}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seed", "cleanup"))
    args = parser.parse_args()
    backup_path, count = run(Path("netpulse.db"), args.action)
    print(f"Backup: {backup_path}; {args.action} rows: {count}")
