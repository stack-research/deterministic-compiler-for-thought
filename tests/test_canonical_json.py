from __future__ import annotations

import pytest

from dct.canonical_json import CanonicalJSONError, dumps


def test_rejects_float_values() -> None:
    with pytest.raises(CanonicalJSONError, match="float values are not allowed"):
        dumps({"value": 1.0})


def test_normalizes_unicode_strings_to_nfc() -> None:
    nfd = "e\u0301"  # e + combining acute
    nfc = "é"

    rendered_nfd = dumps({"text": nfd})
    rendered_nfc = dumps({"text": nfc})

    assert rendered_nfd == rendered_nfc


def test_rejects_duplicate_keys_after_nfc_normalization() -> None:
    with pytest.raises(CanonicalJSONError, match="duplicate key after NFC normalization"):
        dumps({"e\u0301": 1, "é": 2})


def test_rejects_non_string_dict_key() -> None:
    with pytest.raises(CanonicalJSONError, match="non-string dict key"):
        dumps({1: "x"})
