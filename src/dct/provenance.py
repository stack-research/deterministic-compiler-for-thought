"""Tamper-evident provenance chain handling."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from dct import canonical_json


def sha256_bytes(data: bytes) -> str:
    """Return hex SHA-256 of bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Return hex SHA-256 of file bytes."""
    return sha256_bytes(path.read_bytes())


def write_sha256(path: Path, digest: str) -> None:
    """Write digest with newline terminator."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{digest}\n", encoding="utf-8")


def _last_entry_hash(log_path: Path) -> str:
    if not log_path.exists():
        return ""

    lines = [line for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        return ""

    last = json.loads(lines[-1])
    return str(last.get("entry_sha256", ""))


def append_provenance_entry(
    log_path: Path,
    stage: str,
    artifact_path: str,
    artifact_sha256: str,
    fingerprint: dict[str, Any],
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Append a deterministic, hash-chained provenance entry."""
    previous = _last_entry_hash(log_path)
    base_entry: dict[str, Any] = {
        "stage": stage,
        "artifact_path": artifact_path,
        "artifact_sha256": artifact_sha256,
        "previous_entry_sha256": previous,
        "fingerprint": fingerprint,
        "details": details or {},
    }

    entry_sha256 = sha256_bytes(canonical_json.dumps_bytes(base_entry))
    entry = dict(base_entry)
    entry["entry_sha256"] = entry_sha256

    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(canonical_json.dumps(entry))

    return entry


def load_provenance(log_path: Path) -> list[dict[str, Any]]:
    """Load provenance entries from JSONL."""
    if not log_path.exists():
        return []

    entries: list[dict[str, Any]] = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped:
            entries.append(json.loads(stripped))
    return entries


def verify_provenance_chain(entries: list[dict[str, Any]]) -> list[str]:
    """Return chain validation errors (empty list means valid)."""
    errors: list[str] = []
    previous = ""

    for index, entry in enumerate(entries):
        expected_previous = entry.get("previous_entry_sha256", "")
        if expected_previous != previous:
            errors.append(
                f"entry {index}: previous hash mismatch (expected '{previous}', got '{expected_previous}')."
            )

        candidate = dict(entry)
        entry_hash = str(candidate.pop("entry_sha256", ""))
        calculated = sha256_bytes(canonical_json.dumps_bytes(candidate))
        if entry_hash != calculated:
            errors.append(
                f"entry {index}: entry hash mismatch (expected '{calculated}', got '{entry_hash}')."
            )

        previous = entry_hash

    return errors
