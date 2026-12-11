"""CHANGELOG generation checks against a faked git history."""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.generate_changelog import changelog, github_repository

URL = "https://github.com/owner/repo"
# 1765411326 is 2025-12-11 00:02:06 UTC (2025-12-11 09:02:06 +0900).
TAG_DATE = 1765411326


def fake_git(tags: list[str], logs: dict[str, list[tuple[str, str]]]):
    """Answer for-each-ref with the tags and git log with commits per revision."""

    def git(*args: str) -> str:
        if args[0] == "for-each-ref":
            return "\n".join(f"{tag}\0{TAG_DATE}" for tag in tags)
        revision = args[-2]
        return "".join(f"{sha}\0{subject}\0" for sha, subject in logs[revision])

    return git


def render(tags, logs) -> str:
    with patch("scripts.generate_changelog.git", fake_git(tags, logs)):
        return changelog("owner/repo")


@pytest.mark.parametrize(
    "url",
    [
        "git@github.com:owner/repo.git",
        "git@github.com:owner/repo",
        "https://github.com/owner/repo.git",
        "https://github.com/owner/repo/",
        "ssh://git@github.com/owner/repo.git",
    ],
)
def test_repository_comes_from_origin(url):
    with patch("scripts.generate_changelog.git", return_value=url) as git:
        assert github_repository() == "owner/repo"
    git.assert_called_once_with("remote", "get-url", "origin")


def test_non_github_origin_fails():
    with (
        patch("scripts.generate_changelog.git", return_value="git@gitlab.com:o/r.git"),
        pytest.raises(ValueError, match="not a GitHub repository"),
    ):
        github_repository()


def test_releases_are_newest_first_without_untagged_commits():
    # No "0.10.0..HEAD" entry: a lookup of untagged commits would raise KeyError.
    notes = render(
        ["0.10.0", "0.9.0", "0.1.0"],
        {
            "0.9.0..0.10.0": [("b" * 40, "Second")],
            "0.1.0..0.9.0": [("a" * 40, "First fix")],
            "0.1.0": [("9" * 40, "first commit")],
        },
    )
    headings = [line for line in notes.splitlines() if line.startswith("## ")]
    assert headings == [
        f"## [0.10.0]({URL}/compare/0.9.0...0.10.0) - 2025-12-11",
        f"## [0.9.0]({URL}/compare/0.1.0...0.9.0) - 2025-12-11",
        f"## [0.1.0]({URL}/commits/0.1.0) - 2025-12-11",
    ]
    assert f"- Second ([bbbbbbb]({URL}/commit/{'b' * 40}))" in notes
    assert notes.index("Second") < notes.index("First fix")
    assert "Unreleased" not in notes


def test_no_tags_says_so():
    notes = render([], {})
    assert "No release tags yet." in notes
    assert "## " not in notes


@pytest.mark.parametrize(
    ("subject", "rendered"),
    [
        ("Fix hours_since_* queries", r"Fix hours\_since\_\* queries"),
        ("Use `x` and <tag> [link]", r"Use \`x\` and \<tag\> \[link\]"),
        ("Plain #17 issue", "Plain #17 issue"),
    ],
)
def test_subjects_escape_markdown(subject, rendered):
    notes = render(["1.0.0"], {"1.0.0": [("a" * 40, subject)]})
    assert f"- {rendered} ([aaaaaaa]" in notes


def test_non_release_tag_fails():
    with pytest.raises(ValueError):
        render(["1.0.0", "v2"], {})
