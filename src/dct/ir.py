"""Build deterministic IR from parsed TSpec data."""

from __future__ import annotations

import re
from typing import Any

from dct.version import VERSION

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    """Create a stable lowercase slug from a step name."""
    lowered = value.strip().lower()
    replaced = _NON_ALNUM_RE.sub("-", lowered)
    return replaced.strip("-")


def build_ir(parsed: dict[str, Any]) -> dict[str, Any]:
    """Build IR with explicit step IDs and source mapping."""
    steps: list[dict[str, Any]] = []
    name_to_step_id: dict[str, str] = {}

    step_lines = parsed["source_map"]["steps"]
    for index, step_name in enumerate(parsed["steps"], start=1):
        slug = slugify(step_name) or "step"
        step_id = f"{slug}__{index:02d}"
        step = {
            "step_id": step_id,
            "name": step_name,
            "index": index,
            "source_line": step_lines[index - 1],
        }
        steps.append(step)
        name_to_step_id.setdefault(step_name, step_id)

    dependencies: list[dict[str, Any]] = []
    dependency_lines = parsed["source_map"]["dependencies"]
    for index, dependency in enumerate(parsed["dependencies"]):
        from_label = dependency["from"]
        to_label = dependency["to"]
        dependencies.append(
            {
                "from_label": from_label,
                "to_label": to_label,
                "from_step_id": name_to_step_id.get(from_label),
                "to_step_id": name_to_step_id.get(to_label),
                "source_line": dependency_lines[index],
            }
        )

    ir = {
        "metadata": {
            "ir_version": VERSION,
            "tspec_version": parsed["version"],
            "allow_cycles": parsed["allow_cycles"],
            "ordering": {
                "steps": "index asc",
                "dependencies": "(from_step_id, to_step_id, source_line) asc",
                "constraints": "lexicographic asc",
                "metrics": "lexicographic asc",
            },
        },
        "title": parsed["title"],
        "goal": parsed["goal"],
        "constraints": list(parsed["constraints"]),
        "steps": steps,
        "dependencies": dependencies,
        "metrics": list(parsed["metrics"]),
        "source_map": parsed["source_map"],
    }
    return ir
