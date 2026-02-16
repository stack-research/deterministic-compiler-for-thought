# DCT Determinism Charter

Determinism is a non-negotiable product property.

## Philosophy

Same input + same version + same lockfile => byte-identical outputs.

## What Breaks Determinism

- `random`, UUIDs, clock time, host-dependent paths in artifacts
- non-canonical JSON emitters
- unordered traversal without explicit sort keys
- external services, network calls, or environment-sensitive branching

## PR Safety Rules

- Artifact-changing PRs must update golden tests intentionally.
- Every new output must be canonical and hashed.
- Schema changes require version bump.
- Provenance chain integrity must remain valid.
