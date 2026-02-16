from __future__ import annotations

import pytest

from dct.analyze import analyze_graph


BASE_IR = {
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
    "title": "Analysis",
    "goal": "Topo stability",
    "constraints": [],
    "steps": [
        {"step_id": "alpha__01", "name": "alpha", "index": 1, "source_line": 1},
        {"step_id": "beta__02", "name": "beta", "index": 2, "source_line": 2},
        {"step_id": "gamma__03", "name": "gamma", "index": 3, "source_line": 3},
        {"step_id": "delta__04", "name": "delta", "index": 4, "source_line": 4},
    ],
    "dependencies": [],
    "metrics": [],
    "source_map": {
        "version": 1,
        "title": 2,
        "goal": 3,
        "constraints": [],
        "steps": [4, 5, 6, 7],
        "dependencies": [],
        "metrics": [],
        "allow_cycles": None,
    },
}


def test_deterministic_topological_sort_stability() -> None:
    ir_a = dict(BASE_IR)
    ir_a["dependencies"] = [
        {
            "from_label": "alpha",
            "to_label": "beta",
            "from_step_id": "alpha__01",
            "to_step_id": "beta__02",
            "source_line": 10,
        },
        {
            "from_label": "alpha",
            "to_label": "gamma",
            "from_step_id": "alpha__01",
            "to_step_id": "gamma__03",
            "source_line": 11,
        },
        {
            "from_label": "beta",
            "to_label": "delta",
            "from_step_id": "beta__02",
            "to_step_id": "delta__04",
            "source_line": 12,
        },
        {
            "from_label": "gamma",
            "to_label": "delta",
            "from_step_id": "gamma__03",
            "to_step_id": "delta__04",
            "source_line": 13,
        },
    ]

    ir_b = dict(BASE_IR)
    ir_b["dependencies"] = list(reversed(ir_a["dependencies"]))

    analysis_a = analyze_graph(ir_a)
    analysis_b = analyze_graph(ir_b)

    assert analysis_a["topological_order"] == analysis_b["topological_order"]
    assert analysis_a["topological_order"] == ["alpha__01", "beta__02", "gamma__03", "delta__04"]
    assert analysis_a["critical_path_length"] == 3
    assert analysis_a["has_cycle"] is False


def test_analysis_rejects_unknown_dependency_references() -> None:
    ir = dict(BASE_IR)
    ir["dependencies"] = [
        {
            "from_label": "alpha",
            "to_label": "missing",
            "from_step_id": "alpha__01",
            "to_step_id": "missing__99",
            "source_line": 20,
        }
    ]

    with pytest.raises(ValueError, match="unknown step_id"):
        analyze_graph(ir)
