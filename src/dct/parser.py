"""Parser for TSpec v0."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

_SUPPORTED_DIRECTIVES = {
    "VERSION",
    "TITLE",
    "GOAL",
    "CONSTRAINT",
    "STEP",
    "DEPENDENCY",
    "METRIC",
    "ALLOW_CYCLES",
}

_SINGLETON_DIRECTIVES = {"VERSION", "TITLE", "GOAL", "ALLOW_CYCLES"}


@dataclass(slots=True)
class ParseError(ValueError):
    """Line-precise parser error."""

    line: int
    message: str

    def __str__(self) -> str:
        return f"Line {self.line}: {self.message}"


def _parse_dependency(value: str, line: int) -> dict[str, str]:
    if "->" not in value:
        raise ParseError(line, "DEPENDENCY must use 'A -> B' format.")

    parts = value.split("->")
    if len(parts) != 2:
        raise ParseError(line, "DEPENDENCY must contain exactly one '->'.")

    left = parts[0].strip()
    right = parts[1].strip()

    if not left or not right:
        raise ParseError(line, "DEPENDENCY requires both left and right step names.")

    return {"from": left, "to": right}


def _parse_bool(value: str, line: int) -> bool:
    lowered = value.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    raise ParseError(line, "ALLOW_CYCLES must be either 'true' or 'false'.")


def parse_tspec(text: str, strict: bool = True) -> dict[str, Any]:
    """Parse TSpec text into a structured dictionary."""
    result: dict[str, Any] = {
        "version": None,
        "title": None,
        "goal": None,
        "constraints": [],
        "steps": [],
        "dependencies": [],
        "metrics": [],
        "allow_cycles": False,
        "source_map": {
            "version": None,
            "title": None,
            "goal": None,
            "constraints": [],
            "steps": [],
            "dependencies": [],
            "metrics": [],
            "allow_cycles": None,
        },
    }

    seen_singleton: dict[str, int] = {}

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue

        if ":" not in raw_line:
            raise ParseError(line_no, "Expected 'KEY: value' format.")

        key_raw, value_raw = raw_line.split(":", 1)
        key = key_raw.strip()
        value = value_raw.strip()

        if not key:
            raise ParseError(line_no, "Directive key cannot be empty.")

        if key not in _SUPPORTED_DIRECTIVES:
            if strict:
                raise ParseError(line_no, f"Unknown directive '{key}'.")
            continue

        if key in _SINGLETON_DIRECTIVES:
            if key in seen_singleton:
                raise ParseError(
                    line_no,
                    f"Duplicate directive '{key}' (already declared on line {seen_singleton[key]}).",
                )
            seen_singleton[key] = line_no

        if key == "VERSION":
            if value != "0":
                raise ParseError(line_no, "VERSION must be exactly '0'.")
            result["version"] = 0
            result["source_map"]["version"] = line_no
            continue

        if key == "TITLE":
            if not value:
                raise ParseError(line_no, "TITLE cannot be empty.")
            result["title"] = value
            result["source_map"]["title"] = line_no
            continue

        if key == "GOAL":
            if not value:
                raise ParseError(line_no, "GOAL cannot be empty.")
            result["goal"] = value
            result["source_map"]["goal"] = line_no
            continue

        if key == "CONSTRAINT":
            if not value:
                raise ParseError(line_no, "CONSTRAINT cannot be empty.")
            result["constraints"].append(value)
            result["source_map"]["constraints"].append(line_no)
            continue

        if key == "STEP":
            if not value:
                raise ParseError(line_no, "STEP cannot be empty.")
            result["steps"].append(value)
            result["source_map"]["steps"].append(line_no)
            continue

        if key == "DEPENDENCY":
            dependency = _parse_dependency(value, line_no)
            result["dependencies"].append(dependency)
            result["source_map"]["dependencies"].append(line_no)
            continue

        if key == "METRIC":
            if not value:
                raise ParseError(line_no, "METRIC cannot be empty.")
            result["metrics"].append(value)
            result["source_map"]["metrics"].append(line_no)
            continue

        if key == "ALLOW_CYCLES":
            result["allow_cycles"] = _parse_bool(value, line_no)
            result["source_map"]["allow_cycles"] = line_no
            continue

    required = ("version", "title", "goal")
    for field in required:
        if result[field] is None:
            raise ParseError(1, f"Missing required directive '{field.upper()}'.")

    return result


def parse_tspec_file(path: Path, strict: bool = True) -> dict[str, Any]:
    """Parse a TSpec file from disk."""
    text = path.read_text(encoding="utf-8")
    return parse_tspec(text, strict=strict)
