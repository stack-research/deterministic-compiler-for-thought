"""Canonical JSON serialization for deterministic artifacts."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any

_SEPARATORS = (",", ":")


class CanonicalJSONError(ValueError):
    """Raised when data is outside the deterministic canonical JSON subset."""


def _normalize(obj: Any) -> Any:
    """Normalize and validate payloads before canonical serialization."""
    if obj is None or isinstance(obj, (bool, int)):
        return obj

    if isinstance(obj, str):
        return unicodedata.normalize("NFC", obj)

    if isinstance(obj, float):
        raise CanonicalJSONError("float values are not allowed in canonical JSON")

    if isinstance(obj, list):
        return [_normalize(item) for item in obj]

    if isinstance(obj, tuple):
        return [_normalize(item) for item in obj]

    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for key, value in obj.items():
            if not isinstance(key, str):
                raise CanonicalJSONError(
                    f"non-string dict key in canonical JSON: {type(key).__name__}"
                )
            normalized_key = unicodedata.normalize("NFC", key)
            if normalized_key in out:
                raise CanonicalJSONError(
                    f"duplicate key after NFC normalization: {normalized_key!r}"
                )
            out[normalized_key] = _normalize(value)
        return out

    raise CanonicalJSONError(f"unsupported type for canonical JSON: {type(obj).__name__}")


def dumps(obj: Any) -> str:
    """Serialize an object to canonical JSON with a trailing newline."""
    normalized = _normalize(obj)
    return (
        json.dumps(
            normalized,
            sort_keys=True,
            separators=_SEPARATORS,
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    )


def dumps_bytes(obj: Any) -> bytes:
    """Serialize an object to UTF-8 bytes in canonical form."""
    return dumps(obj).encode("utf-8")


def dump(obj: Any, path: Path) -> None:
    """Write canonical JSON bytes to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(dumps_bytes(obj))
