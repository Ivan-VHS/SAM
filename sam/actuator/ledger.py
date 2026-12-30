"""Append-only, hash-chained event ledger for SAM decisions and operations."""
from __future__ import annotations
import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from .models import PactResult

_LEDGER_LOCK = threading.Lock()

def _canonical(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def verify_event_ledger(path: str | Path) -> PactResult[dict[str, Any]]:
    ledger = Path(path)
    if not ledger.exists():
        return PactResult.success({"valid": True, "count": 0, "head_hash": "0" * 64})
    previous = "0" * 64
    count = 0
    try:
        with ledger.open("r", encoding="utf-8") as stream:
            for number, line in enumerate(stream, start=1):
                if not line.strip():
                    continue
                record = json.loads(line)
                if not isinstance(record, dict):
                    return PactResult.failure("LEDGER_RECORD_INVALID", f"Record {number} is not an object.")
                unsigned = dict(record)
                event_hash = unsigned.pop("event_hash", None)
                expected = hashlib.sha256(_canonical(unsigned)).hexdigest()
                if record.get("previous_hash") != previous or event_hash != expected:
                    return PactResult.failure("LEDGER_CHAIN_BROKEN", f"Hash-chain mismatch at event line {number}.")
                previous = event_hash
                count += 1
    except (OSError, json.JSONDecodeError) as exc:
        return PactResult.failure("LEDGER_UNREADABLE", str(exc))
    return PactResult.success({"valid": True, "count": count, "head_hash": previous})

def append_event(
    path: str | Path, event_type: str, payload: dict[str, Any] | None = None, *,
    actor: str = "sam",
) -> PactResult[dict[str, Any]]:
    if not isinstance(event_type, str) or not event_type.strip() or len(event_type) > 96:
        return PactResult.failure("EVENT_TYPE_INVALID", "Event type must be a non-empty string of at most 96 characters.")
    if not isinstance(actor, str) or not actor.strip() or len(actor) > 128:
        return PactResult.failure("EVENT_ACTOR_INVALID", "Actor must be a non-empty string of at most 128 characters.")
    data = payload if isinstance(payload, dict) else {}
    try:
        _canonical(data)
    except (TypeError, ValueError) as exc:
        return PactResult.failure("EVENT_PAYLOAD_INVALID", str(exc))
    ledger = Path(path)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with _LEDGER_LOCK:
        checked = verify_event_ledger(ledger)
        if not checked.ok:
            return PactResult.failure(checked.code, checked.details)
        record: dict[str, Any] = {
            "event_id": uuid.uuid4().hex,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
            "type": event_type.strip(), "actor": actor.strip(), "payload": data,
            "previous_hash": checked.value["head_hash"],
        }
        record["event_hash"] = hashlib.sha256(_canonical(record)).hexdigest()
        encoded = _canonical(record) + b"\n"
        try:
            descriptor = os.open(ledger, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                os.write(descriptor, encoded)
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        except OSError as exc:
            return PactResult.failure("LEDGER_APPEND_FAILED", str(exc))
        return PactResult.success(record)

def read_events(path: str | Path, limit: int = 20) -> PactResult[list[dict[str, Any]]]:
    if not isinstance(limit, int) or limit < 1 or limit > 500:
        return PactResult.failure("EVENT_LIMIT_INVALID", "Event limit must be between 1 and 500.")
    verified = verify_event_ledger(path)
    if not verified.ok:
        return PactResult.failure(verified.code, verified.details)
    ledger = Path(path)
    if not ledger.exists():
        return PactResult.success([])
    try:
        records = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, json.JSONDecodeError) as exc:
        return PactResult.failure("LEDGER_UNREADABLE", str(exc))
    return PactResult.success(list(reversed(records[-limit:])))
