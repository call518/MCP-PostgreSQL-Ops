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
# 1765497600 is 2025-12-12 00:00:00 UTC, used as "today" for a new version.
TODAY = 1765497600
LOG_PATHSPEC = ("--", ".", ":(exclude)CHANGELOG.md")


def fake_git(tags: list[str], logs: dict[str, list[tuple[str, str]]]):
    """Answer for-each-ref with the tags and git log with commits per revision."""

    def git(*args: str) -> str:
        if args[0] == "for-each-ref":
            return "\n".join(f"{tag}\0{TAG_DATE}" for tag in tags)
        assert args[-3:] == LOG_PATHSPEC
        assert "--full-history" in args
        revision = args[-4]
        return "".join(f"{sha}\0{subject}\0" for sha, subject in logs[revision])

    return git


def render(tags, logs, upcoming=None) -> str:
    with (
        patch("scripts.generate_changelog.git", fake_git(tags, logs)),
        patch("scripts.generate_changelog.time", return_value=TODAY),
    ):
        return changelog("owner/repo", upcoming)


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


@pytest.mark.parametrize("upcoming", ["3.5.6", "4.0.0"])
def test_version_adds_section_for_untagged_commits(upcoming):
    notes = render(
        ["3.5.4", "3.5.5"],
        {
            "3.5.5..HEAD": [("c" * 40, "Untagged change")],
            "3.5.4..3.5.5": [("b" * 40, "Released")],
            "3.5.4": [("a" * 40, "Older")],
        },
        upcoming,
    )
    headings = [line for line in notes.splitlines() if line.startswith("## ")]
    assert headings == [
        f"## [{upcoming}]({URL}/compare/3.5.5...{upcoming}) - 2025-12-12",
        f"## [3.5.5]({URL}/compare/3.5.4...3.5.5) - 2025-12-11",
        f"## [3.5.4]({URL}/commits/3.5.4) - 2025-12-11",
    ]
    assert notes.index("Untagged change") < notes.index("Released")


@pytest.mark.parametrize(
    ("tags", "logs", "upcoming", "error"),
    [
        (["1.0.0"], {}, "v1.0.1", "major.minor.patch"),
        (["1.0.0"], {}, "1.0.1-rc1", "major.minor.patch"),
        (["1.0.0", "1.2.0"], {}, "1.2.0", "must be higher than the latest tag 1.2.0"),
        (["1.0.0", "1.2.0"], {}, "1.1.0", "must be higher than the latest tag 1.2.0"),
        # Numeric, not string, order: 1.10.0 is higher than 1.9.0.
        (["1.10.0"], {}, "1.9.0", "must be higher than the latest tag 1.10.0"),
        ([], {}, "1.0.0", "needs at least one existing release tag"),
        (["1.0.0"], {"1.0.0..HEAD": []}, "1.0.1", "No commits to release since 1.0.0"),
    ],
)
def test_version_is_rejected(tags, logs, upcoming, error):
    with pytest.raises(ValueError, match=error):
        render(tags, logs, upcoming)
