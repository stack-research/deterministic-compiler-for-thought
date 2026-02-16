from __future__ import annotations

import pytest

from dct.parser import ParseError, parse_tspec


VALID_SPEC = """\
VERSION: 0
TITLE: Parser Smoke Test
GOAL: Ensure deterministic parsing
STEP: First step
METRIC: Coverage
"""


def test_parse_valid_spec() -> None:
    parsed = parse_tspec(VALID_SPEC)
    assert parsed["version"] == 0
    assert parsed["title"] == "Parser Smoke Test"
    assert parsed["goal"] == "Ensure deterministic parsing"
    assert parsed["steps"] == ["First step"]
    assert parsed["metrics"] == ["Coverage"]


def test_parse_unknown_directive_strict() -> None:
    bad_spec = """\
VERSION: 0
TITLE: Unknown Directive
GOAL: Fail in strict mode
FOO: unexpected
"""
    with pytest.raises(ParseError) as exc_info:
        parse_tspec(bad_spec, strict=True)

    message = str(exc_info.value)
    assert "Line 4" in message
    assert "Unknown directive 'FOO'" in message


def test_parse_unknown_directive_non_strict() -> None:
    bad_spec = """\
VERSION: 0
TITLE: Unknown Directive
GOAL: Ignore in relaxed mode
FOO: unexpected
"""

    parsed = parse_tspec(bad_spec, strict=False)
    assert parsed["title"] == "Unknown Directive"


def test_parse_comment_like_line_fails_deterministically() -> None:
    bad_spec = """\
VERSION: 0
TITLE: Comments Unsupported
GOAL: Document parser behavior
# comment
"""
    with pytest.raises(ParseError) as exc_info:
        parse_tspec(bad_spec, strict=True)

    assert str(exc_info.value) == "Line 4: Expected 'KEY: value' format."
