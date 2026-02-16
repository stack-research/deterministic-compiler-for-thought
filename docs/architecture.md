# Architecture

DCT follows a pure functional core + IO shell model.

## Pipeline

1. Parse TSpec text into structured data.
2. Build IR with explicit IDs and source map.
3. Normalize ordering for deterministic artifact stability.
4. Validate via JSON Schema Draft 2020-12 + semantic checks.
5. Analyze dependency graph with deterministic topological sort.
6. Emit canonical artifacts + SHA-256 checksums.
7. Append cryptographically chained provenance entries.

## Deterministic Guarantees

- Canonical JSON writer for all JSON outputs.
- Stable sorting with explicit tie-break rules.
- No time, randomness, UUID, or external calls.
- Hash-chain provenance to make mutation tamper-evident.

## Provenance Chain

Each provenance entry contains:

- `previous_entry_sha256`
- `artifact_sha256`
- `entry_sha256`
- reproducible build fingerprint

Any edit to history invalidates the chain.
