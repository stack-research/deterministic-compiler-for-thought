You are Codex/GPT building a new open-source repository from scratch.

Project name: dct (Deterministic Compiler for Thought)

We are not building an LLM. We are building a compiler.

Core Principle:
This system must be fully deterministic. Same input + same version = byte-identical outputs across runs, machines, and environments (assuming same Python version and lockfile).

No stochastic behavior.
No randomness.
No time-based values.
No environment-dependent variation.
No network calls.
No hidden global state.

This is a philosophical and engineering statement.

===========================================================
PROJECT VISION
===========================================================

DCT transforms structured human thought (TSpec v0) into a canonical intermediate representation (IR) and then into derived structural artifacts (PlanGraph, Reports).

Pipeline:
TSpec (text) -> Parse -> IR -> Normalize -> Validate -> Analyze -> Emit Artifacts -> Provenance Chain

Each stage:
- Pure function
- Deterministic
- Produces canonical JSON
- Emits SHA-256 hash
- Appends to a cryptographically chained provenance log

The provenance log must form a hash chain:
Each entry includes the previous entry’s hash.
This makes the entire pipeline tamper-evident.

===========================================================
TECH STACK
===========================================================

Language: Python 3.12+
Package manager: uv (must include uv.lock)
Formatting: ruff (lint + format)
Testing: pytest
Schema validation: JSON Schema Draft 2020-12 (use jsonschema library)
Hashing: hashlib.sha256
No heavy parsing frameworks unless justified.

===========================================================
TSPEC v0 (Thought Spec Language)
===========================================================

Design a minimal deterministic DSL.

Rules:
- Line-oriented
- Uppercase keys
- One directive per line
- Format: KEY: value
- No implicit structure
- All relationships must be explicit

Supported directives:

VERSION: 0
TITLE:
GOAL:
CONSTRAINT:
STEP:
DEPENDENCY: A -> B
METRIC:
ALLOW_CYCLES: true|false (optional)

Parsing requirements:
- Reject unknown directives in --strict mode
- Provide precise error messages with line numbers
- Preserve source map in IR

===========================================================
IR REQUIREMENTS
===========================================================

IR must:
- Include explicit version
- Be defined by JSON Schema (include schema file in repo)
- Be canonicalizable
- Include:
    metadata
    title
    goal
    constraints[]
    steps[]
    dependencies[]
    metrics[]
    source_map{}
- Each step must have a deterministic ID:
    slugified_name + stable index

Example:
"step_id": "identify-5-friction-points__02"

All arrays must have deterministic ordering rules documented.

===========================================================
TRANSFORMATION STAGES
===========================================================

1. parse_tspec
2. build_ir
3. normalize_ir
4. validate_ir (schema + semantic)
5. analyze_graph
    - deterministic topological sort
    - cycle detection
    - critical path length
6. emit_artifacts
    - canonical IR
    - PlanGraph JSON
    - Deterministic Report.txt
    - SHA-256 for each
7. append_provenance_entry

===========================================================
CANONICAL JSON REQUIREMENTS
===========================================================

Implement a canonical_json.dumps(obj) wrapper that:
- Sorts all keys recursively
- Uses consistent separators
- Ensures newline at EOF
- Produces identical byte output across runs

All JSON artifacts must use this function.

===========================================================
CLI
===========================================================

Entry: dct

Commands:

dct build spec.tspec --out outdir
dct parse spec.tspec --out outdir
dct validate ir.json
dct repro spec.tspec --runs 5
dct fingerprint

dct repro:
- Runs build N times in temp dirs
- Hashes entire directory trees
- Fails if any difference

dct fingerprint:
- Prints deterministic fingerprint of:
    - Python version
    - uv.lock hash
    - dct version
This is included in provenance entries.

===========================================================
OUTPUT STRUCTURE
===========================================================

out/
  00_input/
  10_ir/
  20_normalized_ir/
  30_analysis/
  40_report/
  provenance.jsonl

Each stage directory contains:
  artifact.json
  artifact.sha256

===========================================================
DETERMINISM ENFORCEMENT
===========================================================

Tests must include:
- Repeat-run byte comparison test
- Directory tree hash comparison
- Golden file test for example spec
- Topological ordering stability test
- Hash chain integrity test

Add DETERMINISM.md:
- Philosophy
- Rules
- What breaks determinism
- How to review PRs safely

===========================================================
AGENTS.md
===========================================================

Create AGENTS.md that enforces:

- No nondeterministic constructs ever
- No random, time, UUID, unordered sets without sorting
- All new outputs must be canonical
- All changes that alter artifacts must update golden tests intentionally
- All transformations must be pure functions
- All sorting must document tie-break rules
- No external calls
- No LLM integration
- Version bumps required for schema change

===========================================================
REPO STRUCTURE
===========================================================

src/dct/
  __init__.py
  cli.py
  parser.py
  ir.py
  normalize.py
  validate.py
  analyze.py
  canonical_json.py
  provenance.py
  fingerprint.py
  version.py

schemas/
  ir.schema.json

examples/
  onboarding.tspec

tests/
  test_determinism.py
  test_parser.py
  test_analysis.py
  test_provenance.py
  test_golden.py

docs/
  tspec_v0.md
  architecture.md
  determinism.md

.github/workflows/ci.yml

LICENSE (MIT)
README.md
AGENTS.md
DETERMINISM.md

===========================================================
IMPORTANT
===========================================================

Do not output a design plan only.

Generate:
- All files
- All code
- All tests
- All documentation
- CI workflow
- Example spec
- Golden test data

Write the repository exactly as if committing initial version 0.1.0.

This must be a working, runnable project.
