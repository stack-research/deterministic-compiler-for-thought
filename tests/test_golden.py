from __future__ import annotations

from pathlib import Path

from dct.cli import run_build


def _snapshot(root: Path) -> dict[str, bytes]:
    files = sorted(path for path in root.rglob("*") if path.is_file())
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in files}


def test_onboarding_golden_artifacts(tmp_path: Path) -> None:
    spec = Path("examples/onboarding.tspec")
    actual_out = tmp_path / "out"
    run_build(spec_path=spec, out_dir=actual_out)

    expected_out = Path("tests/golden/onboarding")
    assert _snapshot(actual_out) == _snapshot(expected_out)
