# TSpec v0

TSpec v0 is a deterministic, line-oriented DSL.

## Grammar

- One directive per line.
- Format: `KEY: value`
- Keys are uppercase.
- No implicit nesting.
- Comment syntax is not supported in v0.
- Non-empty lines without `:` are parse errors.

## Supported Directives

- `VERSION: 0`
- `TITLE: <text>`
- `GOAL: <text>`
- `CONSTRAINT: <text>` (repeatable)
- `STEP: <text>` (repeatable)
- `DEPENDENCY: <left step> -> <right step>` (repeatable)
- `METRIC: <text>` (repeatable)
- `ALLOW_CYCLES: true|false` (optional, defaults to `false`)

## Strict Mode

Unknown directives are rejected when strict mode is enabled.

## Source Mapping

Every parsed directive records a source line in `source_map` for deterministic traceability.
