from notesidepanel.model.snippet import build_snippet, clean_markdown, count_checklist


def test_clean_markdown_keeps_readable_text() -> None:
    source = "# Heading\n\n**Bold** and [a link](https://example.com). `code`\n> quoted"
    cleaned = clean_markdown(source)
    assert "Heading" in cleaned
    assert "Bold" in cleaned
    assert "a link" in cleaned
    assert "https://example.com" not in cleaned
    assert "`" not in cleaned


def test_snippet_drops_title_line_and_collapses_whitespace() -> None:
    body = "# Meeting\n\nFirst paragraph.\n\nSecond paragraph."
    assert build_snippet(body, title="Meeting") == "First paragraph. Second paragraph."


def test_snippet_truncates_with_ellipsis() -> None:
    snippet = build_snippet("Title\n" + "A" * 500, max_chars=20)
    assert len(snippet) == 20
    assert snippet.endswith("…")


def test_checklist_counts_completed_and_total() -> None:
    body = "- [x] Done\n- [ ] Pending\n1. [X] Also done\n2. ordinary item"
    assert count_checklist(body) == (2, 3)


def test_non_positive_snippet_limit_returns_empty() -> None:
    assert build_snippet("Title\nBody", max_chars=0) == ""
