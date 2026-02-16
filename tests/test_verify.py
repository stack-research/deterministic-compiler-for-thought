from __future__ import annotations

from pathlib import Path

from dct.cli import run_build, run_verify


def test_verify_passes_for_clean_build(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    run_build(spec_path=Path("examples/onboarding.tspec"), out_dir=out_dir)

    result = run_verify(out_dir)
    assert result["valid"] is True
    assert result["errors"] == []


def test_verify_detects_drift(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    run_build(spec_path=Path("examples/onboarding.tspec"), out_dir=out_dir)

    artifact = out_dir / "30_analysis" / "artifact.json"
    artifact.write_text(artifact.read_text(encoding="utf-8") + " ", encoding="utf-8")

    result = run_verify(out_dir)
    assert result["valid"] is False
    assert result["errors"]
