"""Tests for file resolution (assistant.commands.files) and fuzzy local
search (assistant.commands.search) — both run against a scratch directory
tree so they don't depend on what happens to be on the machine running them.
"""
import pytest

from assistant.commands import files, search


@pytest.fixture
def scratch_tree(tmp_path):
    """A small fake 'Desktop' with a few files, standing in for a real one."""
    desktop = tmp_path / "Desktop"
    desktop.mkdir()
    (desktop / "resume.pdf").write_text("resume contents")
    (desktop / "networking_assignment.docx").write_text("assignment contents")

    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    (downloads / "JobDescriptionAIEngineer.pdf").write_text("job description contents")

    return {"desktop": desktop, "downloads": downloads}


def test_resolve_path_returns_exact_path_when_given_one(scratch_tree):
    target = scratch_tree["desktop"] / "resume.pdf"
    assert files.resolve_path(str(target)) == str(target)


def test_resolve_path_finds_bare_filename_in_search_dirs(scratch_tree, monkeypatch):
    monkeypatch.setattr(files, "SEARCH_DIRS", [str(scratch_tree["desktop"]), str(scratch_tree["downloads"])])

    resolved = files.resolve_path("resume.pdf")

    assert resolved == str(scratch_tree["desktop"] / "resume.pdf")


def test_resolve_path_returns_none_when_not_found(scratch_tree, monkeypatch):
    monkeypatch.setattr(files, "SEARCH_DIRS", [str(scratch_tree["desktop"])])
    assert files.resolve_path("does_not_exist.pdf") is None


def test_score_matches_words_split_across_no_separators():
    # "JobDescriptionAIEngineer.pdf" has no spaces/underscores, so this only
    # works if word-substring matching (not exact token-set equality) is used.
    score = search._score("job description", "JobDescriptionAIEngineer.pdf")
    assert score == 1.0


def test_score_is_zero_for_unrelated_multi_word_query():
    # Regression test: whole-phrase fuzzy matching used to let coincidental
    # character overlap (e.g. against "decryption.c") score as a match.
    score = search._score("job description", "decryption.c")
    assert score == 0.0


def test_score_catches_single_word_typo():
    score = search._score("reusme", "resume.pdf")
    assert score >= search.FUZZY_FALLBACK_THRESHOLD


def test_score_does_not_fuzzy_match_unrelated_single_word():
    score = search._score("reinforcement", "requirements.txt")
    assert score == 0.0


def test_find_file_returns_best_match_from_scratch_tree(scratch_tree, monkeypatch):
    monkeypatch.setattr(search, "FILE_SEARCH_DIRS", [str(scratch_tree["desktop"]), str(scratch_tree["downloads"])])

    result = search.find_file("job description")

    assert "JobDescriptionAIEngineer.pdf" in result


def test_find_file_reports_no_match_honestly(scratch_tree, monkeypatch):
    monkeypatch.setattr(search, "FILE_SEARCH_DIRS", [str(scratch_tree["desktop"])])

    result = search.find_file("a query that matches nothing at all")

    assert "couldn't find" in result
