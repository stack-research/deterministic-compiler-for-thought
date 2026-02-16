# AGENTS Guidance for DCT

This repository enforces deterministic engineering constraints.

## Hard Rules

- Never introduce nondeterministic constructs.
- Never use random numbers, clock time, UUIDs, or unsorted set iteration in artifacts.
- Never call external services or make network calls.
- Never integrate LLM behavior into deterministic compilation flow.

## Transformation Rules

- Every transformation must be a pure function.
- Every new output must be canonicalized.
- Sorting logic must define deterministic tie-break rules.
- Schema changes require a version bump and migration notes.

## Testing Rules

- Golden artifacts are authoritative and intentionally updated.
- Determinism tests must pass before merge.
- Hash-chain provenance integrity must be preserved.
