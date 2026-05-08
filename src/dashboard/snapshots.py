"""Daily snapshot manager — persists performance summaries to disk."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

SNAPSHOT_DIR = Path(__file__).parent.parent.parent / "snapshots"


def save(summary: dict[str, Any], account_id: str, date_range: str) -> None:
    SNAPSHOT_DIR.mkdir(exist_ok=True)
    today = date.today().isoformat()
    path = SNAPSHOT_DIR / f"{today}_{account_id}.json"
    payload = {
        "date": today,
        "saved_at": datetime.now().isoformat(),
        "account_id": account_id,
        "date_range": date_range,
        "summary": summary,
    }
    with open(path, "w") as f:
        json.dump(payload, f, indent=2, default=str)


def load_all() -> list[dict[str, Any]]:
    if not SNAPSHOT_DIR.exists():
        return []
    snapshots = []
    for p in sorted(SNAPSHOT_DIR.glob("*.json")):
        try:
            with open(p) as f:
                snapshots.append(json.load(f))
        except Exception:
            pass
    return snapshots
