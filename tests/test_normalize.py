from __future__ import annotations

from dct.normalize import normalize_ir


def test_normalize_ir_normalizes_user_text_fields() -> None:
    ir = {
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
        "title": "  Te\u0301st\r\nTitle  ",
        "goal": "  Keep\t it\n deterministic  ",
        "constraints": ["  Zeta\t rule  ", "alpha  rule"],
        "steps": [
            {"step_id": "s-one__01", "name": "  Step\t One  ", "index": 1, "source_line": 10},
            {"step_id": "s-two__02", "name": "Ste\u0301p Two", "index": 2, "source_line": 11},
        ],
        "dependencies": [
            {
                "from_label": "  Step\t One",
                "to_label": "Ste\u0301p Two  ",
                "from_step_id": "s-one__01",
                "to_step_id": "s-two__02",
                "source_line": 12,
            }
        ],
        "metrics": ["  Team\n score  "],
        "source_map": {
            "version": 1,
            "title": 2,
            "goal": 3,
            "constraints": [4, 5],
            "steps": [6, 7],
            "dependencies": [8],
            "metrics": [9],
            "allow_cycles": 10,
        },
    }

    out = normalize_ir(ir)
    assert out["title"] == "Tést Title"
    assert out["goal"] == "Keep it deterministic"
    assert out["constraints"] == ["alpha rule", "Zeta rule"]
    assert out["steps"][0]["name"] == "Step One"
    assert out["steps"][1]["name"] == "Stép Two"
    assert out["dependencies"][0]["from_label"] == "Step One"
    assert out["dependencies"][0]["to_label"] == "Stép Two"
    assert out["metrics"] == ["Team score"]


def test_normalize_ir_keeps_source_map_in_normalized_order() -> None:
    ir = {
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
        "title": "T",
        "goal": "G",
        "constraints": ["b", "a"],
        "steps": [
            {"step_id": "b__02", "name": "B", "index": 2, "source_line": 22},
            {"step_id": "a__01", "name": "A", "index": 1, "source_line": 21},
        ],
        "dependencies": [
            {
                "from_label": "B",
                "to_label": "A",
                "from_step_id": "b__02",
                "to_step_id": "a__01",
                "source_line": 31,
            },
            {
                "from_label": "A",
                "to_label": "B",
                "from_step_id": "a__01",
                "to_step_id": "b__02",
                "source_line": 30,
            },
        ],
        "metrics": ["m2", "m1"],
        "source_map": {
            "version": 1,
            "title": 2,
            "goal": 3,
            "constraints": [14, 13],
            "steps": [22, 21],
            "dependencies": [31, 30],
            "metrics": [42, 41],
            "allow_cycles": None,
        },
    }

    out = normalize_ir(ir)
    assert out["source_map"]["constraints"] == [13, 14]
    assert out["source_map"]["steps"] == [21, 22]
    assert out["source_map"]["dependencies"] == [30, 31]
    assert out["source_map"]["metrics"] == [41, 42]
