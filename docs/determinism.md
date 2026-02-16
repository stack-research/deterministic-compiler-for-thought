# Determinism Rules

DCT treats determinism as a hard engineering constraint.

## Rules

- No random values.
- No wall-clock timestamps in artifacts.
- No process-global hidden state.
- No nondeterministic iteration over unsorted collections.
- No network calls.

## Output Discipline

- All JSON is canonicalized through `dct.canonical_json`.
- Every artifact has a paired `artifact.sha256`.
- Pipeline history is chained via provenance hashes.

## Review Checklist

- Does this change alter output bytes?
- Are sorting/tie-break rules explicit?
- Are golden fixtures intentionally updated?
- Are new transformations pure functions?
