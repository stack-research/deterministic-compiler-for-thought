"""Deterministic build fingerprint."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Any

from dct import canonical_json
from dct.version import VERSION


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def compute_fingerprint(project_root: Path | None = None) -> dict[str, Any]:
    """Compute deterministic fingerprint from runtime + lockfile + schema + version."""
    root = project_root or _project_root()
    uv_lock_path = root / "uv.lock"
    schema_path = root / "schemas" / "ir.schema.json"
    lock_bytes = uv_lock_path.read_bytes() if uv_lock_path.exists() else b""
    schema_bytes = schema_path.read_bytes() if schema_path.exists() else b""

    payload = {
        "python_version": (
            f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        ),
        "uv_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "ir_schema_sha256": hashlib.sha256(schema_bytes).hexdigest(),
        "dct_version": VERSION,
    }

    payload["fingerprint_sha256"] = hashlib.sha256(
        canonical_json.dumps_bytes(payload)
    ).hexdigest()
    return payload
