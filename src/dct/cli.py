"""CLI entrypoint for dct."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Sequence

from dct import canonical_json
from dct.analyze import analyze_graph
from dct.fingerprint import compute_fingerprint
from dct.ir import build_ir
from dct.normalize import normalize_ir
from dct.parser import ParseError, parse_tspec_file
from dct.provenance import (
    append_provenance_entry,
    load_provenance,
    sha256_file,
    verify_provenance_chain,
    write_sha256,
)
from dct.validate import IRValidationError, validate_ir


def _write_json_artifact(stage_dir: Path, payload: dict[str, Any]) -> str:
    artifact_path = stage_dir / "artifact.json"
    canonical_json.dump(payload, artifact_path)
    digest = sha256_file(artifact_path)
    write_sha256(stage_dir / "artifact.sha256", digest)
    return digest


def _write_text_artifact(stage_dir: Path, text: str) -> str:
    artifact_path = stage_dir / "artifact.txt"
    rendered = text if text.endswith("\n") else f"{text}\n"
    artifact_path.write_text(rendered, encoding="utf-8")
    digest = sha256_file(artifact_path)
    write_sha256(stage_dir / "artifact.sha256", digest)
    return digest


def _build_report(ir: dict[str, Any], analysis: dict[str, Any], fingerprint: dict[str, Any]) -> str:
    lines = [
        "DCT Deterministic Report",
        "",
        f"Title: {ir['title']}",
        f"Goal: {ir['goal']}",
        f"Step count: {analysis['step_count']}",
        f"Dependency count: {analysis['dependency_count']}",
        f"Has cycle: {str(analysis['has_cycle']).lower()}",
        f"Critical path length: {analysis['critical_path_length']}",
        "",
        "Topological order:",
    ]

    for step_id in analysis["topological_order"]:
        lines.append(f"- {step_id}")

    lines.extend(
        [
            "",
            "Build fingerprint:",
            f"- python_version: {fingerprint['python_version']}",
            f"- uv_lock_sha256: {fingerprint['uv_lock_sha256']}",
            f"- ir_schema_sha256: {fingerprint['ir_schema_sha256']}",
            f"- dct_version: {fingerprint['dct_version']}",
            f"- fingerprint_sha256: {fingerprint['fingerprint_sha256']}",
        ]
    )

    return "\n".join(lines) + "\n"


def _hash_directory_tree(root: Path) -> str:
    hasher = hashlib.sha256()
    files = sorted(path for path in root.rglob("*") if path.is_file())

    for file_path in files:
        rel = file_path.relative_to(root).as_posix()
        digest = sha256_file(file_path)
        hasher.update(rel.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(digest.encode("ascii"))
        hasher.update(b"\n")

    return hasher.hexdigest()


def run_build(spec_path: Path, out_dir: Path, strict: bool = True) -> dict[str, Any]:
    """Run deterministic build pipeline and write all artifacts."""
    parsed = parse_tspec_file(spec_path, strict=strict)
    ir = build_ir(parsed)
    normalized_ir = normalize_ir(ir)
    validate_ir(normalized_ir)
    analysis = analyze_graph(normalized_ir)
    fingerprint = compute_fingerprint()

    stage_dirs = {
        "input": out_dir / "00_input",
        "ir": out_dir / "10_ir",
        "normalized": out_dir / "20_normalized_ir",
        "analysis": out_dir / "30_analysis",
        "report": out_dir / "40_report",
    }
    for stage_dir in stage_dirs.values():
        stage_dir.mkdir(parents=True, exist_ok=True)

    provenance_path = out_dir / "provenance.jsonl"
    provenance_path.parent.mkdir(parents=True, exist_ok=True)
    provenance_path.write_text("", encoding="utf-8")
    spec_hash = sha256_file(spec_path)

    input_payload = {
        "build_fingerprint": fingerprint,
        "spec_path": spec_path.name,
        "parsed_tspec": parsed,
    }
    input_hash = _write_json_artifact(stage_dirs["input"], input_payload)
    append_provenance_entry(
        provenance_path,
        stage="parse_tspec",
        artifact_path="00_input/artifact.json",
        artifact_sha256=input_hash,
        fingerprint=fingerprint,
        details={
            "input_artifact_path": spec_path.as_posix(),
            "input_artifact_sha256": spec_hash,
            "output_artifact_sha256": input_hash,
        },
    )

    ir_payload = {"build_fingerprint": fingerprint, "ir": ir}
    ir_hash = _write_json_artifact(stage_dirs["ir"], ir_payload)
    append_provenance_entry(
        provenance_path,
        stage="build_ir",
        artifact_path="10_ir/artifact.json",
        artifact_sha256=ir_hash,
        fingerprint=fingerprint,
        details={
            "input_artifact_path": "00_input/artifact.json",
            "input_artifact_sha256": input_hash,
            "output_artifact_sha256": ir_hash,
        },
    )

    normalized_payload = {"build_fingerprint": fingerprint, "ir": normalized_ir}
    normalized_hash = _write_json_artifact(stage_dirs["normalized"], normalized_payload)
    append_provenance_entry(
        provenance_path,
        stage="normalize_ir",
        artifact_path="20_normalized_ir/artifact.json",
        artifact_sha256=normalized_hash,
        fingerprint=fingerprint,
        details={
            "input_artifact_path": "10_ir/artifact.json",
            "input_artifact_sha256": ir_hash,
            "output_artifact_sha256": normalized_hash,
        },
    )

    analysis_payload = {
        "build_fingerprint": fingerprint,
        "analysis": analysis,
    }
    analysis_hash = _write_json_artifact(stage_dirs["analysis"], analysis_payload)
    append_provenance_entry(
        provenance_path,
        stage="analyze_graph",
        artifact_path="30_analysis/artifact.json",
        artifact_sha256=analysis_hash,
        fingerprint=fingerprint,
        details={
            "input_artifact_path": "20_normalized_ir/artifact.json",
            "input_artifact_sha256": normalized_hash,
            "output_artifact_sha256": analysis_hash,
        },
    )

    report = _build_report(normalized_ir, analysis, fingerprint)
    report_hash = _write_text_artifact(stage_dirs["report"], report)
    append_provenance_entry(
        provenance_path,
        stage="emit_report",
        artifact_path="40_report/artifact.txt",
        artifact_sha256=report_hash,
        fingerprint=fingerprint,
        details={
            "input_artifact_path": "30_analysis/artifact.json",
            "input_artifact_sha256": analysis_hash,
            "output_artifact_sha256": report_hash,
        },
    )

    return {
        "out_dir": str(out_dir),
        "provenance": str(provenance_path),
        "stage_hashes": {
            "00_input": input_hash,
            "10_ir": ir_hash,
            "20_normalized_ir": normalized_hash,
            "30_analysis": analysis_hash,
            "40_report": report_hash,
        },
        "tree_sha256": _hash_directory_tree(out_dir),
    }


def run_parse(spec_path: Path, out_dir: Path, strict: bool = True) -> dict[str, Any]:
    """Parse a TSpec file and emit parse artifact + provenance."""
    parsed = parse_tspec_file(spec_path, strict=strict)
    fingerprint = compute_fingerprint()

    stage_dir = out_dir / "00_input"
    stage_dir.mkdir(parents=True, exist_ok=True)

    provenance_path = out_dir / "provenance.jsonl"
    provenance_path.parent.mkdir(parents=True, exist_ok=True)
    provenance_path.write_text("", encoding="utf-8")
    spec_hash = sha256_file(spec_path)

    payload = {
        "build_fingerprint": fingerprint,
        "spec_path": spec_path.name,
        "parsed_tspec": parsed,
    }
    digest = _write_json_artifact(stage_dir, payload)
    append_provenance_entry(
        provenance_path,
        stage="parse_tspec",
        artifact_path="00_input/artifact.json",
        artifact_sha256=digest,
        fingerprint=fingerprint,
        details={
            "input_artifact_path": spec_path.as_posix(),
            "input_artifact_sha256": spec_hash,
            "output_artifact_sha256": digest,
        },
    )

    return {
        "out_dir": str(out_dir),
        "artifact_sha256": digest,
        "tree_sha256": _hash_directory_tree(out_dir),
    }


def run_validate(ir_path: Path) -> dict[str, Any]:
    """Validate an IR JSON file."""
    payload = json.loads(ir_path.read_text(encoding="utf-8"))
    ir = payload.get("ir", payload)
    validate_ir(ir)
    analysis = analyze_graph(ir)
    return {
        "ir_path": str(ir_path),
        "valid": True,
        "has_cycle": analysis["has_cycle"],
        "critical_path_length": analysis["critical_path_length"],
    }


def run_repro(spec_path: Path, runs: int, strict: bool = True) -> dict[str, Any]:
    """Run multiple builds and compare deterministic tree hashes."""
    if runs < 2:
        raise ValueError("--runs must be >= 2 for reproducibility checks.")

    tree_hashes: list[str] = []
    for index in range(runs):
        with TemporaryDirectory(prefix=f"dct-repro-{index:02d}-") as temp_dir:
            output_dir = Path(temp_dir) / "out"
            run_build(spec_path=spec_path, out_dir=output_dir, strict=strict)
            tree_hashes.append(_hash_directory_tree(output_dir))

    base = tree_hashes[0]
    mismatches = [i for i, value in enumerate(tree_hashes[1:], start=2) if value != base]

    return {
        "spec_path": str(spec_path),
        "runs": runs,
        "tree_hashes": tree_hashes,
        "stable": not mismatches,
        "mismatched_runs": mismatches,
    }


def run_verify(out_dir: Path) -> dict[str, Any]:
    """Verify artifact hashes, provenance chain, IR schema, and fingerprint consistency."""
    errors: list[str] = []
    expected_fingerprint = compute_fingerprint()

    artifact_paths = [
        out_dir / "00_input" / "artifact.json",
        out_dir / "10_ir" / "artifact.json",
        out_dir / "20_normalized_ir" / "artifact.json",
        out_dir / "30_analysis" / "artifact.json",
        out_dir / "40_report" / "artifact.txt",
    ]
    checksums = [path.with_name("artifact.sha256") for path in artifact_paths]

    for artifact_path, checksum_path in zip(artifact_paths, checksums, strict=True):
        if not artifact_path.exists():
            errors.append(f"missing artifact: {artifact_path.as_posix()}")
            continue
        if not checksum_path.exists():
            errors.append(f"missing checksum: {checksum_path.as_posix()}")
            continue

        expected_hash = checksum_path.read_text(encoding="utf-8").strip()
        actual_hash = sha256_file(artifact_path)
        if expected_hash != actual_hash:
            errors.append(
                f"checksum mismatch: {artifact_path.as_posix()} "
                f"(expected {expected_hash}, got {actual_hash})"
            )

    try:
        normalized_payload = json.loads((out_dir / "20_normalized_ir" / "artifact.json").read_text("utf-8"))
        normalized_ir = normalized_payload.get("ir", normalized_payload)
        validate_ir(normalized_ir)
    except (IRValidationError, json.JSONDecodeError, OSError) as exc:
        errors.append(f"normalized IR validation failed: {exc}")

    provenance_path = out_dir / "provenance.jsonl"
    entries = load_provenance(provenance_path)
    if not entries:
        errors.append("missing or empty provenance.jsonl")
    else:
        errors.extend(verify_provenance_chain(entries))

    for entry_index, entry in enumerate(entries):
        artifact_rel = entry.get("artifact_path")
        artifact_hash = entry.get("artifact_sha256")
        details = entry.get("details", {})
        output_hash = details.get("output_artifact_sha256")
        fingerprint = entry.get("fingerprint")

        if artifact_rel:
            artifact_path = out_dir / artifact_rel
            if artifact_path.exists():
                calculated = sha256_file(artifact_path)
                if artifact_hash != calculated:
                    errors.append(
                        f"provenance entry {entry_index}: artifact hash mismatch for "
                        f"{artifact_rel} (expected {calculated}, got {artifact_hash})"
                    )
            else:
                errors.append(f"provenance entry {entry_index}: missing artifact {artifact_rel}")

        if output_hash != artifact_hash:
            errors.append(
                f"provenance entry {entry_index}: details.output_artifact_sha256 does not "
                f"match artifact_sha256"
            )

        if fingerprint != expected_fingerprint:
            errors.append(
                f"provenance entry {entry_index}: fingerprint mismatch with local runtime fingerprint"
            )

    for artifact_path in artifact_paths[:-1]:
        if not artifact_path.exists():
            continue
        payload = json.loads(artifact_path.read_text(encoding="utf-8"))
        fingerprint = payload.get("build_fingerprint")
        if fingerprint != expected_fingerprint:
            errors.append(f"fingerprint mismatch in {artifact_path.as_posix()}")

    return {
        "out_dir": str(out_dir),
        "valid": not errors,
        "errors": errors,
        "tree_sha256": _hash_directory_tree(out_dir),
    }


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="dct", description="Deterministic Compiler for Thought")
    sub = parser.add_subparsers(dest="command", required=True)

    parse_cmd = sub.add_parser("parse", help="Parse a TSpec file")
    parse_cmd.add_argument("spec", type=Path)
    parse_cmd.add_argument("--out", type=Path, required=True)
    parse_cmd.add_argument("--strict", action=argparse.BooleanOptionalAction, default=True)

    build_cmd = sub.add_parser("build", help="Build all deterministic artifacts")
    build_cmd.add_argument("spec", type=Path)
    build_cmd.add_argument("--out", type=Path, required=True)
    build_cmd.add_argument("--strict", action=argparse.BooleanOptionalAction, default=True)

    validate_cmd = sub.add_parser("validate", help="Validate an IR JSON file")
    validate_cmd.add_argument("ir", type=Path)

    repro_cmd = sub.add_parser("repro", help="Run repeatability checks")
    repro_cmd.add_argument("spec", type=Path)
    repro_cmd.add_argument("--runs", type=int, default=5)
    repro_cmd.add_argument("--strict", action=argparse.BooleanOptionalAction, default=True)

    verify_cmd = sub.add_parser("verify", help="Verify deterministic build artifacts")
    verify_cmd.add_argument("out", type=Path)

    sub.add_parser("fingerprint", help="Print build fingerprint")

    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)

    try:
        if args.command == "parse":
            result = run_parse(spec_path=args.spec, out_dir=args.out, strict=args.strict)
            sys.stdout.write(canonical_json.dumps(result))
            return 0

        if args.command == "build":
            result = run_build(spec_path=args.spec, out_dir=args.out, strict=args.strict)
            sys.stdout.write(canonical_json.dumps(result))
            return 0

        if args.command == "validate":
            result = run_validate(args.ir)
            sys.stdout.write(canonical_json.dumps(result))
            return 0

        if args.command == "repro":
            result = run_repro(spec_path=args.spec, runs=args.runs, strict=args.strict)
            if not result["stable"]:
                sys.stderr.write(canonical_json.dumps(result))
                return 1
            sys.stdout.write(canonical_json.dumps(result))
            return 0

        if args.command == "fingerprint":
            result = compute_fingerprint()
            sys.stdout.write(canonical_json.dumps(result))
            return 0

        if args.command == "verify":
            result = run_verify(args.out)
            if not result["valid"]:
                sys.stderr.write(canonical_json.dumps(result))
                return 1
            sys.stdout.write(canonical_json.dumps(result))
            return 0

        sys.stderr.write(f"Unknown command: {args.command}\n")
        return 2

    except (ParseError, IRValidationError, ValueError, OSError) as exc:
        sys.stderr.write(f"{exc}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
