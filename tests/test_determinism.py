from __future__ import annotations

from pathlib import Path

from dct.cli import run_build


def _snapshot(root: Path) -> dict[str, bytes]:
    files = sorted(path for path in root.rglob("*") if path.is_file())
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in files}


def test_repeat_run_byte_identical(tmp_path: Path) -> None:
    spec = Path("examples/onboarding.tspec")
    out_a = tmp_path / "out_a"
    out_b = tmp_path / "out_b"

    run_build(spec_path=spec, out_dir=out_a)
    run_build(spec_path=spec, out_dir=out_b)

    assert _snapshot(out_a) == _snapshot(out_b)


def test_directory_tree_hash_comparison(tmp_path: Path) -> None:
    spec = Path("examples/onboarding.tspec")

    result_a = run_build(spec_path=spec, out_dir=tmp_path / "run1")
    result_b = run_build(spec_path=spec, out_dir=tmp_path / "run2")
    result_c = run_build(spec_path=spec, out_dir=tmp_path / "run3")

    assert result_a["tree_sha256"] == result_b["tree_sha256"] == result_c["tree_sha256"]
