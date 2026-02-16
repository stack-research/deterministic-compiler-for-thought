from __future__ import annotations

import json
from pathlib import Path

from dct.cli import run_build
from dct.provenance import load_provenance, verify_provenance_chain


def test_hash_chain_integrity(tmp_path: Path) -> None:
    spec = Path("examples/onboarding.tspec")
    out_dir = tmp_path / "out"
    run_build(spec_path=spec, out_dir=out_dir)

    entries = load_provenance(out_dir / "provenance.jsonl")
    assert entries
    assert verify_provenance_chain(entries) == []


def test_hash_chain_detects_tampering(tmp_path: Path) -> None:
    spec = Path("examples/onboarding.tspec")
    out_dir = tmp_path / "out"
    run_build(spec_path=spec, out_dir=out_dir)

    provenance_path = out_dir / "provenance.jsonl"
    entries = load_provenance(provenance_path)
    entries[1]["artifact_sha256"] = "0" * 64

    tampered_lines = [json.dumps(entry, sort_keys=True, separators=(",", ":")) for entry in entries]
    provenance_path.write_text("\n".join(tampered_lines) + "\n", encoding="utf-8")

    tampered_entries = load_provenance(provenance_path)
    errors = verify_provenance_chain(tampered_entries)
    assert errors
