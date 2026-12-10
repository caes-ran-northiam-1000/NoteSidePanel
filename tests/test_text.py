from notesidepanel.utils.text import elide, fold, matches, normalize_whitespace, tokenize


def test_fold_is_case_and_accent_insensitive() -> None:
    assert fold("Café STRAẞE") == "cafe strasse"
    assert matches("A café near the river", "CAFE river")


def test_query_tokens_require_every_term() -> None:
    assert tokenize("river cafe") == ("river", "cafe")
    assert matches("cafe by the river", "river cafe")
    assert not matches("cafe by the lake", "river cafe")


def test_elide_modes_and_limits() -> None:
    assert elide("abcdefgh", 5) == "abcd…"
    assert elide("abcdefgh", 5, "left") == "…efgh"
    assert elide("abcdefgh", 5, "middle") == "ab…gh"
    assert elide("anything", 0) == ""


def test_normalize_whitespace() -> None:
    assert normalize_whitespace("  one\n\t two  ") == "one two"
