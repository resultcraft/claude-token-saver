#!/usr/bin/env python3
"""Track Claude Code transcript token counts without retaining conversation text."""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DATA_DIR = Path.home() / ".claude" / "token-saver" / "sessions"
TOKEN_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
)


def nonnegative_int(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def transcript_totals(path: Path) -> dict[str, int]:
    totals = {field: 0 for field in TOKEN_FIELDS}
    with path.open("rb") as transcript:
        for line_number, line in enumerate(transcript, start=1):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                # Claude may still be writing the final line when the Stop hook runs.
                if not line.endswith(b"\n"):
                    continue
                raise ValueError(f"Invalid JSON in transcript at line {line_number}") from None
            if not isinstance(entry, dict):
                continue
            message = entry.get("message")
            usage = message.get("usage") if isinstance(message, dict) else None
            if not isinstance(usage, dict):
                usage = entry.get("usage")
            if not isinstance(usage, dict):
                continue
            for field in TOKEN_FIELDS:
                totals[field] += nonnegative_int(usage.get(field))
    return totals


def session_file(session_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,200}", session_id):
        raise ValueError("Invalid or missing session_id in hook input")
    return DATA_DIR / f"{session_id}.json"


def record_session(payload: dict[str, Any]) -> None:
    session_id = payload.get("session_id")
    transcript_path = payload.get("transcript_path")
    if not isinstance(session_id, str) or not isinstance(transcript_path, str):
        raise ValueError("Hook input must include session_id and transcript_path")

    totals = transcript_totals(Path(transcript_path))
    record = {
        "session_id": session_id,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        **totals,
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    target = session_file(session_id)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(record) + "\n", encoding="utf-8")
    os.replace(temporary, target)


def report(limit: int = 10) -> None:
    if not DATA_DIR.exists():
        print("No usage recorded yet. Token counts are saved after Claude Code responses.")
        return
    records: list[dict[str, Any]] = []
    for path in DATA_DIR.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            print(f"Skipping unreadable usage record {path.name}: {error}", file=sys.stderr)
            continue
        if isinstance(data, dict):
            records.append(data)
    records.sort(key=lambda item: str(item.get("updated_at", "")), reverse=True)
    if not records:
        print("No usage recorded yet. Token counts are saved after Claude Code responses.")
        return

    print("Recent Claude Code sessions (token volume; not a cost estimate)")
    for item in records[:limit]:
        input_tokens = nonnegative_int(item.get("input_tokens"))
        output_tokens = nonnegative_int(item.get("output_tokens"))
        cache_read = nonnegative_int(item.get("cache_read_input_tokens"))
        cache_write = nonnegative_int(item.get("cache_creation_input_tokens"))
        total = input_tokens + output_tokens + cache_read + cache_write
        session_id = str(item.get("session_id", "unknown"))
        updated_at = str(item.get("updated_at", "unknown"))
        print(
            f"{session_id} | total {total:,} | input {input_tokens:,} | "
            f"output {output_tokens:,} | cache read {cache_read:,} | "
            f"cache write {cache_write:,} | updated {updated_at}"
        )


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"hook", "report"}:
        print("Usage: token_usage.py hook|report", file=sys.stderr)
        return 2
    try:
        if sys.argv[1] == "hook":
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise ValueError("Hook input must be a JSON object")
            record_session(payload)
        else:
            report()
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"claude-token-saver: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
