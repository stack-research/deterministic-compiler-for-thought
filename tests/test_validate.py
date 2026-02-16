from __future__ import annotations

from dct.validate import validate_ir_semantics


IR_WITH_UNKNOWN_DEP = {
    "metadata": {
        "ir_version": "0.1.0",
        "tspec_version": 0,
        "allow_cycles": False,
        "ordering": {
            "steps": "index asc",
            "dependencies": "(from_step_id, to_step_id, source_line) asc",
            "constraints": "lexicographic asc",
            "metrics": "lexicographic asc",
        },
    },
    "title": "Validation",
    "goal": "Errors are explicit",
    "constraints": [],
    "steps": [
        {"step_id": "a__01", "name": "A", "index": 1, "source_line": 1},
        {"step_id": "b__02", "name": "B", "index": 2, "source_line": 2},
    ],
    "dependencies": [
        {
            "from_label": "A",
            "to_label": "Missing",
            "from_step_id": "a__01",
            "to_step_id": "missing__99",
            "source_line": 3,
        }
    ],
    "metrics": [],
    "source_map": {
        "version": 1,
        "title": 2,
        "goal": 3,
        "constraints": [],
        "steps": [4, 5],
        "dependencies": [6],
        "metrics": [],
        "allow_cycles": None,
    },
}


def test_validate_semantics_reports_unknown_dependency_reference() -> None:
    errors = validate_ir_semantics(IR_WITH_UNKNOWN_DEP)
    assert any("references missing step_id" in error for error in errors)
