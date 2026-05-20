#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from common import ensure_dir

BANGKOK = timezone(timedelta(hours=7))


def run(cmd: list[str], cwd: Path) -> str:
    result = subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def load_state(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def write_state(path: Path, state: dict) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Run project secretary ingest once per Bangkok day")
    ap.add_argument("--root", default=".", help="Repository root")
    ap.add_argument("--force", action="store_true", help="Run even if today already succeeded")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    today = datetime.now(BANGKOK).date().isoformat()
    state_path = root / "data" / "daily_ingest_state.json"
    state = load_state(state_path)

    if not args.force and state.get("last_success_date") == today:
        print(json.dumps({
            "status": "skipped",
            "reason": "already_ran_today",
            "date": today,
            "last_success_at": state.get("last_success_at"),
        }, ensure_ascii=False, indent=2))
        return

    parse_output = run([sys.executable, "scripts/parse_line_exports.py", "--input", "raw/line-exports", "--output", "data"], root)
    generate_output = run([sys.executable, "scripts/generate_first_pass.py", "--messages", "data/normalized_messages.jsonl", "--out", "."], root)

    parsed_summary_path = root / "data" / "parsed_summary.json"
    parsed_summary = json.loads(parsed_summary_path.read_text(encoding="utf-8")) if parsed_summary_path.exists() else {}
    now = datetime.now(BANGKOK).isoformat(timespec="seconds")
    state = {
        "last_success_date": today,
        "last_success_at": now,
        "message_count": parsed_summary.get("message_count"),
        "source_count": parsed_summary.get("source_count"),
        "skipped_sources": parsed_summary.get("skipped_sources", []),
    }
    write_state(state_path, state)

    print(json.dumps({
        "status": "ran",
        "date": today,
        "completed_at": now,
        "parse": json.loads(parse_output),
        "generate": generate_output,
        "state_path": str(state_path),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
