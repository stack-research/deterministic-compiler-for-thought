"""IR validation (schema + semantic)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from dct.analyze import analyze_graph


class IRValidationError(ValueError):
    """Validation failure with one or more deterministic errors."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


def default_schema_path() -> Path:
    """Return the repository schema path."""
    return Path(__file__).resolve().parents[2] / "schemas" / "ir.schema.json"


def load_schema(schema_path: Path | None = None) -> dict[str, Any]:
    """Load JSON schema for IR validation."""
    path = schema_path or default_schema_path()
    return json.loads(path.read_text(encoding="utf-8"))


def validate_ir_schema(ir: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    """Run JSON Schema validation and return deterministic error messages."""
    validator = Draft202012Validator(schema)
    errors = sorted(
        validator.iter_errors(ir),
        key=lambda err: (list(err.path), err.message),
    )

    rendered: list[str] = []
    for err in errors:
        path = "/".join(str(item) for item in err.path)
        pointer = f"/{path}" if path else "/"
        rendered.append(f"schema {pointer}: {err.message}")
    return rendered


def validate_ir_semantics(ir: dict[str, Any]) -> list[str]:
    """Run semantic checks not expressible in JSON Schema."""
    errors: list[str] = []

    step_ids = [step["step_id"] for step in ir["steps"]]
    if len(step_ids) != len(set(step_ids)):
        errors.append("semantic: duplicate step_id detected.")

    step_names = [step["name"] for step in ir["steps"]]
    if len(step_names) != len(set(step_names)):
        errors.append(
            "semantic: duplicate step name detected; dependency references would be ambiguous."
        )

    known_step_ids = set(step_ids)
    has_dependency_reference_error = False
    for index, dep in enumerate(ir["dependencies"], start=1):
        src = dep.get("from_step_id")
        dst = dep.get("to_step_id")

        if src is None or dst is None:
            errors.append(
                f"semantic: dependency #{index} references unknown step label "
                f"('{dep.get('from_label')}' -> '{dep.get('to_label')}')."
            )
            has_dependency_reference_error = True
            continue

        if src not in known_step_ids or dst not in known_step_ids:
            errors.append(
                f"semantic: dependency #{index} references missing step_id "
                f"('{src}' -> '{dst}')."
            )
            has_dependency_reference_error = True

    allow_cycles = bool(ir["metadata"]["allow_cycles"])
    if not has_dependency_reference_error:
        analysis = analyze_graph(ir)
        if not allow_cycles and analysis["has_cycle"]:
            errors.append("semantic: dependency graph contains cycle(s) while ALLOW_CYCLES is false.")

    return errors


def validate_ir(ir: dict[str, Any], schema_path: Path | None = None) -> None:
    """Validate IR and raise a structured error on failure."""
    schema = load_schema(schema_path)
    errors = validate_ir_schema(ir, schema)
    errors.extend(validate_ir_semantics(ir))

    if errors:
        raise IRValidationError(errors)
