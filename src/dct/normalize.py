"""Normalize IR into deterministic ordering."""

from __future__ import annotations

import re
import unicodedata
from copy import deepcopy
from typing import Any

_WHITESPACE_RE = re.compile(r"\s+")


def _norm_text(value: str) -> str:
    """Normalize text for canonical IR bytes."""
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    value = unicodedata.normalize("NFC", value)
    return _WHITESPACE_RE.sub(" ", value).strip()


def normalize_ir(ir: dict[str, Any]) -> dict[str, Any]:
    """Normalize text + ordering for deterministic output.

    Note: source_map arrays in normalized IR correspond to normalized ordering.
    """
    normalized = deepcopy(ir)
    source_map = normalized.get("source_map", {})
    normalized["title"] = _norm_text(normalized["title"])
    normalized["goal"] = _norm_text(normalized["goal"])

    constraints_with_lines = [
        (_norm_text(item), line)
        for item, line in zip(normalized["constraints"], source_map.get("constraints", []), strict=True)
    ]
    constraints_with_lines.sort(key=lambda item: (item[0].casefold(), item[0], item[1]))
    normalized["constraints"] = [item[0] for item in constraints_with_lines]
    source_map["constraints"] = [item[1] for item in constraints_with_lines]

    metrics_with_lines = [
        (_norm_text(item), line)
        for item, line in zip(normalized["metrics"], source_map.get("metrics", []), strict=True)
    ]
    metrics_with_lines.sort(key=lambda item: (item[0].casefold(), item[0], item[1]))
    normalized["metrics"] = [item[0] for item in metrics_with_lines]
    source_map["metrics"] = [item[1] for item in metrics_with_lines]

    for step in normalized["steps"]:
        step["name"] = _norm_text(step["name"])

    normalized["steps"] = sorted(
        normalized["steps"],
        key=lambda step: (int(step["index"]), step["step_id"]),
    )
    source_map["steps"] = [step["source_line"] for step in normalized["steps"]]

    for dependency in normalized["dependencies"]:
        dependency["from_label"] = _norm_text(dependency["from_label"])
        dependency["to_label"] = _norm_text(dependency["to_label"])

    normalized["dependencies"] = sorted(
        normalized["dependencies"],
        key=lambda dep: (
            dep["from_step_id"] or "",
            dep["to_step_id"] or "",
            dep["from_label"],
            dep["to_label"],
            int(dep["source_line"]),
        ),
    )
    source_map["dependencies"] = [dep["source_line"] for dep in normalized["dependencies"]]
    normalized["source_map"] = source_map

    return normalized
